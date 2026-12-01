import logging
import threading
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from datacool import __version__
from datacool.api import accounts as accounts_api
from datacool.api import columns as columns_api
from datacool.api import audit as audit_api
from datacool.api import undo as undo_api
from datacool.api import policy as policy_api
from datacool.api import external as external_api
from datacool.api import transmissions as transmissions_api
from datacool.api import errors
from datacool.api import models as models_api
from datacool.idempotency import service as idempotency
from datacool.api import exports as exports_api
from datacool.api import jobs as jobs_api
from datacool.api import projects as projects_api
from datacool.api import review as review_api
from datacool.config import Mode, Settings, get_settings
from datacool.context import AppContext, set_context
from datacool.db import init_engine, session_factory
from datacool.jobs import integrity  # noqa: F401  registers the vault.verify job
from datacool.processing import pipeline  # noqa: F401  registers the project.process job
from datacool import retention
from datacool.jobs.runner import JobRunner
from datacool.api.health import Health, HealthNer
from datacool.ner import engine as ner_engine
from datacool.policies.templates import DEFAULT_NER, seed_templates
from datacool.storage.blobs import BlobStore
from datacool.vault.keys_cli import select_master
from datacool.vault.service import Vault

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSRF_HEADER = "x-datacool-request"
NO_TELEMETRY = {"tracing": False, "metrics": False, "logs": False, "operation_spans": False, "auto_configure": False}

SECURITY_HEADERS = {
    # No remote fonts, scripts or images: everything is served locally.
    "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; object-src 'none'; "
                               "frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Cross-Origin-Opener-Policy": "same-origin",
}


def build_context(settings: Settings) -> AppContext:
    os.umask(0o077)  # database, WAL and temporary files: owner only
    settings.data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    settings.tmp_dir.mkdir(exist_ok=True, mode=0o700)
    init_engine(f"sqlite:///{settings.db_path}", settings.db_path)
    with session_factory()() as s:
        seed_templates(s)
    with session_factory()() as s:
        master = select_master(settings, s)  # recovers an interrupted key rotation
    return AppContext(settings=settings, vault=Vault(master), blobs=BlobStore(settings.blob_dir))


def _preload_ner(settings: Settings) -> None:
    try:
        ner_engine.get_engine(settings.model_root, DEFAULT_NER["model"], 0).ensure_started()
    except ner_engine.NerUnavailable:
        pass  # reported by /api/v1/health and on each document (degraded mode)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    ctx = build_context(settings)
    set_context(ctx)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        runner = JobRunner(ctx, settings.job_workers)
        interrupted = runner.recover()
        if interrupted:
            logging.getLogger("datacool").warning("%d tâche(s) interrompue(s) à reprendre", interrupted)
        app.state.runner = runner
        stop = threading.Event()
        retention.start_daily(ctx, stop)
        if settings.ner_idle_seconds == 0:
            # Never unloaded: load it now, in the background, so the first job does not wait.
            # Otherwise the NER process starts at the first detection that needs it (ADR 0019).
            threading.Thread(target=_preload_ner, args=(settings,), daemon=True, name="datacool-ner-load").start()
        yield
        stop.set()
        runner.shutdown()
        ner_engine.shutdown_all()

    app = FastAPI(title="Datacool", version=__version__, lifespan=lifespan,
                  docs_url="/api/v1/docs", openapi_url="/api/v1/openapi.json", redoc_url=None,
                  # No telemetry, even if FASTAPI_OTEL_AUTO_CONFIGURE is set in the environment:
                  # error logs could quote document content.
                  telemetry=NO_TELEMETRY)
    if settings.mode is Mode.MAC:
        # Blocks DNS-rebinding: a web page cannot reach the local API under another host name.
        allowed = [f"127.0.0.1:{settings.port}", f"localhost:{settings.port}", "127.0.0.1", "localhost"]
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed)

    origins = {f"http://127.0.0.1:{settings.port}", f"http://localhost:{settings.port}", *settings.allowed_origins}

    @app.middleware("http")
    async def headers(request: Request, call_next):
        if request.method not in SAFE_METHODS and request.url.path.startswith("/api/"):
            # Cross-site request forgery: a page on another site can send a
            # "simple" POST to the local API. Requiring a custom header forces a
            # CORS preflight, which Datacool never answers, and foreign origins are refused.
            origin = request.headers.get("origin")
            if (origin and origin not in origins) or request.headers.get(CSRF_HEADER) != "1":
                return errors.response("origin_refused", headers=SECURITY_HEADERS)
        if idempotency.applies(request):
            response = await idempotency.handle(request, call_next, ctx)
        else:
            response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    errors.install(app)

    @app.get("/api/v1/health", response_model=Health)
    def health() -> Health:
        ner = ner_engine.status(settings.model_root, DEFAULT_NER["model"])  # never starts a load
        return Health(status="ok", version=__version__, mode=settings.mode,
                      ner=HealthNer(model=ner.model, available=ner.available, reason=ner.reason, loaded=ner.loaded))

    app.include_router(projects_api.router)
    app.include_router(jobs_api.router)
    app.include_router(review_api.router)
    app.include_router(exports_api.router)
    app.include_router(accounts_api.router)
    app.include_router(transmissions_api.router)
    app.include_router(external_api.router)
    app.include_router(policy_api.router)
    app.include_router(audit_api.router)
    app.include_router(undo_api.router)
    app.include_router(columns_api.router)
    app.include_router(models_api.router)
    if (settings.frontend_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app
