# Phase 4 Verification Report — SCZJPX (B 型)

## Site profile

**B — 公需年度型**（见 `docs/API_REQUIREMENTS.md`）

## Definition of Done（B 型）

| Item | Status | Evidence |
|------|--------|----------|
| `year_task.run_year_task(...)` | pass | `sczjpx_api/year_task.py` |
| `run_year.py` CLI `--cookies` + `--years` | pass | `run_year.py`；`python3 run_year.py --account data/account.json --years 2026 --probe-progress` exit 0 |
| 年内：待学课表 → 串行 `study_course` → `pass_exam` | pass | `year_task.py` 主循环 + `exam.py:pass_exam` |
| `on_hour_start` / `on_progress_tick` / `on_hour_complete` 回调 | pass | `study.py:study_course` / `watch_hour` |
| `run_year_task` 透传回调 | pass | `year_task.py` → `study_course(...)` |
| `_resolve_year_completion`（证书 + 课程完成，非仅 publicNum） | pass | `year_task.py` + `certificate.py` |
| 年度进度门禁 `probe_year_progress` | pass | delta=60s，`course_id=23129`，`play_time 120→180` |
| 未生成 `course_planner` / 学科映射 | pass | 无相关文件 |

## A 型 CourseRunner（本站点不适用）

| Item | Status | Evidence |
|------|--------|----------|
| `course_runner.py` / `CourseRunner.run` | skipped | B 型走 `year_task` + `run_year.py` |
| `run_course.py --project-id` 全课跑通 | skipped | 单课入口改为 B 型课节级；见下 |

## 单课 CLI（B 型补充）

| Item | Status | Evidence |
|------|--------|----------|
| `run_course.py --probe-progress` | pass | `delta=60`，`hour_id=4345`，exit 0 |
| `run_course.py --dry-run` | pass | 列出 4 个课节及状态 |
| 续跑（服务端 `savedTime`） | pass | 探针后 180s 起报，45s 增量子跑 `final_time=225` |
| `--max-study-seconds` 冒烟 | pass | 不跑完整节长视频即可验证链路 |
| Phase 3 会话复用 / 重登 | pass | 删除 `cookies.json` 后 `--account` 自动登录 + 探针 exit 0 |

## Smoke Checklist（phase4-end-to-end.md）

| Step | Status | Evidence |
|------|--------|----------|
| 0 进度增量探针 | pass | 见上；`reckon_by_time` step=15s / fast=5s |
| 1 整课端到端 | skipped | 站点单课节视频约 45–60 分钟，且页面提示「2026 公需须 >5 天学完」；用 `--max-study-seconds` 代替 |
| 2 二次运行 no-op | partial | 未完成课节可续跑；已完成课节 `course_status!=0` 跳过 |
| 3 删 cookies 重登 | pass | `--account` 自动登录写回 `data/cookies.json` |
| 4 半进度续跑 | pass | 探针/短跑后 `savedTime` 递增 |
| 5 申请学分 | skipped | B 型 Explicit Skip，无 `CreditService` |

## 关键命令

```bash
# 年度进度门禁（先跑）
python3 run_year.py --account data/account.json --years 2026 --probe-progress

# 单课探针
python3 run_course.py --account data/account.json --course-id 23129 --probe-progress

# 冒烟：单课节增量学习（不跑完长视频）
python3 run_course.py --account data/account.json --course-id 23129 --max-hours 1 --max-study-seconds 60 --report-mode fast

# 完整年度（生产，耗时长）
python3 run_year.py --account data/account.json --years 2026 --report-mode normal
```

## 校准参数

| 参数 | 值 |
|------|-----|
| 上报 step（normal） | 15s |
| 墙钟 interval（normal） | 16s |
| 上报 step（fast） | 5s |
| 墙钟 interval（fast） | 6s |
| 进度字段 | HTML `savedTime` / POST `currentTime` |
| 课节完成 | `course_status != 0` 或响应 `question_id` |
