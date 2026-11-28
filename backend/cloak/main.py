import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from starlette.middleware.trustedhost import TrustedHostMiddleware

from cloak import __version__
from cloak.api import jobs as jobs_api
from cloak.api import projects as projects_api
from cloak.config import Mode, Settings, get_settings
from cloak.context import AppContext, set_context
from cloak.db import init_engine, session_factory
from cloak.jobs import integrity  # noqa: F401  registers the vault.verify job
from cloak.jobs.runner import JobRunner
from cloak.policies.templates import seed_templates
from cloak.storage.blobs import BlobStore
from cloak.vault.master_key import load_master_key
from cloak.vault.service import Vault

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
    init_engine(f"sqlite:///{settings.db_path}")
    with session_factory()() as s:
        seed_templates(s)
    return AppContext(settings=settings, vault=Vault(load_master_key(settings)), blobs=BlobStore(settings.blob_dir))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    ctx = build_context(settings)
    set_context(ctx)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        runner = JobRunner(ctx, settings.job_workers)
        interrupted = runner.recover()
        if interrupted:
            logging.getLogger("cloak").warning("%d tâche(s) interrompue(s) à reprendre", interrupted)
        app.state.runner = runner
        yield
        runner.shutdown()

    app = FastAPI(title="Cloak", version=__version__, lifespan=lifespan,
                  docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None,
                  # No telemetry, even if FASTAPI_OTEL_AUTO_CONFIGURE is set in the environment:
                  # error logs could quote document content.
                  telemetry=NO_TELEMETRY)
    if settings.mode is Mode.MAC:
        # Blocks DNS-rebinding: a web page cannot reach the local API under another host name.
        allowed = [f"127.0.0.1:{settings.port}", f"localhost:{settings.port}", "127.0.0.1", "localhost"]
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": __version__, "mode": settings.mode}

    app.include_router(projects_api.router)
    app.include_router(jobs_api.router)
    return app
