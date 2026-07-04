# Phase 1 Verification Report — 四川精英人才教育培训中心

| DoD 项 | 状态 | 证据 |
|--------|------|------|
| `docs/LOGIN_FLOW.md` | pass | `docs/LOGIN_FLOW.md` |
| `sczjpx_api/captcha.py`（ddddocr） | pass | C 类数字 OCR，`PlainCaptchaSolver` |
| `sczjpx_api/login.py` + `LoginResult` | pass | `sczjpx_api/login.py` |
| `sczjpx_api/cli_login.py` 可登录并写 cookies | pass | `python -m sczjpx_api.cli_login` → exit 0 |
| `data/account.json` 存在且 gitignore | pass | `data/account.json` + `.gitignore` |
| 测试账号登录成功 ≥1 次 | pass | CLI 登录成功，`user_id=55405` |

## 验证码族

**C 类** — 4 位数字 PNG，`ddddocr.classification`。

## 侦察限制

内置浏览器 MCP（`cursor-ide-browser`）未启用；采用登录页 HTML 解析 + HTTP 对照完成 Phase 1。见 `docs/gaps/PHASE1_gaps.md`。
