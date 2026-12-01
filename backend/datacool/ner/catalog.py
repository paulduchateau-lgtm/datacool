"""Pinned model revisions. Downloads happen at install time only
(``datacool models download``); processing runs with the hub offline.

Only safetensors weights are loaded. A model published as a pickle
(``pytorch_model.bin``) is converted once with torch's restricted loader
(``weights_only=True``, which refuses executable objects) and only the
converted copy is used afterwards.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    name: str
    repo: str
    revision: str
    licence: str
    weights: str  # file to fetch from the repo
    encoder_repo: str = "microsoft/mdeberta-v3-base"
    encoder_revision: str = "a0484667b22365f84929a935b5e50a51f71f159d"  # MIT


MODELS = {
    "gliner_multi-v2.1": ModelSpec("gliner_multi-v2.1", "urchade/gliner_multi-v2.1",
                                   "443d26d654e0324125a96bebd8e796c14ff2efe6", "Apache-2.0", "model.safetensors"),
    "gliner_multi_pii-v1": ModelSpec("gliner_multi_pii-v1", "urchade/gliner_multi_pii-v1",
                                     "1fcf13e85f4eef5394e1fcd406cf2ca9ea82351d", "Apache-2.0", "pytorch_model.bin"),
}
DEFAULT_MODEL = "gliner_multi-v2.1"


@dataclass(frozen=True)
class ArchiveSpec:
    """Model archive published with Datacool's GitHub releases (ADR 0024),
    built by ``datacool models archive``. A new archive needs a new release
    of the application: size and digest are pinned here."""

    url: str
    size: int
    sha256: str


ARCHIVES = {
    "gliner_multi-v2.1": ArchiveSpec(
        "https://github.com/paulduchateau-lgtm/datacool/releases/download/"
        "model-gliner_multi-v2.1-443d26d6/gliner_multi-v2.1-443d26d6.tar",
        1_176_197_120,
        "77786922b7a2e9d4b3eddcd8adf50b3a8908b03e602c4a48e5853dd6864b6bd5",
    ),
}
# Encoder files needed to rebuild the architecture and tokenizer (no weights).
ENCODER_FILES = ("config.json", "spm.model", "tokenizer_config.json")

# Runtime variants of a downloaded model, exported locally (never downloaded):
# "<name>-onnx" (fp32) and "<name>-onnx-int8" (dynamic int8 quantisation).
ONNX_SUFFIXES = {"-onnx": "model.onnx", "-onnx-int8": "model_quantized.onnx"}


def split_variant(name: str) -> tuple[str, str | None]:
    """("gliner_multi-v2.1-onnx-int8") → ("gliner_multi-v2.1", "model_quantized.onnx")."""
    for suffix, filename in sorted(ONNX_SUFFIXES.items(), key=lambda x: -len(x[0])):
        if name.endswith(suffix):
            return name[: -len(suffix)], filename
    return name, None
