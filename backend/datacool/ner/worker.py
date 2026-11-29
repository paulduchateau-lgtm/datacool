"""GLiNER child process (ADR 0019).

Started with the ``spawn`` method: a fresh interpreter that inherits none of
the parent's memory (no master key, no project key, nothing from the vault).
It loads the model, answers inference requests over a pipe, and exits when
asked to or when the parent goes away. Ending the process is the only reliable
way to give the model's memory back to the system.

Only codes cross the pipe on failure, never an exception text: it could quote
the text being analysed. Nothing is logged here.
"""

import os
import time

# Wire format: parent → ("infer", texts, labels, threshold) | ("stop",)
#              child  → ("ready", load_seconds) | ("ok", predictions) | ("error", code)


def isolate() -> None:
    """Hub offline (a missing file raises instead of downloading) and no
    outgoing connection at all from this process, whatever a library tries."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    import socket

    def refused(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise OSError("network disabled in the NER process")

    socket.socket.connect = refused  # type: ignore[method-assign]
    socket.socket.connect_ex = refused  # type: ignore[method-assign]
    socket.create_connection = refused  # type: ignore[assignment]
    socket.getaddrinfo = refused  # type: ignore[assignment]


def _load(folder: str, onnx_file: str | None):  # type: ignore[no-untyped-def]
    from gliner import GLiNER
    from transformers.utils import logging as hf_logging

    # Silences a transformers warning about a Mistral tokenizer regex that
    # does not apply to mDeBERTa (identical tokens checked, ADR 0008).
    hf_logging.set_verbosity_error()
    if onnx_file:
        return GLiNER.from_pretrained(folder, local_files_only=True, load_onnx_model=True, onnx_model_file=onnx_file)
    model = GLiNER.from_pretrained(folder, local_files_only=True, map_location="cpu")
    model.eval()
    return model


def serve(conn, folder: str, onnx_file: str | None) -> None:  # type: ignore[no-untyped-def]
    isolate()
    started = time.monotonic()
    try:
        import gliner  # noqa: F401
    except ImportError:
        conn.send(("error", "ner_dependencies_missing"))
        return
    try:
        model = _load(folder, onnx_file)
    except Exception:  # corrupt or incompatible files: a code, never the message
        conn.send(("error", "model_load_failed"))
        return
    conn.send(("ready", round(time.monotonic() - started, 1)))
    while True:
        try:
            message = conn.recv()
        except (EOFError, OSError):  # parent gone: nothing left to serve
            return
        if message[0] != "infer":
            return
        _, texts, labels, threshold = message
        try:
            predictions = model.inference(texts, labels, threshold=threshold, flat_ner=True, batch_size=8)
        except Exception:
            conn.send(("error", "ner_inference_failed"))
            continue
        conn.send(("ok", [[{"start": int(e["start"]), "end": int(e["end"]), "label": e["label"],
                            "score": float(e["score"])} for e in entities] for entities in predictions]))
