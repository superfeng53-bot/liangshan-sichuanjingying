# Phase 4 Handoff — 四川精英人才教育培训中心

## 已完成

- **B 型年度流水线**：`sczjpx_api/year_task.py`（`run_year_task`、`_resolve_year_completion`、`probe_year_progress`）
- **运行器封装**：`sczjpx_api/year_runner.py`（`YearTaskRunner.run_year` / `probe_year`）
- **学习层**：`sczjpx_api/study.py` 扩展 — `probe_progress`、`watch_hour`、`study_course` + 三回调
- **证书**：`sczjpx_api/certificate.py`（解析 `/home/User/certificate.html`）
- **考试**：`sczjpx_api/exam.py` — `parse_exam_form` / `pass_exam`
- **课表**：`sczjpx_api/course.py` — `list_year_enrolled`、`list_course_hours`、`course_is_finished`
- **CLI**：`run_year.py`（主入口）、`run_course.py`（单课/探针/续跑）
- **SessionManager**：`get_year_runner`、`get_certificate_service`

## 站点要点

- 课节 URL：`/home/User/study/course_id/{cid}/id/{hour_id}.html`
- 进度：`POST reckon_by_time.html`，前端每 15s；`savedTime` 续播
- 2026 公需考核 **31 学时**；页面提示学习须 **>5 天**（勿快速刷完）
- 无申请学分队列；完成看证书页 `earned_hours`

## 已验证

```bash
python3 run_year.py --account data/account.json --years 2026 --probe-progress   # exit 0
python3 run_course.py --account data/account.json --course-id 23129 --probe-progress  # exit 0
python3 run_course.py --account data/account.json --course-id 23129 --max-hours 1 --max-study-seconds 45 --report-mode fast
```

## 未做 / 留 Phase 5

- `progress_snapshot.py`（Web 抽屉课节树）
- B 型 Worker `worker.py` 写 `extra_json` / `year_status`
- 完整年度无人值守跑完（视频过长，需 Phase 5 调度 + 日配额/错峰）
- 考试自动答题策略（当前 `pass_exam` 为首选项占位，待有 `question_id` 样本后调优）

## 新对话启动语

请继续 learning-site-automation **Phase 5**。先 Read `docs/handoffs/PHASE4_runner-done.md`、`phase5-service.md`、`web-ui-spec.md` §14（B 型）。项目根：`/Users/fengsuper/Desktop/凉山-四川精英`。
