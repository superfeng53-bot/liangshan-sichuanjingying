"""业务 HTTP 调用中的会话失效处理。"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from .responses import is_session_expired

T = TypeVar("T")


def call_with_session_retry(
    session_manager,
    *,
    user_id: str,
    username: str,
    password: str,
    cookies: dict | None,
    fn: Callable[[Any], T],
    on_cookies_updated: Callable[[dict, dict | None], None] | None = None,
) -> T:
    """执行 fn(client)。会话失效时 relogin 一次后重试 fn 一次。"""
    client = session_manager.get_client(user_id)
    if cookies:
        client.load_cookies(cookies)

    def _run() -> T:
        return fn(client)

    try:
        return _run()
    except Exception as exc:
        if not is_session_expired(exc):
            raise
        first_err = exc

    login_result = session_manager.relogin_user(user_id, username, password)
    success = getattr(login_result, "success", None)
    if success is None:
        success = bool(login_result)
    if not success:
        msg = getattr(login_result, "message", None) or str(first_err)
        raise RuntimeError(f"自动重登失败: {msg}") from first_err

    new_cookies = getattr(login_result, "cookies", None)
    if new_cookies is None and hasattr(client, "export_cookies"):
        new_cookies = client.export_cookies()
    user_info = getattr(login_result, "user_info", None)
    if on_cookies_updated and new_cookies:
        on_cookies_updated(new_cookies, user_info)

    try:
        return _run()
    except Exception as exc2:
        if is_session_expired(exc2):
            raise RuntimeError(f"重登后仍会话失效: {exc2}") from exc2
        raise
