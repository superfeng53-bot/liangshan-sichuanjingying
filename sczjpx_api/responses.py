from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class SessionExpiredError(PermissionError):
    """Raised when the site indicates the session is no longer valid."""


_SESSION_KEYWORDS = (
    "未登录",
    "nologin",
    "会话已失效",
    "cookie 无效",
    "session expired",
    "登录超时",
    "跳转提示",
    "请先登录",
    "请登录",
)


def is_session_expired(exc_or_msg: Any) -> bool:
    if isinstance(exc_or_msg, (PermissionError, SessionExpiredError)):
        return True
    text = str(exc_or_msg or "").lower()
    return any(m.lower() in text for m in _SESSION_KEYWORDS)


@dataclass
class ApiResponse:
    ok: bool
    raw: dict[str, Any]
    message: str
    code: str | int | None = None
    hint: str = ""
    data: Any = None


def parse_code_response(data: dict[str, Any], *, ok_values: tuple[int, ...] = (1, 200)) -> ApiResponse:
    code = data.get("code")
    try:
        code_int = int(code) if code is not None else None
    except (TypeError, ValueError):
        code_int = None
    ok = code_int in ok_values
    msg = str(data.get("msg") or "")
    return ApiResponse(ok=ok, raw=data, message=msg, code=code_int, data=data.get("data"))


MSG_HINTS = {
    "验证码错误": "刷新验证码后重试",
    "密码错误": "检查账号密码",
    "购物车为空": "先加入课程再结算",
    "课程不存在或已下架": "确认 course_id 有效",
}
