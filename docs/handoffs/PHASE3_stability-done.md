# Phase 3 Handoff — Stability / Session Reuse

## 站点

- **平台**：四川精英人才教育培训中心（sczjpx.com）
- **画像**：B 公需年度型
- **包**：`sczjpx_api` · **服务**：`sczjpx_svc`（Phase 5）
- **凭证模式**：`combined`（`data/account.json`）

## 本阶段交付

| 模块 | 路径 | 要点 |
|------|------|------|
| 验证码限频 | `sczjpx_api/captcha_limiter.py` | 持久化 `data/captcha-state.json`；MIN_INTERVAL 1.2s；3 次识别失败 → 90s 冷却 |
| 会话管理 | `sczjpx_api/session_manager.py` | `ensure_session` / `ensure_session_with_profile_probe` / `relogin_user`；per-username 锁 |
| 业务重试 | `sczjpx_api/session_retry.py` | `call_with_session_retry`：失效 → relogin 一次 → 重试一次 |
| 响应判断 | `sczjpx_api/responses.py` | `is_session_expired`（含「跳转提示」「未登录」） |
| HTTP 安全重试 | `sczjpx_api/client.py` | `form_post_safe` / `json_post_safe` / `form_get_html`；4xx 不重试 |
| 登录接入 | `login.py` + `captcha.py` | 拉码前 `wait_before_captcha`；成功/失败上报 limiter |

## 探测与工厂

- **廉价 probe**：`MemberService.get_profile()`（`ensure_session_with_profile_probe`）
- **服务工厂**：`member` / `course` / `study` / `exam`（无 credit / recharge）

## 验收数据

- Token 复用：**5/5** `reused=True`（有效 cookies + profile probe）
- 验证码间隔：连续 5 次拉码模拟，后 4 次间隔 ≥ 1.2s
- `--check` → `session_ok`；`cli_course year-courses --year 2026` 正常

## Phase 4 入口

1. 复制 `templates/code/runner/course_runner.py` → 适配 B 型 `YearTaskRunner`
2. 复制 `templates/code/pkg/year_task_template.py` → `sczjpx_api/year_task.py`
3. 复制 `templates/code/pkg/progress_snapshot_template.py` → `sczjpx_api/progress_snapshot.py`
4. 实现 `run_course.py` 单账号端到端（按年公需课：选课 → 学习 → 考试）
5. B 型 `_resolve_year_completion`：证书 `auditStatus` + `publicNum` 滞后处理

## 验证命令

```bash
cd "/Users/fengsuper/Desktop/凉山-四川精英"
python3 -m sczjpx_api.cli_login --check
python3 -m sczjpx_api.cli_login --ensure
python3 -m sczjpx_api.cli_course year-courses --year 2026
```

## 未做（留给 Phase 4/5）

- `course_runner` / `year_task` 端到端
- Service 层全面包裹 `call_with_session_retry`（Phase 4 runner 内按需接入）
- Web UI 展示 captcha cooldown（Phase 5 `state_snapshot()`）
