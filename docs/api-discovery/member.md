# Member / Profile — sczjpx.com

## 用户资料（登录响应）

- 来源：`POST /home/Login/login.html` 成功时 `result` 对象
- 字段：`user_id`, `username`, `mobile`, `idcard`, `user_money`, `company_name`, ...

## 资料页

- `GET /home/User/info.html` — 个人信息表单（多为展示/编辑，无独立 JSON 列表接口）
- `POST /home/User/info.html` — 保存资料（`act` 等字段）
- `POST /home/User/get_region.html` — 地区联动

## 订单列表

| Method | Path | Body | Response |
|--------|------|------|----------|
| POST | `/home/User/order_list_ajax.html` | `page`, 可选 `status` | `{code:1, data:[], page}` |

`data[]` 字段：`order_id`, `order_sn`, `cat_name`, `order_amount`, `pay_status`（0 未支付/1 已支付/2 已取消）, `add_time`

需 Header：`Referer: .../order_list.html`，建议 `X-Requested-With: XMLHttpRequest`

## 订单详情 / 取消

| Method | Path | Body |
|--------|------|------|
| POST | `/home/User/get_order.html` | `order_id` |
| POST | `/home/User/cancel_order.html` | `order_id` |

## 会话

- Cookie：`PHPSESSID`, `user_id`
- 探测：`GET /home/User/index.html`（未登录为「跳转提示」短页）
