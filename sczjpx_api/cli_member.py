from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import get_session_manager
from .config import DEFAULT_COOKIES_FILE


def main() -> None:
    p = argparse.ArgumentParser(description="SCZJPX member CLI")
    p.add_argument("--user-id", default="default")
    p.add_argument("--cookies", default=str(DEFAULT_COOKIES_FILE))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("profile")
    orders = sub.add_parser("orders")
    orders.add_argument("--page", type=int, default=1)
    orders.add_argument("--status", default="")
    args = p.parse_args()

    mgr = get_session_manager()
    mgr.load_user_cookies_file(args.user_id, args.cookies)
    svc = mgr.get_member_service(args.user_id)

    if args.cmd == "profile":
        print(json.dumps(svc.get_profile(), ensure_ascii=False, indent=2))
    elif args.cmd == "orders":
        resp = svc.list_orders(page=args.page, status=args.status)
        print(json.dumps({"ok": resp.ok, "message": resp.message, "data": resp.data}, ensure_ascii=False, indent=2))
        sys.exit(0 if resp.ok else 1)


if __name__ == "__main__":
    main()
