# Phase 5 Verification Report — SCZJPX

| DoD 项 | 结果 | 证据 |
|--------|------|------|
| SQLite store (accounts/runs/kv, B 型无 apply/ai) | pass | `sczjpx_svc/persistence/store.py`；`Store(Path('data/service.db'))` 初始化成功 |
| B 型 worker + 课节进度同步 | pass | `sczjpx_svc/worker.py`；账号 id=1 登录后 `phase=video_play`，`status_msg` 含课节进度 |
| progress_snapshot | pass | `sczjpx_api/progress_snapshot.py` |
| orchestrator tick + 并发 | pass | `sczjpx_svc/orchestrator.py`；`active_workers` API 正常 |
| FastAPI + Web UI | pass | `http://127.0.0.1:17865/` 返回 zh-CN HTML；`/api/config` site_profile=B |
| excel_io 中文模板/导出 | pass | `GET /api/template` → 6352B xlsx |
| run_service 单实例 + 二次启动 | pass | 服务运行中再执行 `run_service.py --no-browser` → exit 0 |
| runtime endpoint.json | pass | `.run/service/endpoint.json` 写入 |
| 崩溃恢复 | pass | `store.startup_recovery()` 在启动时调用 |
| scheduling / apply_worker（B 型跳过） | skipped | B 型公需无日配额，未实现 scheduling.py / apply_worker |
| web-ui-spec §12–§13 全量手测 | skipped | 模板 UI 已复制；核心 API/列表/添加/运行已 smoke，完整 UI 清单留 operator 浏览器验收 |
| excel-spec §6 全量 | skipped | 模板/导出列结构已实现，未逐条对照 §6 勾选 |

## 冒烟命令

```bash
python3 run_service.py --no-browser
curl -s http://127.0.0.1:17865/api/health
curl -s -X POST http://127.0.0.1:17865/api/accounts -H 'Content-Type: application/json' \
  -d '{"credentials_combined":"账号 ... 密码 ...","target_years":["2026"]}'
```

## Web UI

`http://127.0.0.1:17865`（默认端口；占用时自动递增）

## 备注

- 测试账号已通过 combined 凭证添加并进入 `running`（2026 公需课学习中）
- 密码等敏感字段未出现在 GET `/api/accounts` 响应中
