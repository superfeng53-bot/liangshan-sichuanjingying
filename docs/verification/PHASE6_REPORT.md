# Phase 6 Verification Report — SCZJPX

| DoD 项 | 结果 | 证据 |
|--------|------|------|
| `start.sh` / `start.bat` 一键启动（venv + pip + run_service） | pass | `start.sh`、`start.bat` 已创建；含 `.venv` 自动创建与 `requirements.txt` 安装 |
| `run_service.py` 单实例 + 二次启动 + frozen 顶层 except | pass | 二次启动 `exit 0`；`run_service.py` L113–121 frozen `input()` |
| `build.sh` / `build.bat` → 单文件 `dist/凉山-四川精英_07_04.exe` | pass | `build.bat` + `scripts/build.py`；产物 `dist/凉山-四川精英_07_04.exe` |
| PyInstaller onefile + ddddocr + templates + uvicorn hiddenimports | pass | `scripts/sczjpx.spec.template`；`collect_data_files('ddddocr')` |
| `console=True` 保留终端 | pass | spec 中 `console=True` |
| `scripts/smoke_frozen.py` + build 后自动调用 | pass | `scripts/build.py` L41–44 `check_call` |
| **`smoke_frozen.py` exit 0** | pass | `[smoke] PASS — 打包产物在隔离目录运行正常` |
| 隔离目录：health/config/根路径 + `.run/` + `data/` | pass | smoke 输出 GET /api/health、/api/config、/ 均 OK；存在 service.lock、data |
| 二次启动只开 WebUI | pass | 服务运行中再执行 `run_service.py --no-browser` → exit 0 |
| `.github/workflows/ci.yml` lint + import | pass | `.github/workflows/ci.yml`；本地 `ruff check .` All passed |
| `README.md` 安装/运行/打包/目录 | pass | `README.md` 已更新 |
| `pyproject.toml` | pass | 根目录 `pyproject.toml` |

## 打包 smoke 输出（权威）

```
[smoke] 复制到隔离目录: C:\Users\15712\AppData\Local\Temp\frozen-smoke-eukbdwz_
[smoke] 服务已监听: http://127.0.0.1:55603
[smoke] GET /api/health → OK
[smoke] GET /api/config → OK
[smoke] GET / → OK
[smoke] 存在: .run/service/service.lock
[smoke] 存在: data
[smoke] PASS — 打包产物在隔离目录运行正常
```

## 开发态补充验证

- `GET http://127.0.0.1:57777/` → 200（修复 Starlette 1.x `TemplateResponse` 签名后）
- `ruff check .` → All checks passed
- `python -c "import sczjpx_api; import sczjpx_svc; import sczjpx_svc.web.app"` → OK

## 修复项（本阶段）

1. **Starlette 1.3** `TemplateResponse` 首参须为 `request`（`app.py` index 路由），否则 `/` 500
2. **ruff** 自动修复 8 处 unused import（CI 门禁）

## 未在本机执行

| 项 | 状态 | 说明 |
|----|------|------|
| CI GitHub Actions 远端绿 | skipped | 需 push 后观察；本地 lint/import 已通过 |
| 跨机器抽测 exe | skipped | smoke 已覆盖「复制到另一目录」；跨机建议 operator 抽测 |
| macOS Gatekeeper / `./start.sh` | skipped | 当前环境 Windows 11 |

## 交付物

- 单文件：`dist/凉山-四川精英_07_04.exe`（约 75MB，console 模式）
- 双击 `start.bat` 开发态启动；双击 exe 生产态启动
