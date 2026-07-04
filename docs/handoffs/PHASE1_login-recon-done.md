# Phase 1 Handoff — 四川精英人才教育培训中心

## 已完成

- 项目脚手架：`sczjpx_api` / `sczjpx_svc`
- 登录侦察文档：`docs/LOGIN_FLOW.md`
- 纯 HTTP 登录：`captcha.py` + `login.py` + `cli_login.py`
- 测试账号登录与 `--check` 会话校验通过

## 关键路径

- 项目根：`/Users/fengsuper/Desktop/凉山-四川精英`
- 登录实现：`sczjpx_api/login.py`
- 账号配置：`data/account.json`（`credential_input_mode: combined`）

## 站点决策

- 验证码族：**C 类**（4 位数字图形 OCR）
- 登录：`POST /home/Login/login.html`，字段 `mobile/password/code`
- Cookie：`PHPSESSID` + `user_id`
- 业务目标（用户原话）：**免费课程直接购买后学习**
- `<pkg>` / `<svc>`：`sczjpx_api` / `sczjpx_svc`

## 已验证命令

```bash
cd "/Users/fengsuper/Desktop/凉山-四川精英"
python -m sczjpx_api.cli_login
python -m sczjpx_api.cli_login --check
```

## 验收摘要

- 报告：`docs/verification/PHASE1_REPORT.md`（全部 pass）
- 缺口：`docs/gaps/PHASE1_gaps.md`（浏览器 MCP 未启用，已 HTTP 替代）

## 未完成 / 下步第一件事

Phase 2：确认站点画像（A/B/B′），浏览器或 HTTP 走「选课 → 购买（免费）→ 学习」业务流，产出 `docs/API_REQUIREMENTS.md` 与各 `*Service`。

## 新对话启动语（复制给 Agent）

请继续 learning-site-automation skill，从 **Phase 2** 开始。先 Read：

- `docs/handoffs/PHASE1_login-recon-done.md`
- `phase2-api-tools.md`
- `site-profiles.md`

项目根：`/Users/fengsuper/Desktop/凉山-四川精英`  
业务目标：免费课程直接购买后学习。凭证模式：`combined`。
