# PyInstaller recipe for Datacool.app (ADR 0023). Built by scripts/build-mac-app.sh,
# from backend/ with the "desktop" dependency group and the "ner" extra installed.
# One-folder mode: faster start than one-file, and no extraction to a temp folder.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

ROOT = Path(SPECPATH).resolve().parents[1]  # noqa: F821 (SPECPATH set by PyInstaller)
BACKEND = ROOT / "backend"
VERSION = next(line.split('"')[1] for line in (BACKEND / "datacool" / "__init__.py").read_text().splitlines()
               if line.startswith("__version__"))

datas = [
    (str(ROOT / "frontend" / "dist"), "frontend"),
    # Alembic loads revisions from files, by path: they must stay .py files on disk.
    (str(BACKEND / "datacool" / "migrations"), "datacool/migrations"),
    (str(ROOT / "LICENSE"), "."),
    (str(ROOT / "NOTICE"), "."),
]
datas += collect_data_files("gliner")
datas += collect_data_files("faker")
datas += collect_data_files("reportlab")  # standard fonts metrics for the PDF text layer
# Libraries that read their own version or entry points at import time.
for dist in ("gliner", "transformers", "tokenizers", "huggingface-hub", "safetensors", "torch", "keyring",
             "fastapi", "uvicorn", "pydantic", "sqlalchemy", "alembic", "tqdm", "regex",
             "packaging", "filelock", "numpy", "pyyaml", "requests"):
    try:
        datas += copy_metadata(dist)
    except Exception:  # not installed in this environment: nothing to copy
        pass

hiddenimports = (
    collect_submodules("datacool", filter=lambda name: not name.startswith("datacool.demo"))
    + collect_submodules("gliner")
    + collect_submodules("uvicorn")
    + collect_submodules("faker.providers")
    + ["keyring.backends.macOS", "transformers.models.deberta_v2"]
)

a = Analysis(  # noqa: F821
    [str(ROOT / "packaging" / "mac" / "datacool_app.py")],
    pathex=[str(BACKEND)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "onnx", "onnxruntime", "pytest", "_pytest", "matplotlib", "IPython",
              "jupyter", "notebook", "datacool.demo", "tensorboard", "torchvision", "torchaudio"],
    noarchive=False,
    # python-docx finds its XML templates through "<package>/parts/../templates":
    # its modules must exist as files on disk, not only inside the archive.
    module_collection_mode={"docx": "py"},
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Datacool",
    console=False,
    target_arch="arm64",
    codesign_identity=None,  # ad hoc here; Developer ID signing is a separate step (ADR 0023)
)
coll = COLLECT(exe, a.binaries, a.datas, name="Datacool")  # noqa: F821
app = BUNDLE(  # noqa: F821
    coll,
    name="Datacool.app",
    icon=str(ROOT / "packaging" / "mac" / "icon" / "Datacool.icns"),
    bundle_identifier="fr.datacool.studio",
    version=VERSION,
    info_plist={
        "CFBundleName": "Datacool",
        "CFBundleDisplayName": "Datacool",
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        "LSUIElement": True,  # menu bar icon only, no Dock icon
        "LSMinimumSystemVersion": "13.0",
        "LSArchitecturePriority": ["arm64"],
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": "Apache License 2.0",
    },
)
