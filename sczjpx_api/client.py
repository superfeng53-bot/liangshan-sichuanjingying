from __future__ import annotations

import random
import time
from typing import Any

import requests

from .config import (
    BASE_URL,
    CAPTCHA_PATH,
    CAPTCHA_QUERY,
    DEFAULT_USER_AGENT,
    LOGIN_PAGE,
    SESSION_CHECK_PATH,
)


class HttpClient:
    def __init__(self, base_url: str = BASE_URL, user_id: str | None = None) -> None:
        self.user_id = user_id or str(id(self))
        self.base_url = base_url.rstrip("/")
        self.user_profile: dict[str, Any] | None = None
        self.session = requests.Session()
        self._default_referer = f"{self.base_url}{LOGIN_PAGE}"
        self.session.headers.update({
            "User-Agent": DEFAULT_USER_AGENT,
            "Referer": self._default_referer,
        })

    def set_referer(self, path_or_url: str) -> None:
        if path_or_url.startswith("http"):
            self.session.headers["Referer"] = path_or_url
        else:
            self.session.headers["Referer"] = f"{self.base_url}{path_or_url}"

    def get_text(self, path: str, *, params: dict[str, Any] | None = None, referer: str | None = None) -> str:
        return self.form_get_html(path, params=params, referer=referer)

    @staticmethod
    def _should_retry_request(exc: requests.RequestException) -> bool:
        if isinstance(exc, requests.HTTPError) and exc.response is not None:
            status = exc.response.status_code
            if 400 <= status < 500:
                return False
        return True

    def _backoff_sleep(self, attempt: int) -> None:
        jitter = random.uniform(0, 0.5)
        time.sleep(2.0 * (2 ** attempt) + jitter)

    def form_get_html(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        referer: str | None = None,
        attempts: int = 4,
    ) -> str:
        if referer:
            self.set_referer(referer)
        last: Exception | None = None
        url = f"{self.base_url}{path}"
        for i in range(attempts):
            try:
                r = self.session.get(url, params=params or {}, timeout=30)
                r.raise_for_status()
                r.encoding = r.apparent_encoding or "utf-8"
                return r.text
            except requests.RequestException as exc:
                last = exc
                if not self._should_retry_request(exc) or i + 1 == attempts:
                    break
                self._backoff_sleep(i)
        raise last  # type: ignore[misc]

    def load_cookies(self, cookies: dict[str, str]) -> None:
        self.session.cookies.clear()
        for k, v in cookies.items():
            self.session.cookies.set(k, v)

    def export_cookies(self) -> dict[str, str]:
        return self.session.cookies.get_dict()

    def warm_login_page(self) -> None:
        self.session.get(f"{self.base_url}{LOGIN_PAGE}", timeout=30)

    def captcha_url(self) -> str:
        return f"{self.base_url}{CAPTCHA_PATH}"

    def get_bytes(self, url: str, *, params: dict[str, Any] | None = None) -> bytes:
        merged = dict(CAPTCHA_QUERY)
        if params:
            merged.update(params)
        r = self.session.get(url, params=merged, timeout=30)
        r.raise_for_status()
        return r.content

    def json_post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        r = self.session.post(
            f"{self.base_url}{path}",
            json=payload,
            headers={"Content-Type": "application/json;charset=UTF-8"},
            timeout=30,
        )
        r.raise_for_status()
        return r.json()

    def json_post_safe(self, path: str, payload: dict[str, Any], *, attempts: int = 3) -> dict[str, Any]:
        last: Exception | None = None
        for i in range(attempts):
            try:
                return self.json_post(path, payload)
            except requests.RequestException as exc:
                last = exc
                if not self._should_retry_request(exc) or i + 1 == attempts:
                    break
                self._backoff_sleep(i)
        raise last  # type: ignore[misc]

    def form_post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        r = self.session.post(f"{self.base_url}{path}", data=payload, timeout=30)
        r.raise_for_status()
        return r.json()

    def form_post_safe(self, path: str, payload: dict[str, Any], *, attempts: int = 3) -> dict[str, Any]:
        last: Exception | None = None
        for i in range(attempts):
            try:
                return self.form_post(path, payload)
            except requests.RequestException as exc:
                last = exc
                if not self._should_retry_request(exc) or i + 1 == attempts:
                    break
                self._backoff_sleep(i)
        raise last  # type: ignore[misc]

    def is_logged_in(self) -> bool:
        cookies = self.export_cookies()
        if not cookies.get("PHPSESSID") or not cookies.get("user_id"):
            return False
        r = self.session.get(f"{self.base_url}{SESSION_CHECK_PATH}", timeout=30, allow_redirects=True)
        text = r.text or ""
        if "跳转提示" in text and len(text) < 4000:
            return False
        if "用户登录" in text and "pcLogin" in text:
            return False
        return r.status_code == 200 and len(text) > 4000
