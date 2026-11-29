"""Application logs without document content.

Exception messages can quote what was being processed (a name, a cell): by
default a logged exception keeps its type and its call stack (files, lines,
functions) but not its message. ``DATACOOL_LOG_EXCEPTION_DETAILS=true`` turns
messages back on for a debugging session, explicitly.
"""

import logging
import traceback


class RedactingFormatter(logging.Formatter):
    def __init__(self, fmt: str | None = None, details: bool = False) -> None:
        super().__init__(fmt or "%(asctime)s %(levelname)s %(name)s %(message)s")
        self.details = details

    def format(self, record: logging.LogRecord) -> str:
        """Ignore any exception text cached on the record by another handler
        (logging caches it after the first format): it may be unredacted."""
        cached, record.exc_text = record.exc_text, None
        try:
            return super().format(record)
        finally:
            record.exc_text = cached

    def formatException(self, ei) -> str:  # type: ignore[no-untyped-def]
        if self.details:
            return super().formatException(ei)
        lines, exc = [], ei[1]
        while exc is not None:
            frames = traceback.extract_tb(exc.__traceback__)
            where = " ← ".join(f"{f.filename.rsplit('/', 2)[-1]}:{f.lineno} {f.name}" for f in reversed(frames[-6:]))
            lines.append(f"{type(exc).__name__} [message masqué] ({where})")
            exc = exc.__cause__ or exc.__context__
        return "\n".join(lines)


def install(details: bool = False) -> None:
    """Every handler of the root logger gets the redacting formatter."""
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    for handler in root.handlers:
        handler.setFormatter(RedactingFormatter(details=details))
    root.setLevel(logging.INFO)
