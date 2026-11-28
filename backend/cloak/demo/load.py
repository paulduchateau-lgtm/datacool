"""Creates the Nova Industrie project and imports the generated files.

Imports only (encrypted storage, format checks). Extraction, OCR and
detection arrive in Phase 3.
"""

from pathlib import Path

from cloak.config import get_settings
from cloak.db import session_factory
from cloak.demo.generate import FILES
from cloak.documents.service import import_document
from cloak.main import build_context
from cloak.projects.service import create_project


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
