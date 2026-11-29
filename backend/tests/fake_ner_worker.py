"""Fake GLiNER child process for tests (ADR 0019): same pipe protocol and the
same isolation as ``datacool.ner.worker.serve``, no model. Behaviour is set by
environment variables read at start (the child inherits them):

- FAKE_NER_LOAD_DELAY: seconds to "load";
- FAKE_NER_STARTS: file where each start appends its pid;
- FAKE_NER_FAIL_LOAD: refuse to load (model_load_failed).

Texts: "__hang__" blocks (to kill the process mid-detection), "__probe__"
reports what the process can see; otherwise "Firstname Lastname" pairs are
returned as entities of the first label.
"""

import json
import os
import re
import socket
import time

from datacool.ner.worker import isolate


def _probe() -> dict:
    try:
        socket.create_connection(("127.0.0.1", 9), timeout=1).close()
        network = "open"
    except OSError as exc:
        network = "blocked" if "disabled" in str(exc) else "error"
    return {"network": network, "hf_offline": os.environ.get("HF_HUB_OFFLINE"),
            "datacool_env": sorted(k for k in os.environ if k.startswith("DATACOOL_"))}


def serve(conn, folder: str, onnx_file: str | None) -> None:  # type: ignore[no-untyped-def]
    isolate()
    time.sleep(float(os.environ.get("FAKE_NER_LOAD_DELAY", "0")))
    if os.environ.get("FAKE_NER_STARTS"):
        with open(os.environ["FAKE_NER_STARTS"], "a") as fh:
            fh.write(f"{os.getpid()}\n")
    if os.environ.get("FAKE_NER_FAIL_LOAD"):
        conn.send(("error", "model_load_failed"))
        return
    conn.send(("ready", 0.0))
    while True:
        try:
            message = conn.recv()
        except (EOFError, OSError):
            return
        if message[0] != "infer":
            return
        _, texts, labels, _threshold = message
        out = []
        for text in texts:
            if "__hang__" in text:
                time.sleep(3600)
            if "__probe__" in text:
                out.append([{"start": 0, "end": 0, "label": json.dumps(_probe()), "score": 1.0}])
                continue
            out.append([{"start": m.start(), "end": m.end(), "label": labels[0], "score": 0.9}
                        for m in re.finditer(r"\b[A-Z][a-zé]+ [A-Z][a-z]+\b", text)])
        conn.send(("ok", out))
