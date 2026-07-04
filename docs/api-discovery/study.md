# Study / Progress — sczjpx.com

## 播放页上下文

从 `GET /home/User/coursePreview/course_id/{course_id}.html` HTML 提取：

| 字段 | 说明 |
|------|------|
| `course_id` | 课程 ID |
| `user_id` | 用户 ID |
| `list_id` | 学习记录 ID（进度关联） |
| `study_code` | 防刷校验码 |
| `course_status` | `0` 学习中 / 非 0 已完成等 |

## 进度上报

| Method | Path | Content-Type |
|--------|------|--------------|
| POST | `/home/User/reckon_by_time.html` | `application/x-www-form-urlencoded` |

**Body：**

| 字段 | 说明 |
|------|------|
| `course_id` | 课程 ID |
| `user_id` | 用户 ID |
| `currentTime` | 当前播放秒数（int） |
| `duration` | 视频总时长 |
| `type` | `1` 定时上报 / `2` 播完结束 / `3` 暂停并标记课节完成 |
| `study_code` | 播放页 token |
| `list_id` | 学习记录 ID |

**响应：**

```json
{"code": 200}
{"code": -1, "msg": "..."}
{"code": 200, "question_id": "..."}  // 学完可考试
```

前端每 15 秒上报一次（`type=1`），`duration` 取视频 `v.duration`（须从播放页 MP4 解析，约 45–50 分钟/节，非固定 7200）。播完后 `type=2` + `type=3` 标记本章学完；全部课节完成后响应带 `question_id` 可考试。
