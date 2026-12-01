"""Fake download child for tests (ADR 0024): same pipe protocol as
``datacool.ner.installer.fetch``, reads a local file instead of the network.
The "URL" is a file path. It also records what the child can see in
``FAKE_FETCH_PROBE``, to check it inherits no DATACOOL_* variable."""

import json
import os
import shutil
import time


def fetch(conn, url: str, dest: str, size: int) -> None:  # type: ignore[no-untyped-def]
    probe = os.environ.get("FAKE_FETCH_PROBE")
    if probe:
        with open(probe, "w") as fh:
            json.dump(sorted(k for k in os.environ if k.startswith("DATACOOL_")), fh)
    if os.environ.get("FAKE_FETCH_HANG"):
        time.sleep(60)
    if not os.path.exists(url):
        conn.send(("error", "download_failed"))
        return
    shutil.copyfile(url, dest)
    conn.send(("progress", os.path.getsize(dest)))
    conn.send(("done",))
