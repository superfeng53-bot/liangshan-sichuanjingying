# Course — sczjpx.com

## 年度课表（公需培训计划）

| Method | Path | 说明 |
|--------|------|------|
| GET | `/home/User/courseList/cat_id/{year}.html` | 已选年度课包（第 1 页） |
| GET | `/home/User/courseList/cat_id/{year}.html?page={n}` | 年度课包翻页（每页约 8 条） |
| GET | `/home/User/courseList/cat_id/{year}/type/1.html` | 全部课程 |
| GET | `/home/User/courseList/cat_id/{year}/type/1.html?page={n}` | 全部课程翻页 |

页面内课程卡片含：`coursePreview/course_id/{id}`、进度条、`study(course_id)` 购买/学习按钮。

## 选课商城

| Method | Path | 说明 |
|--------|------|------|
| GET | `/home/User/choose_curse/parent_id/1.html` | 公需选课入口 |
| GET | `/home/User/choose_curse/parent_id/1/.../year/{year}.html` | 按年筛选 |
| GET | `/home/User/choose_curse/parent_id/10.html` | 专业课列表（第 1 页） |
| GET | `/home/User/choose_curse/parent_id/10.html?page={n}` | 专业课翻页 |

## 购买 / 开通

### 年度课包内单课（公需）

| Method | Path | Body | 成功响应 |
|--------|------|------|----------|
| POST | `/home/User/selection.html` | `course_id` | `{code:1, msg, order_id?, url}` |

- 已拥有：`order_id` 为 null，`url` 指向 `coursePreview`
- 需下单：`order_id` > 0，`url` 指向支付或学习页

### 购物车（专业课等）

| Method | Path | Body | 响应 |
|--------|------|------|------|
| POST | `/home/User/course_cart_add.html` | `course_id` 或数组 | `{code:1, url, cart_count}` |
| GET | `/home/User/course_cart.html` | — | 购物车页 |
| POST | `/home/User/course_cart_remove.html` | `id`（行 id） | `{code:1}` |
| POST | `/home/User/course_cart_checkout.html` | `{}` | `{code:1, order_id, url}` → `course_pay/order_id/{id}` |

## 支付

| Method | Path | Body | 说明 |
|--------|------|------|------|
| GET | `/home/User/course_pay/order_id/{order_id}.html` | — | 收银台 |
| POST | `/home/User/balancepay.html` | `order_id` | 余额/0 元支付 |

第三方支付：`GET /home/Payment/getCode/order_id/{id}/pay_code/{type}`

## 课程详情

| Method | Path | 说明 |
|--------|------|------|
| GET | `/home/User/coursePreview/course_id/{id}.html` | 播放页；未购显示「请先购买后再学习」 |
