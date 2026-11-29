"""Install-time download into ``<models_dir>/<name>/``, self-contained:
the GLiNER config is rewritten to point at the local encoder folder, so
loading never contacts the hub."""

import json
import shutil
from pathlib import Path

from datacool.ner.catalog import ENCODER_FILES, MODELS, ModelSpec


def download(models_dir: Path, name: str) -> Path:
    from huggingface_hub import hf_hub_download

    spec = MODELS[name]
    target = models_dir / name
    tmp = models_dir / f".{name}.part"
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "encoder").mkdir(parents=True, mode=0o700)
    for filename in ("gliner_config.json", spec.weights):
        hf_hub_download(spec.repo, filename, revision=spec.revision, local_dir=tmp)
    for filename in ENCODER_FILES:
        hf_hub_download(spec.encoder_repo, filename, revision=spec.encoder_revision, local_dir=tmp / "encoder")
    _build_fast_tokenizer(tmp / "encoder")
    if spec.weights.endswith(".bin"):
        _convert_to_safetensors(tmp / spec.weights)
    config = json.loads((tmp / "gliner_config.json").read_text())
    (tmp / "gliner_config.json").write_text(json.dumps(config, indent=2))  # encoder path set at load time
    (tmp / "datacool_model.json").write_text(json.dumps(
        {"name": spec.name, "repo": spec.repo, "revision": spec.revision, "licence": spec.licence}, indent=2))
    for cache in (tmp / ".cache", tmp / "encoder" / ".cache"):
        shutil.rmtree(cache, ignore_errors=True)  # hub download metadata, not needed offline
    shutil.rmtree(target, ignore_errors=True)
    tmp.rename(target)
    point_config_to_local_encoder(target)
    return target


def point_config_to_local_encoder(folder: Path) -> None:
    """GLiNER resolves ``model_name`` as a hub id or a path: make it the
    absolute path of the bundled encoder files (folders may move)."""
    path = folder / "gliner_config.json"
    config = json.loads(path.read_text())
    encoder = str((folder / "encoder").resolve())
    if config.get("model_name") != encoder:
        config["model_name"] = encoder
        path.write_text(json.dumps(config, indent=2))


def _build_fast_tokenizer(encoder: Path) -> None:
    """Convert the SentencePiece model to tokenizer.json once, at install."""
    from transformers import AutoTokenizer

    AutoTokenizer.from_pretrained(str(encoder), local_files_only=True).save_pretrained(str(encoder))


def _convert_to_safetensors(path: Path) -> None:
    import torch
    from safetensors.torch import save_file

    # weights_only=True: tensors only, any pickled code object is refused.
    state = torch.load(path, map_location="cpu", weights_only=True)
    save_file({k: v.contiguous() for k, v in state.items()}, path.with_name("model.safetensors"))
    path.unlink()


def is_installed(models_dir: Path, name: str) -> bool:
    folder = models_dir / name
    return (folder / "model.safetensors").is_file() and (folder / "encoder" / "tokenizer.json").is_file()


def export_onnx(models_dir: Path, name: str) -> Path:
    """Export a downloaded model to ONNX (fp32 and int8) in
    ``<models_dir>/<name>-onnx/``. Local only: nothing is downloaded."""
    from gliner import GLiNER

    point_config_to_local_encoder(models_dir / name)
    model = GLiNER.from_pretrained(str(models_dir / name), local_files_only=True)
    target = models_dir / f"{name}-onnx"
    model.export_to_onnx(target, quantize=True)
    return target


def onnx_installed(models_dir: Path, name: str, filename: str) -> bool:
    folder = models_dir / f"{name}-onnx"
    return (folder / filename).is_file() and (folder / "gliner_config.json").is_file()
