# SCZJPX API Reference

站点：`https://www.sczjpx.com` · 包：`sczjpx_api` · 画像：**B 公需年度型**

## Login（Phase 1）

| Method | Path | 说明 |
|--------|------|------|
| POST | `/home/Login/login.html` | `mobile`, `password`, `code` |
| GET | `/index.php?m=Home&c=Index&a=verify` | 图形验证码 |

## Member

| Method | Path | CLI |
|--------|------|-----|
| — | 登录 `result` | `python -m sczjpx_api.cli_member profile` |
| POST | `/home/User/order_list_ajax.html` | `python -m sczjpx_api.cli_member orders` |
| POST | `/home/User/cancel_order.html` | — |
| POST | `/home/User/get_order.html` | — |

## Course

| Method | Path | CLI |
|--------|------|-----|
| GET | `/home/User/courseList/cat_id/{year}.html` | `cli_course year-courses --year 2026` |
| GET | `/home/User/choose_curse/parent_id/{id}.html` | `cli_course choose --parent-id 1 --year 2026` |
| POST | `/home/User/selection.html` | `cli_course buy --course-id ID` |
| POST | `/home/User/course_cart_add.html` | `cli_course cart-add --course-id ID` |
| POST | `/home/User/course_cart_checkout.html` | `cli_course checkout` |
| POST | `/home/User/balancepay.html` | `CourseService.pay_with_balance` |
| GET | `/home/User/coursePreview/course_id/{id}.html` | `cli_course preview-status` |

## Study

| Method | Path | CLI |
|--------|------|-----|
| GET | `/home/User/coursePreview/course_id/{id}.html` | `cli_study context --course-id ID` |
| GET | `/home/User/study/course_id/{cid}/id/{hour_id}.html` | `run_course.py --dry-run` |
| POST | `/home/User/reckon_by_time.html` | `cli_study progress` / `run_course.py --probe-progress` |

## Certificate（B 型）

| Method | Path | 说明 |
|--------|------|------|
| GET | `/home/User/certificate.html` | 年度考核/获得学时；`CertificateService` |

## Phase 4 CLI

```bash
python3 run_year.py --account data/account.json --years 2026 --probe-progress
python3 run_course.py --account data/account.json --course-id 23129 --probe-progress
python3 run_year.py --account data/account.json --years 2026 --report-mode normal
```

## Exam

| Method | Path | CLI |
|--------|------|-----|
| GET | `/home/User/exam/id/{id}.html` | `cli_exam pager-id --exam-id ID` |
| POST | `/home/User/submit_exam_answer.html` | `ExamService.submit_answers` |

## 响应约定

- 多数 JSON 接口：`code == 1` 成功；进度接口 `code == 200` 成功
- 统一封装：`sczjpx_api.responses.ApiResponse`
