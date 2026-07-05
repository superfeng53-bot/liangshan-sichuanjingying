# 凉山-四川精英

四川精英（SCZJPX，https://www.sczjpx.com）公需课自动化：登录、视频学习、考试、Web 控制台多账号调度。

## 一键启动

- **Windows**：双击 `start.bat`（自动创建 `.venv` 并安装依赖）
- **macOS / Linux**：`chmod +x start.sh && ./start.sh`

首次启动会自动打开浏览器访问 Web 控制台。若服务已在运行，再次双击只会重新打开控制台页面，不会启动第二个进程。

## 命令行

```bash
pip install -r requirements.txt
python run_service.py              # 默认打开浏览器
python run_service.py --no-browser # 仅启动服务
```

### 单账号 CLI

```bash
python -m sczjpx_api.cli_login
python -m sczjpx_api.cli_course
python -m sczjpx_api.cli_study
python -m sczjpx_api.cli_exam
python run_year.py                 # B 型年度公需任务
```

## 打包

```bash
./build.sh      # macOS / Linux；成功后自动跑 smoke_frozen
build.bat       # Windows
```

产物位于 `dist/凉山-四川精英_MM_DD.exe`（月、日为构建日当天两位数字）。

### 打包验收

```bash
python scripts/smoke_frozen.py   # 单独重跑；须 exit 0
```

开发态 `./start.sh` 或 `python run_service.py` 通过**不能**代替上述命令。打包 exe 保留控制台窗口，便于查看 uvicorn 日志与复制报错。

## 目录结构

```
├── sczjpx_api/          # HTTP 工具包（登录、验证码、课程/学习/考试 API）
├── sczjpx_svc/          # 常驻服务（SQLite 调度、Worker、FastAPI Web）
│   └── web/templates/   # Web 控制台 HTML
├── docs/                # 登录流程、API 需求、验收报告
├── data/                # 账号、SQLite（gitignore，运行时创建）
├── .run/                # 单实例锁、endpoint.json（gitignore）
├── run_service.py       # 服务入口
├── run_year.py          # 单账号年度任务
├── start.bat / start.sh # 一键启动
└── build.bat / build.sh # 单文件打包
```

## 配置

- 账号凭证：Web UI 添加，或 `data/account.json` 设置 `credential_input_mode`（`split` / `combined`）
- 默认端口：`17865`（占用时自动递增）
- 站点画像：B 型公需年度（无学科规划、无申请学分队列）

## 免责声明

仅供学习与研究。使用自动化访问第三方平台时请遵守平台条款与法律法规。
