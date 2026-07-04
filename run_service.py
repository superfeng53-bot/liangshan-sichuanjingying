"""启动 SCZJPX 多账号常驻服务。"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import webbrowser

import uvicorn

from sczjpx_api.session_manager import get_session_manager
from sczjpx_svc.config import (
    HAS_CREDIT_APPLY,
    SERVICE_PORT,
    SITE_PROFILE,
)
from sczjpx_svc.orchestrator import Orchestrator
from sczjpx_svc.persistence.store import Store
from sczjpx_svc.runtime import (
    SingleInstanceLock,
    clear_endpoint_meta,
    find_available_port,
    open_existing_ui,
    project_root,
    write_endpoint_meta,
)
from sczjpx_svc.web import excel_io
from sczjpx_svc.web.app import app
from sczjpx_svc.worker import AccountWorker


def _resolve_credential_input_mode(root) -> str:
    account_path = root / "data" / "account.json"
    if account_path.is_file():
        try:
            data = json.loads(account_path.read_text(encoding="utf-8"))
            mode = str(data.get("credential_input_mode", "")).strip().lower()
            if mode in ("split", "combined"):
                return mode
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
    return "combined"


def main() -> int:
    p = argparse.ArgumentParser(description="凉山-四川精英 — 自动化服务")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=SERVICE_PORT)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()

    root = project_root()
    svc_dir = root / ".run" / "service"
    svc_dir.mkdir(parents=True, exist_ok=True)
    lock_path = svc_dir / "service.lock"
    endpoint_path = svc_dir / "endpoint.json"

    lock = SingleInstanceLock(lock_path)
    if not lock.try_acquire():
        open_existing_ui(endpoint_path, no_browser=args.no_browser)
        return 0

    db_path = root / "data" / "service.db"
    store = Store(db_path)
    store.ensure_scheduler_defaults()
    store.startup_recovery()

    session_manager = get_session_manager()

    def worker_factory(account, cancel_event=None):
        return AccountWorker(
            account,
            store=store,
            session_manager=session_manager,
            site_profile=SITE_PROFILE,
            cancel_event=cancel_event,
            has_credit_apply=HAS_CREDIT_APPLY,
        )

    orch = Orchestrator(store, worker_factory=worker_factory, apply_worker=None)
    orch.start()

    app.state.store = store
    app.state.orch = orch
    app.state.excel_io = excel_io
    app.state.site_profile = SITE_PROFILE
    app.state.has_credit_apply = HAS_CREDIT_APPLY
    app.state.has_recharge = False
    app.state.credential_input_mode = _resolve_credential_input_mode(root)
    app.state.recharge_handler = None

    port = find_available_port(args.host, args.port)
    url = f"http://{args.host}:{port}"
    write_endpoint_meta(endpoint_path, args.host, port)

    try:
        if not args.no_browser:
            def _open():
                time.sleep(1.5)
                webbrowser.open(url)

            threading.Thread(target=_open, daemon=True).start()
        uvicorn.run(app, host=args.host, port=port, log_level="info")
    finally:
        orch.stop()
        clear_endpoint_meta(endpoint_path)
        lock.release()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        import traceback
        traceback.print_exc()
        if getattr(sys, "frozen", False):
            input("启动失败，按 Enter 退出…")
        raise
