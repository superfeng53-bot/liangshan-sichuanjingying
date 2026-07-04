from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import get_session_manager
from .config import DEFAULT_COOKIES_FILE


def main() -> None:
    p = argparse.ArgumentParser(description="SCZJPX course CLI")
    p.add_argument("--user-id", default="default")
    p.add_argument("--cookies", default=str(DEFAULT_COOKIES_FILE))
    sub = p.add_subparsers(dest="cmd", required=True)

    year_list = sub.add_parser("year-courses")
    year_list.add_argument("--year", required=True)
    year_list.add_argument("--type", default="")

    choose = sub.add_parser("choose")
    choose.add_argument("--parent-id", default="1")
    choose.add_argument("--year", default="")

    buy = sub.add_parser("buy")
    buy.add_argument("--course-id", required=True)
    buy.add_argument("--free-auto-pay", action="store_true")

    cart = sub.add_parser("cart-add")
    cart.add_argument("--course-id", required=True)

    sub.add_parser("checkout")

    preview = sub.add_parser("preview-status")
    preview.add_argument("--course-id", required=True)

    args = p.parse_args()
    mgr = get_session_manager()
    mgr.load_user_cookies_file(args.user_id, args.cookies)
    svc = mgr.get_course_service(args.user_id)

    if args.cmd == "year-courses":
        cards = svc.list_year_courses(args.year, list_type=args.type)
        print(json.dumps([asdict(c) for c in cards], ensure_ascii=False, indent=2))
    elif args.cmd == "choose":
        year = int(args.year) if args.year else None
        print(json.dumps(svc.list_choose_courses(args.parent_id, year=year), ensure_ascii=False, indent=2))
    elif args.cmd == "buy":
        resp = svc.purchase_free_or_enter(args.course_id) if args.free_auto_pay else svc.purchase_or_enter(args.course_id)
        print(json.dumps({"ok": resp.ok, "message": resp.message, "data": resp.data, "raw": resp.raw}, ensure_ascii=False, indent=2))
        sys.exit(0 if resp.ok else 1)
    elif args.cmd == "cart-add":
        resp = svc.add_to_cart(args.course_id)
        print(json.dumps({"ok": resp.ok, "message": resp.message, "data": resp.data}, ensure_ascii=False, indent=2))
        sys.exit(0 if resp.ok else 1)
    elif args.cmd == "checkout":
        resp = svc.cart_checkout()
        print(json.dumps({"ok": resp.ok, "message": resp.message, "data": resp.data}, ensure_ascii=False, indent=2))
        sys.exit(0 if resp.ok else 1)
    elif args.cmd == "preview-status":
        print(json.dumps({"course_id": args.course_id, "purchased": svc.is_purchased(args.course_id)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
