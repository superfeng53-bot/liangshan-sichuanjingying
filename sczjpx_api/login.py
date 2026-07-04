"""HTTP login for 四川精英人才教育培训中心 (sczjpx.com)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .captcha import PlainCaptchaSolver
from .captcha_limiter import (
    CaptchaRateLimitError,
    is_captcha_rate_limited,
    report_rate_limited,
    report_recognition_failure,
    report_recognition_success,
)
from .client import HttpClient
from .config import LOGIN_PAGE, LOGIN_PATH


@dataclass
class LoginResult:
    success: bool
    message: str
    session_key: str | None = None
    user_info: dict[str, Any] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)
    raw_response: dict[str, Any] = field(default_factory=dict)
    hint: str = ""
    rate_limited: bool = False
    retry_after: float = 0.0


class LoginService:
    def __init__(self, client: HttpClient, max_captcha_retries: int = 5) -> None:
        self.client = client
        self.solver = PlainCaptchaSolver()
        self.max_captcha_retries = max_captcha_retries

    def login(self, username: str, password: str) -> LoginResult:
        self.client.warm_login_page()
        last_err = ""
        for _ in range(self.max_captcha_retries):
            try:
                code = self.solver.fetch_and_solve(self.client)
            except CaptchaRateLimitError as exc:
                return LoginResult(
                    success=False,
                    message=str(exc),
                    rate_limited=True,
                    retry_after=exc.retry_after,
                )
            except Exception as exc:
                last_err = str(exc)
                report_recognition_failure(last_err)
                continue

            resp = self.client.form_post(
                LOGIN_PATH,
                {
                    "mobile": username,
                    "password": password,
                    "code": code,
                    "remember": "",
                },
            )
            if resp.get("code") == 1:
                report_recognition_success()
                user_info = resp.get("result") or {}
                if isinstance(user_info, dict):
                    self.client.user_profile = user_info
                return LoginResult(
                    success=True,
                    message=str(resp.get("msg") or "登录成功"),
                    session_key=str(user_info.get("user_id") or self.client.export_cookies().get("user_id") or ""),
                    cookies=self.client.export_cookies(),
                    user_info=user_info if isinstance(user_info, dict) else {},
                    raw_response=resp,
                )

            last_err = str(resp.get("msg") or "登录失败")
            msg_lower = last_err.lower()
            if is_captcha_rate_limited(last_err):
                retry_after = report_rate_limited(last_err)
                return LoginResult(
                    success=False,
                    message=last_err,
                    raw_response=resp,
                    hint="验证码请求过于频繁，请稍后再试",
                    rate_limited=True,
                    retry_after=retry_after,
                )
            if any(k in last_err for k in ("验证码", "captcha", "code")):
                report_recognition_failure(last_err)
                continue
            return LoginResult(
                success=False,
                message=last_err,
                raw_response=resp,
                hint=self._hint(last_err),
                rate_limited="频繁" in last_err or "limit" in msg_lower,
            )

        return LoginResult(
            success=False,
            message=f"验证码重试{self.max_captcha_retries}次仍失败: {last_err}",
            hint="检查 OCR 准确度或验证码是否过期",
        )

    @staticmethod
    def _hint(err: str) -> str:
        if "密码" in err:
            return "确认账号密码是否正确"
        if "验证码" in err:
            return "验证码识别失败，可重试"
        if "手机" in err or "账号" in err:
            return "确认手机号/账号格式"
        return ""
