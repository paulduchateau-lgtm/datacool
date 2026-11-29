"""Performance benchmark (spec §12): fictional files at the sizes of the
specification, processed by the real pipeline in a throw-away project.

One scenario per process (``datacool demo perf <scenario>``) so the peak
memory is the scenario's own. Prints measured numbers only, as JSON.
"""

import csv
import random
import resource
import sys
import tempfile
import time
from pathlib import Path

from faker import Faker

SCENARIOS = ("pdf_native_10", "pdf_scanned_50", "docx_100", "csv_10k", "csv_100k", "xlsx_sheets", "project_50")


def _sentences(faker: Faker, n: int) -> list[str]:
    out = []
    for _ in range(n):
        out.append(f"{faker.sentence(nb_words=14)} {faker.name()} ({faker.company()}) a confirmé le point "
                   f"le {faker.date(pattern='%d/%m/%Y')} ; contact {faker.email()}.")
    return out


def make(scenario: str, folder: Path, seed: int = 7) -> list[Path]:
    faker = Faker("fr_FR")
    faker.seed_instance(seed)
    random.seed(seed)
    if scenario in ("pdf_native_10", "pdf_scanned_50"):
        return [_pdf(folder / f"{scenario}.pdf", faker, 10 if scenario == "pdf_native_10" else 50,
                     scanned=scenario == "pdf_scanned_50")]
    if scenario == "docx_100":
        return [_docx(folder / "rapport.docx", faker, paragraphs=100 * 12)]
    if scenario in ("csv_10k", "csv_100k"):
        return [_csv(folder / f"{scenario}.csv", faker, 10_000 if scenario == "csv_10k" else 100_000)]
    if scenario == "xlsx_sheets":
        return [_xlsx(folder / "classeur.xlsx", faker, sheets=3, rows=5_000)]
    return [_docx(folder / f"note_{i:02d}.docx", faker, paragraphs=24) for i in range(50)]


def _pdf(path: Path, faker: Faker, pages: int, scanned: bool) -> Path:
    from PIL import Image, ImageDraw
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    from datacool.demo.visual import _font

    c = canvas.Canvas(str(path), pagesize=A4)
    font, fold = _font(26)
    for _ in range(pages):
        lines = _sentences(faker, 14)
        if scanned:
            img = Image.new("RGB", (1654, 2339), "white")
            draw = ImageDraw.Draw(img)
            for i, line in enumerate(lines):
                draw.text((90, 120 + i * 150), fold(line[:95]), fill="black", font=font)
            c.drawImage(ImageReader(img), 0, 0, width=A4[0], height=A4[1])
        else:
            for i, line in enumerate(lines):
                c.drawString(40, 800 - i * 52, line[:110])
        c.showPage()
    c.save()
    return path


def _docx(path: Path, faker: Faker, paragraphs: int) -> Path:
    import docx

    d = docx.Document()
    for i, sentence in enumerate(_sentences(faker, paragraphs)):
        if i % 12 == 0:
            d.add_heading(faker.catch_phrase(), level=2)
        d.add_paragraph(sentence)
    d.save(path)
    return path


def _rows(faker: Faker, n: int):  # type: ignore[no-untyped-def]
    for i in range(n):
        yield [f"CLI-{100000 + i}", faker.last_name(), faker.first_name(), faker.email(), faker.company(),
               f"{random.randint(1000, 900000)}.00", faker.date(pattern="%Y-%m-%d"),
               faker.sentence(nb_words=8) if i % 5 else f"Rappeler {faker.name()} avant la clôture."]


HEADER = ["client_id", "nom", "prenom", "email", "societe", "montant", "date", "commentaire"]


def _csv(path: Path, faker: Faker, n: int) -> Path:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(HEADER)
        w.writerows(_rows(faker, n))
    return path


def _xlsx(path: Path, faker: Faker, sheets: int, rows: int) -> Path:
    import openpyxl

    wb = openpyxl.Workbook(write_only=True)
    for s in range(sheets):
        ws = wb.create_sheet(f"Feuille{s + 1}")
        ws.append(HEADER)
        for row in _rows(faker, rows):
            ws.append(row)
    wb.save(path)
    return path


def _run_pipeline(files: dict[str, bytes], models_dir: Path | None) -> dict:
    """Import, process (job) and export in a throw-away project; wall-clock times."""
    from datacool.config import KeySource, Settings
    from datacool.context import set_context
    from datacool.db import session_factory
    from datacool.documents.models import Document
    from datacool.documents.service import import_document
    from datacool.exports.service import create_export
    from datacool.jobs.models import TERMINAL, Job
    from datacool.jobs.runner import JobRunner
    from datacool.main import build_context
    from datacool.processing import pipeline  # noqa: F401  registers the job
    from datacool.projects.service import create_project
    from datacool.security import crypto

    with tempfile.TemporaryDirectory() as data:
        settings = Settings(data_dir=Path(data), key_source=KeySource.ENV, allow_env_key=True,
                            master_key_hex=crypto.new_key().hex(), job_workers=1, models_dir=models_dir, ner_idle_seconds=0,
                            max_job_seconds=6 * 3600)
        ctx = build_context(settings)
        set_context(ctx)
        t0 = time.monotonic()
        with session_factory()() as s:
            project = create_project(s, ctx, name="Mesure", description=None, language="fr",
                                     policy_slug="juridique-standard", retention_days=None)
            for name, data_bytes in files.items():
                import_document(s, ctx, project.id, name, data_bytes)
        t1 = time.monotonic()
        runner = JobRunner(ctx, 1)
        job_id = runner.submit("project.process", project_id=project.id, payload={"project_id": project.id})
        while True:
            with session_factory()() as s:
                job = s.get(Job, job_id)
                if job.status in TERMINAL:
                    status, error = job.status, job.error_code
                    break
            time.sleep(0.2)
        t2 = time.monotonic()
        runner.shutdown()
        with session_factory()() as s:
            statuses = sorted({d.status for d in s.query(Document).filter_by(project_id=project.id)})
            export = create_export(s, ctx, project.id, "md")
            exported, held = export.file_count, len(files) - export.file_count
        t3 = time.monotonic()
    return {"job": status, "error": error, "statuses": statuses, "import_s": round(t1 - t0, 1),
            "process_s": round(t2 - t1, 1), "export_s": round(t3 - t2, 1), "exported": exported, "held_back": held}


def run(scenario: str, models_dir: Path | None) -> dict:
    load_s = None
    if models_dir:  # load GLiNER first: its one-off load time is reported apart
        from datacool.ner.engine import get_engine

        t = time.monotonic()
        get_engine(models_dir, "gliner_multi-v2.1").ensure_started()
        load_s = round(time.monotonic() - t, 1)
    with tempfile.TemporaryDirectory() as tmp:
        files = make(scenario, Path(tmp))
        size = sum(f.stat().st_size for f in files)
        timings = _run_pipeline({f.name: f.read_bytes() for f in files}, models_dir)
    return {"scenario": scenario, "files": len(files), "input_mb": round(size / 1e6, 1), "model_load_s": load_s,
            **timings, **peak_rss_mb()}


def peak_rss_mb() -> dict:
    """Peak memory of this process and of the NER child process (ADR 0019),
    read once the child has exited (the kernel reports finished children only)."""
    from datacool.ner.engine import shutdown_all

    shutdown_all()
    unit = 1e6 if sys.platform == "darwin" else 1e3
    return {"peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unit),
            "ner_process_peak_rss_mb": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / unit)}


