"""Login CLI. After phase 1, this should work end-to-end against the test account."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import get_session_manager
from .config import DEFAULT_ACCOUNT_FILE, DEFAULT_COOKIES_FILE


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--user-id", default="default")
    p.add_argument("-u", "--username")
    p.add_argument("-p", "--password")
    p.add_argument("--account", default=str(DEFAULT_ACCOUNT_FILE))
    p.add_argument("-o", "--output", default=str(DEFAULT_COOKIES_FILE))
    p.add_argument("--check", action="store_true", help="check existing cookies only")
    p.add_argument("--ensure", action="store_true", help="ensure session with token reuse probe")
    p.add_argument("--cookies", default=str(DEFAULT_COOKIES_FILE))
    args = p.parse_args()

    mgr = get_session_manager()

    if args.check:
        cookies = json.loads(Path(args.cookies).read_text(encoding="utf-8"))
        mgr.get_client(args.user_id).load_cookies(cookies)
        ok = mgr.get_client(args.user_id).is_logged_in()
        print("session_ok" if ok else "session_expired")
        sys.exit(0 if ok else 2)

    cfg = json.loads(Path(args.account).read_text(encoding="utf-8"))
    username = args.username or cfg["username"]
    password = args.password or cfg["password"]

    if args.ensure:
        cookies = {}
        if Path(args.cookies).is_file():
            cookies = json.loads(Path(args.cookies).read_text(encoding="utf-8"))
        reused, out_cookies, user_info, err = mgr.ensure_session_with_profile_probe(
            args.user_id, username, password, cookies or None,
        )
        if err:
            print(f"ensure failed: {err}", file=sys.stderr)
            sys.exit(1)
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(
            json.dumps(out_cookies, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"ensure ok reused={reused} cookies={args.output}")
        sys.exit(0)

    if args.username and args.password:
        username, password = args.username, args.password
    else:
        username, password = cfg["username"], cfg["password"]

    result = mgr.login_user(args.user_id, username, password)
    if not result.success:
        print(f"login failed: {result.message} ({result.hint})", file=sys.stderr)
        sys.exit(1)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(
        json.dumps(result.cookies, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"login ok, cookies written to {args.output}")


if __name__ == "__main__":
    main()
