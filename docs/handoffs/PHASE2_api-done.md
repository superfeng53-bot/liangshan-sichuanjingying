# Phase 2 Handoff — 四川精英人才教育培训中心

## 已完成

- `docs/API_REQUIREMENTS.md`（B 型）
- `docs/api-discovery/{member,course,study,exam}.md`
- `sczjpx_api/{member,course,study,exam}.py` + CLI
- `sczjpx_api/API_REFERENCE.md`
- `docs/通用需求说明.md`（B 型模板）

## 站点决策

- **site_profile: B**（公需年度 + 购物车购专业课）
- 公需 `parent_id=1`，专业课 `parent_id=10`
- 购课：`selection.html`（课包内）/ `course_cart_*`（单科）
- 学习：`reckon_by_time.html`，每 15s `type=1`

## 已验证命令

```bash
cd "/Users/fengsuper/Desktop/凉山-四川精英"
python -m sczjpx_api.cli_course year-courses --year 2026
python -m sczjpx_api.cli_course buy --course-id 23129
python -m sczjpx_api.cli_study progress --course-id 23129 --seconds 15
```

## 下步（Phase 3）

`session_retry.py`、`captcha_limiter`、错误分类与重登重试。

## 新对话启动语

请继续 learning-site-automation **Phase 3**。先 Read `docs/handoffs/PHASE2_api-done.md`、`phase3-stability.md`。项目根：`/Users/fengsuper/Desktop/凉山-四川精英`。
