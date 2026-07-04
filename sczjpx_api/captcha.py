"""Plain image captcha (4-digit numeric) for sczjpx.com."""
from __future__ import annotations

import random
import time
from typing import TYPE_CHECKING

import ddddocr

from .captcha_limiter import mark_captcha_attempt, wait_before_captcha

if TYPE_CHECKING:
    from .client import HttpClient


class PlainCaptchaSolver:
    def __init__(self) -> None:
        self._ocr = ddddocr.DdddOcr(show_ad=False)

    def fetch_and_solve(self, client: "HttpClient") -> str:
        wait_before_captcha()
        mark_captcha_attempt()
        params = {"r": f"{time.time():.6f}{random.randint(0, 9999)}"}
        img = client.get_bytes(client.captcha_url(), params=params)
        text = self._ocr.classification(img).strip()
        if not text:
            raise RuntimeError("captcha OCR returned empty text")
        return text
