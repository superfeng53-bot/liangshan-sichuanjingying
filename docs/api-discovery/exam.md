# Exam — sczjpx.com

## 考试页

| Method | Path | 说明 |
|--------|------|------|
| GET | `/home/User/exam/id/{exam_id}.html` | 试卷页（`exam_id` 常来自进度接口 `question_id` 或课表关联） |

## 交卷

| Method | Path | Body |
|--------|------|------|
| POST | `/home/User/submit_exam_answer.html` | 表单字段含 `pager_id` 及各题答案 |

- 隐藏字段：`pager_id`（试卷实例 ID）
- 前端 `formSubmitAll` 整表 submit
- 题型 DIV：`divSingle` / `divMulti` / `divJudge` 等

自动化侧需解析试卷 HTML 提取题目与选项，或对接后续题库策略（Phase 4）。
