# Phase 5 Handoff — 四川精英人才教育培训中心

## 已完成

- **服务层**：`sczjpx_svc/` — store、orchestrator、worker（B 型）、runtime、config、states
- **进度快照**：`sczjpx_api/progress_snapshot.py`（年度/课节树 → Web 抽屉）
- **Web 控制台**：`sczjpx_svc/web/app.py` + `templates/index.html`（B 型 §14）
- **Excel**：`sczjpx_svc/web/excel_io.py`（combined 一栏凭证 + B 型列）
- **启动入口**：`run_service.py`、`start.sh`
- **依赖**：requirements.txt 追加 jinja2、python-multipart

## 站点画像

- **B 型** — 无 scheduling / apply_worker / 学科规划
- `credential_input_mode=combined`（来自 `data/account.json`）
- 平台中文名：**四川精英**

## 已验证

```bash
./start.sh --no-browser   # 或 python3 run_service.py --no-browser
# 二次启动 → exit 0，不新增 uvicorn
# POST /api/accounts combined 凭证 → queued → running，姓名从站点回填
```

## 未做 / 留 Phase 6

- `start.sh` 打包、`build.sh`、`scripts/smoke_frozen.py`、PyInstaller 单文件
- Web UI §12–§13 全项浏览器手测（模板已就位）
- 批量操作 §16、导出 round-trip 手测

## 新对话启动语

请继续 learning-site-automation **Phase 6**。先 Read `docs/handoffs/PHASE5_service-done.md`、`phase6-packaging.md`。项目根：`/Users/fengsuper/Desktop/凉山-四川精英`。
