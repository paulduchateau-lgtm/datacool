"""Apple Vision text recognition (macOS). Runs on device; the image never
leaves the process."""

import functools
import io
import threading

import Vision  # type: ignore[import-not-found]
from Foundation import NSData  # type: ignore[import-not-found]
from PIL import Image

from datacool.ocr.engine import OcrLine

_LANGS = {"fr": "fr-FR", "en": "en-US"}
# Vision requests are not documented as thread-safe: serialise them.
_lock = threading.Lock()


class AppleVisionEngine:
    name = "apple-vision"

    def recognize(self, image: Image.Image, languages: tuple[str, ...]) -> list[OcrLine]:
        buf = io.BytesIO()
        image.convert("RGB").save(buf, "PNG")
        raw = buf.getvalue()
        data = NSData.dataWithBytes_length_(raw, len(raw))
        request = Vision.VNRecognizeTextRequest.alloc().init()
        request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        request.setRecognitionLanguages_([_LANGS.get(lang, "fr-FR") for lang in languages] or ["fr-FR"])
        # Language correction rewrites proper nouns into dictionary words, which
        # would hide names from detection: keep the raw reading.
        request.setUsesLanguageCorrection_(False)
        handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(data, None)
        with _lock:
            ok, _err = handler.performRequests_error_([request], None)
        if not ok:
            raise RuntimeError("ocr_failed")
        lines = []
        for obs in request.results() or []:
            candidate = obs.topCandidates_(1)[0]
            box = obs.boundingBox()  # origin bottom-left, normalised
            x, y, w, h = box.origin.x, box.origin.y, box.size.width, box.size.height
            lines.append(OcrLine(str(candidate.string()), float(candidate.confidence()), (x, 1 - y - h, w, h),
                                 range_box=functools.partial(_range_box, candidate)))
        # Reading order: top to bottom, then left to right.
        lines.sort(key=lambda line: (round(line.bbox[1], 2), line.bbox[0]) if line.bbox else (0, 0))
        return lines


def _range_box(candidate, start: int, end: int) -> tuple[float, float, float, float] | None:  # type: ignore[no-untyped-def]
    """Box of characters [start, end) of a recognised line, top-left origin."""
    from Foundation import NSMakeRange  # type: ignore[import-not-found]

    with _lock:
        observation, _err = candidate.boundingBoxForRange_error_(NSMakeRange(start, end - start), None)
    if observation is None:
        return None
    box = observation.boundingBox()
    x, y, w, h = box.origin.x, box.origin.y, box.size.width, box.size.height
    return (x, 1 - y - h, w, h)
