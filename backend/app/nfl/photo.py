"""The progressive reveal: the server draws a degraded copy of the headshot.

The browser never gets the image's address or a sharper picture than the wrong guesses have
earned. The source is read into memory and passed on degraded; nothing is written to disk.
"""

import io
import urllib.request
from functools import lru_cache

from PIL import Image

PIXELS = (10, 20, 40)  # width of the picture at 0, 1 and 2 wrong guesses
WORTH = (1.0, 0.7, 0.4)  # share of the points left at each step
SIZE = (320, 400)
MAX_BYTES = 5_000_000


class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        if not newurl.startswith("https://"):
            raise OSError("redirected away from https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_HttpsOnly)


@lru_cache(maxsize=64)
def fetch(url: str) -> bytes:
    """`url` comes from our own players table, never from a request."""
    if not url.startswith("https://"):
        raise OSError("not an https image")
    with _opener.open(url, timeout=10) as r:
        data: bytes = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise OSError("image too large")
    return data


def degrade(data: bytes, step: int) -> bytes:
    try:
        with Image.open(io.BytesIO(data)) as img:
            rgb = img.convert("RGB")
    except Image.DecompressionBombError as e:
        raise OSError("image too large") from e
    width = PIXELS[min(step, len(PIXELS) - 1)]
    small = rgb.resize((width, width * SIZE[1] // SIZE[0]), Image.Resampling.BOX)
    out = io.BytesIO()
    small.resize(SIZE, Image.Resampling.NEAREST).save(out, "JPEG", quality=80)
    return out.getvalue()
