"""Model archive of the Mac application (ADR 0024).

One uncompressed tar per model, ``<name>/…`` inside, built reproducibly from a
folder made by ``datacool models download``: same files → same bytes → same
SHA-256. The application knows the expected size and digest
(``catalog.ARCHIVES``) and installs nothing else.

Installation never trusts the tar: size and digest are checked first, then
only regular files and folders under ``<name>/`` are extracted (tarfile
``data`` filter: no absolute path, no ``..``, no link, no device), into a
``.part`` folder renamed at the end.
"""

import hashlib
import io
import json
import shutil
import tarfile
from pathlib import Path

from datacool.ner.download import is_installed, point_config_to_local_encoder

CHUNK = 1024 * 1024
# Files shipped next to the weights. Anything else in the model folder is left out.
ROOT_FILES = ("gliner_config.json", "model.safetensors", "datacool_model.json")
ENCODER_FILES = ("config.json", "spm.model", "tokenizer_config.json", "tokenizer.json")
LICENCE_DIR = Path(__file__).with_name("licences")


class ArchiveRejected(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        # archive_size_mismatch | archive_hash_mismatch | archive_invalid
        self.code = code


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _member(name: str, size: int, directory: bool = False) -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE if directory else tarfile.REGTYPE
    info.mode = 0o755 if directory else 0o644
    info.size = 0 if directory else size
    info.mtime = 0
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    return info


def build(folder: Path, name: str, out: Path) -> tuple[int, str]:
    """Reproducible tar of an installed model. The encoder path written in
    ``gliner_config.json`` is replaced by "encoder" (the builder's own path
    would leak and change the digest); it is set again at install."""
    if not is_installed(folder.parent, folder.name):
        raise FileNotFoundError(folder)
    entries: list[tuple[str, bytes | Path]] = []
    for filename in ROOT_FILES:
        path = folder / filename
        if filename == "gliner_config.json":
            config = json.loads(path.read_text())
            config["model_name"] = "encoder"
            entries.append((filename, json.dumps(config, indent=2, sort_keys=True).encode()))
        else:
            entries.append((filename, path))
    entries += [(f"encoder/{f}", folder / "encoder" / f) for f in ENCODER_FILES]
    entries += [(f"licences/{p.name}", p) for p in sorted(LICENCE_DIR.iterdir()) if p.is_file()]

    out.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out, "w", format=tarfile.PAX_FORMAT) as tar:
        for directory in ("", "/encoder", "/licences"):
            tar.addfile(_member(f"{name}{directory}", 0, directory=True))
        for arcname, source in entries:
            if isinstance(source, bytes):
                tar.addfile(_member(f"{name}/{arcname}", len(source)), io.BytesIO(source))
            else:
                with source.open("rb") as fh:
                    tar.addfile(_member(f"{name}/{arcname}", source.stat().st_size), fh)
    return out.stat().st_size, sha256_file(out)


def verify(path: Path, size: int, sha256: str) -> None:
    if path.stat().st_size != size:
        raise ArchiveRejected("archive_size_mismatch")
    if sha256_file(path) != sha256:
        raise ArchiveRejected("archive_hash_mismatch")


def install(models_dir: Path, name: str, archive: Path, size: int, sha256: str) -> Path:
    """Verifies then extracts ``archive`` as ``<models_dir>/<name>``. The
    archive file is deleted in every case (kept nowhere once used)."""
    try:
        verify(archive, size, sha256)
        part = models_dir / f".{name}.part"
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir(parents=True, mode=0o700)
        try:
            with tarfile.open(archive, "r:") as tar:
                members = tar.getmembers()
                for member in members:
                    inside = member.name == name or member.name.startswith(f"{name}/")
                    if not inside or not (member.isfile() or member.isdir()):
                        raise ArchiveRejected("archive_invalid")
                tar.extractall(part, members=members, filter="data")
        except (tarfile.TarError, OSError) as exc:
            shutil.rmtree(part, ignore_errors=True)
            raise ArchiveRejected("archive_invalid") from exc
        except ArchiveRejected:
            shutil.rmtree(part, ignore_errors=True)
            raise
        if not is_installed(part, name):
            shutil.rmtree(part, ignore_errors=True)
            raise ArchiveRejected("archive_invalid")
        target = models_dir / name
        shutil.rmtree(target, ignore_errors=True)
        (part / name).rename(target)
        shutil.rmtree(part, ignore_errors=True)
        point_config_to_local_encoder(target)
        return target
    finally:
        archive.unlink(missing_ok=True)
