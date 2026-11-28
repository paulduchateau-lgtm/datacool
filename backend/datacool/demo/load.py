"""Creates the Nova Industrie project and imports the generated files.

Imports only (encrypted storage, format checks). Extraction, OCR and
detection arrive in Phase 3.
"""

from pathlib import Path

from datacool.config import get_settings
from datacool.db import session_factory
from datacool.demo.generate import FILES
from datacool.documents.service import import_document
from datacool.main import build_context
from datacool.projects.service import create_project


def load_demo(src: Path) -> str:
    ctx = build_context(get_settings())
    with session_factory()() as s:
        project = create_project(
            s, ctx, name="Nova Industrie", description="Projet de démonstration fictif",
            language="fr", policy_slug="juridique-standard", retention_days=90,
        )
        for name, _ in FILES:
            import_document(s, ctx, project.id, name, (src / name).read_bytes())
        return project.id
