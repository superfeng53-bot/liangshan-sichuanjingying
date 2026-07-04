# Phase 3 Verification Report — SCZJPX

日期：2026-06-29

## Definition of Done

| 项 | 状态 | 证据 |
|----|------|------|
| `SessionManager` 按 `user_id` 隔离 `HttpClient` | pass | `sczjpx_api/session_manager.py` → `get_client()` |
| `ensure_session` 返回 `(reused, cookies, user_info, error)`，probe 成功跳过登录 | pass | 5 次 `ensure_session_with_profile_probe` → **5/5 reused=True** |
| `captcha_limiter` 全局冷却 + 最小间隔 + 识别失败退避 | pass | 连续 5 次 `wait_before_captcha`+`mark_captcha_attempt`，间隔 4/4 ≥ 1.2s；状态文件 `data/captcha-state.json` |
| `client.py` 有 `form_post_safe` / `json_post_safe` / `form_get_html` | pass | `sczjpx_api/client.py`；4xx 不重试 |
| 登录重试与业务重试分离 | pass | 登录：`login.py`+`captcha_limiter`；业务：`session_retry.call_with_session_retry` |
| `responses.is_session_expired` 统一判断 | pass | `sczjpx_api/responses.py`；单元断言 5/5 pass |

## Smoke Tests

### Token 复用（5 次）

```
run 1–5: reused=True
TOKEN_REUSE: 5/5
```

命令：`python3` 脚本调用 `ensure_session_with_profile_probe`（见 handoff）。

### 验证码限频

```
attempt 2–5: wait≈1.20s（MIN_INTERVAL_SEC=1.2）
min_interval_enforced: 4/4
```

### 业务会话

```
python3 -m sczjpx_api.cli_login --check → session_ok
python3 -m sczjpx_api.cli_course year-courses --year 2026 → 返回课程列表 JSON
```

## 新增/修改文件

- `sczjpx_api/captcha_limiter.py`（新建）
- `sczjpx_api/session_retry.py`（新建）
- `sczjpx_api/session_manager.py`（增强 ensure_session / relogin / 用户名锁 / 冷却）
- `sczjpx_api/responses.py`（`is_session_expired` / `SessionExpiredError`）
- `sczjpx_api/client.py`（`json_post_safe` / `form_get_html` / 4xx 不重试）
- `sczjpx_api/login.py`（接入 captcha_limiter）
- `sczjpx_api/captcha.py`（拉码前 wait + mark）
- `sczjpx_api/__init__.py`（`configure_state_file`）
- `sczjpx_api/cli_login.py`（`--ensure` 选项）

## Gaps

无阻塞项。SSL_VERIFY 未启用（当前环境 HTTPS 正常）。
