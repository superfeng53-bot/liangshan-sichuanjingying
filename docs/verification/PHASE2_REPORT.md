# Phase 2 Verification Report — 四川精英人才教育培训中心

| DoD 项 | 状态 | 证据 |
|--------|------|------|
| 每域 `*Service` + `cli_*.py` | pass | `member/course/study/exam` + 4 CLI |
| `API_REFERENCE.md` | pass | `sczjpx_api/API_REFERENCE.md` |
| `docs/API_REQUIREMENTS.md` | pass | `site_profile: B` |
| 共享 `HttpClient` | pass | 各 Service 注入 client |
| `ApiResponse` 失败路径 | pass | `responses.parse_code_response` |
| member 域可运行 | pass | `cli_member profile/orders` |
| course 域可运行 | pass | `cli_course year-courses/buy` |
| study 域可运行 | pass | `cli_study context/progress` |
| exam 域侦察+CLI | pass | `cli_exam pager-id`（交卷 Phase 4） |

## 站点画像

**B — 公需年度型**（`courseList/cat_id/{year}` + `selection.html` 购课/进学习）

## 侦察方式

HTTP 对照（`cursor-ide-browser` 仍不可用）；与 Phase 1 相同变通。

## 关键 endpoint（已验证）

- `POST /home/User/selection.html` — 已购跳转播放
- `POST /home/User/course_cart_checkout.html` — 创建订单
- `POST /home/User/reckon_by_time.html` — 进度上报 `code:1`
