from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import get_session_manager
from .config import DEFAULT_COOKIES_FILE


def main() -> None:
    p = argparse.ArgumentParser(description="SCZJPX study CLI")
    p.add_argument("--user-id", default="default")
    p.add_argument("--cookies", default=str(DEFAULT_COOKIES_FILE))
    sub = p.add_subparsers(dest="cmd", required=True)

    ctx_cmd = sub.add_parser("context")
    ctx_cmd.add_argument("--course-id", required=True)

    prog = sub.add_parser("progress")
    prog.add_argument("--course-id", required=True)
    prog.add_argument("--seconds", type=int, default=15)
    prog.add_argument("--type", type=int, default=1)

    args = p.parse_args()
    mgr = get_session_manager()
    mgr.load_user_cookies_file(args.user_id, args.cookies)
    study = mgr.get_study_service(args.user_id)

    if args.cmd == "context":
        ctx = study.get_play_context(args.course_id)
        print(json.dumps(asdict(ctx), ensure_ascii=False, indent=2))
    elif args.cmd == "progress":
        ctx = study.get_play_context(args.course_id)
        resp = study.report_progress(ctx, current_time=args.seconds, report_type=args.type)
        print(json.dumps({"ok": resp.ok, "message": resp.message, "code": resp.code, "data": resp.data}, ensure_ascii=False, indent=2))
        sys.exit(0 if resp.ok else 1)


if __name__ == "__main__":
    main()
