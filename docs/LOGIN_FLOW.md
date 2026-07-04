# 登录流程 — 四川精英人才教育培训中心 (sczjpx.com)

> 侦察方式：登录页 HTML + HTTP 对照（内置浏览器 MCP 未启用）。  
> 站点：`https://www.sczjpx.com`  
> 登录页：`/home/Login/pcLogin.html`

## 1. 前端流程

1. 打开 `GET /home/Login/pcLogin.html`
2. 页面内联 JS 调用 `verify()` 加载图形验证码
3. 用户填写 `mobile`（手机号）、`password`、`code`（验证码）
4. jQuery Validate 通过后调用 `login()`
5. `POST /home/Login/login.html`（`application/x-www-form-urlencoded`）
6. 成功：`res.code == 1` → 跳转 `/home/User/index.html`

## 2. 登录请求

| 项 | 值 |
|----|-----|
| Method | `POST` |
| URL | `https://www.sczjpx.com/home/Login/login.html` |
| Content-Type | `application/x-www-form-urlencoded` |
| Referer | `https://www.sczjpx.com/home/Login/pcLogin.html` |

**表单字段：**

| 字段 | 说明 |
|------|------|
| `mobile` | 手机号（也支持身份证号，11–18 位） |
| `password` | 明文密码 |
| `code` | 图形验证码（约 4 位数字） |
| `remember` | 可选，记住密码（可空字符串） |

## 3. 成功响应

```json
{
  "code": 1,
  "msg": "登陆成功",
  "result": {
    "user_id": 55405,
    "username": "18113294122",
    "mobile": "18113294122",
    "idcard": "513433199610303416",
    "user_money": "0.00",
    "company_name": "..."
  }
}
```

## 4. 失败响应

统一 JSON：`code != 1`，`msg` 为中文错误说明。

| 场景 | 典型 `msg` |
|------|------------|
| 密码错误 | `密码错误` |
| 验证码错误 | `验证码错误` |
| 账号不存在 | `账号不存在`（待更多样本确认） |

> 本站未使用数字错误码（如 `-1`、`-4`），以 `msg` 文本为准。验证码错误时应刷新验证码重试。

## 5. 登录后 Cookie

| Cookie | 说明 |
|--------|------|
| `PHPSESSID` | PHP 会话 ID |
| `user_id` | 登录用户 ID（与 `result.user_id` 一致） |

## 6. 会话检查

无独立 JSON「是否登录」接口。推荐：

- `GET /home/User/index.html`
- 未登录：返回短页「跳转提示」，引导回登录
- 已登录：返回完整用户中心 HTML（>4KB，含导航「公需课」等）

实现见 `sczjpx_api/client.py` → `is_logged_in()`。

## 7. 验证码流程（C 类：纯图形 OCR）

| 项 | 值 |
|----|-----|
| 类型 | 4 位数字 PNG 图片 |
| 获取 URL | `GET /index.php?m=Home&c=Index&a=verify&r=<随机数>` |
| 备用展示 | `<img src="/home/Index/verify.html">`（同会话） |
| 识别 | `ddddocr.classification` |

**流程：**

1. 先 `GET` 登录页建立 `PHPSESSID`
2. `GET` 验证码图片（带随机 `r` 防缓存）
3. OCR 得到 `code`
4. 与账号密码一并 `POST` 登录

验证码错误时前端会调用 `verify()` 刷新图片；自动化侧应重新拉取图片再 OCR。

## 8. 实现入口

```bash
python -m sczjpx_api.cli_login
python -m sczjpx_api.cli_login --check
```

包：`sczjpx_api` · 服务：`sczjpx_svc` · 凭证模式：`combined`
