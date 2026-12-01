"""Entry point of Datacool.app (ADR 0023).

``freeze_support`` comes first: the GLiNER child process (ADR 0019) is started
with ``spawn``, which relaunches this frozen executable; the call turns that
relaunch into the child instead of a second application.
"""

import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from datacool.desktop.app import main

    raise SystemExit(main())
