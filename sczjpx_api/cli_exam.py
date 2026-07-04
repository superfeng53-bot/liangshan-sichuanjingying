from __future__ import annotations

import argparse
import json
import sys

from . import get_session_manager
from .config import DEFAULT_COOKIES_FILE


def main() -> None:
    p = argparse.ArgumentParser(description="SCZJPX exam CLI")
    p.add_argument("--user-id", default="default")
    p.add_argument("--cookies", default=str(DEFAULT_COOKIES_FILE))
    sub = p.add_subparsers(dest="cmd", required=True)

    pager = sub.add_parser("pager-id")
    pager.add_argument("--exam-id", required=True)

    args = p.parse_args()
    mgr = get_session_manager()
    mgr.load_user_cookies_file(args.user_id, args.cookies)
    svc = mgr.get_exam_service(args.user_id)

    if args.cmd == "pager-id":
        print(json.dumps({"exam_id": args.exam_id, "pager_id": svc.get_pager_id(args.exam_id)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
