from __future__ import annotations

import json
import threading
from collections.abc import Callable
from pathlib import Path

from .captcha_limiter import (
    CaptchaRateLimitError,
    format_cooldown_message,
    get_cooldown_remaining,
)
from .certificate import CertificateService
from .client import HttpClient
from .course import CourseService
from .exam import ExamService
from .login import LoginResult, LoginService
from .member import MemberService
from .study import StudyService
from .year_runner import YearTaskRunner


_username_locks: dict[str, threading.Lock] = {}
_username_locks_guard = threading.Lock()


def _username_login_lock(username: str) -> threading.Lock:
    with _username_locks_guard:
        if username not in _username_locks:
            _username_locks[username] = threading.Lock()
        return _username_locks[username]


class SessionManager:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._clients: dict[str, HttpClient] = {}

    def get_client(self, user_id: str) -> HttpClient:
        with self._lock:
            if user_id not in self._clients:
                self._clients[user_id] = HttpClient(user_id=user_id)
            return self._clients[user_id]

    def remove(self, user_id: str) -> None:
        with self._lock:
            self._clients.pop(user_id, None)

    def load_user_cookies_file(self, user_id: str, cookies_path: str | Path) -> HttpClient:
        client = self.get_client(user_id)
        cookies = json.loads(Path(cookies_path).read_text(encoding="utf-8"))
        client.load_cookies(cookies)
        return client

    def login_user(self, user_id: str, username: str, password: str) -> LoginResult:
        remaining = get_cooldown_remaining()
        if remaining > 0:
            return LoginResult(
                success=False,
                message=format_cooldown_message(remaining),
                rate_limited=True,
                retry_after=remaining,
            )
        with _username_login_lock(username):
            client = self.get_client(user_id)
            return LoginService(client).login(username, password)

    def relogin_user(self, user_id: str, username: str, password: str) -> LoginResult:
        self.remove(user_id)
        return self.login_user(user_id, username, password)

    def ensure_session(
        self,
        user_id: str,
        username: str,
        password: str,
        cookies: dict[str, str] | None = None,
        *,
        probe: Callable[[], None] | None = None,
        require_probe: bool = False,
    ) -> tuple[bool, dict[str, str], dict | None, str | None]:
        """Returns (reused_token, cookies, user_info, error_message)."""
        if cookies:
            try:
                client = self.get_client(user_id)
                client.load_cookies(cookies)
                if client.is_logged_in():
                    if probe is not None:
                        try:
                            probe()
                        except Exception:
                            if require_probe:
                                raise
                    user_info = dict(client.user_profile) if client.user_profile else None
                    return True, client.export_cookies(), user_info, None
            except Exception:
                pass

        self.remove(user_id)
        result = self.login_user(user_id, username, password)
        if not result.success:
            self.remove(user_id)
            return False, {}, None, result.message
        return False, result.cookies, dict(result.user_info) if result.user_info else None, None

    def ensure_session_with_profile_probe(
        self,
        user_id: str,
        username: str,
        password: str,
        cookies: dict[str, str] | None = None,
    ) -> tuple[bool, dict[str, str], dict | None, str | None]:
        def _probe() -> None:
            profile = self.get_member_service(user_id).get_profile()
            if not profile.get("user_id") and not profile.get("mobile"):
                raise RuntimeError("profile probe returned empty")

        return self.ensure_session(
            user_id,
            username,
            password,
            cookies,
            probe=_probe,
            require_probe=True,
        )

    def get_member_service(self, user_id: str) -> MemberService:
        return MemberService(self.get_client(user_id))

    def get_course_service(self, user_id: str) -> CourseService:
        return CourseService(self.get_client(user_id))

    def get_study_service(self, user_id: str) -> StudyService:
        return StudyService(self.get_client(user_id))

    def get_exam_service(self, user_id: str) -> ExamService:
        return ExamService(self.get_client(user_id))

    def get_certificate_service(self, user_id: str) -> CertificateService:
        return CertificateService(self.get_client(user_id))

    def get_year_runner(self, user_id: str) -> YearTaskRunner:
        client = self.get_client(user_id)
        return YearTaskRunner(
            CourseService(client),
            StudyService(client),
            CertificateService(client),
            ExamService(client),
        )


_default: SessionManager | None = None
_lock = threading.Lock()


def get_session_manager() -> SessionManager:
    global _default
    with _lock:
        if _default is None:
            _default = SessionManager()
        return _default
