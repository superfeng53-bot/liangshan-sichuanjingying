# Phase 6 Handoff — 打包与一键启动

## 已完成

- `start.sh` / `start.bat`：venv + pip + `run_service.py`
- `build.sh` / `build.bat` → `scripts/build.py` → PyInstaller onefile
- `scripts/smoke_frozen.py`：build 后 mandatory gate
- `scripts/sczjpx.spec.template`：ddddocr datas + Web 模板 + uvicorn hiddenimports
- `requirements-build.txt`、`pyproject.toml`、`.github/workflows/ci.yml`
- `README.md` 中文运维说明
- 修复 `sczjpx_svc/web/app.py` Starlette 1.x 模板 API（`/` 500）

## 验收

`docs/verification/PHASE6_REPORT.md` — 全部 DoD pass（CI 远端 push 待观察）

## 打包命令

```bat
build.bat
python scripts\smoke_frozen.py
```

产物：`dist/凉山-四川精英_MM_DD.exe`

## 平台常量

- `<pkg>` = `sczjpx_api`
- `<svc>` = `sczjpx_svc`
- 站点中文名 = `凉山-四川精英`
- `SITE_PROFILE` = B

## 注意事项

- Windows 若 `python` 不在 PATH，用完整路径或 `py -3` 创建 venv
- PyInstaller 构建需 Python 3.9+（本机构建用 3.13）
- 打包 exe 保留控制台；失败时 frozen 模式会 `input()` 防闪退

## 项目状态

**6 阶段全部完成**，可交付 operator 使用。
