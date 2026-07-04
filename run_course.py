"""单账号单课程运行（B 型课节级；--course-id / --project-id 均为 course_id）。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sczjpx_api import get_session_manager
from sczjpx_api.config import DEFAULT_COOKIES_FILE


def _ensure_session(mgr, user_id: str, username: str, password: str, cookies: dict | None) -> tuple[bool, str | None]:
    def _probe() -> None:
        profile = mgr.get_member_service(user_id).get_profile()
        if not profile.get("user_id") and not profile.get("mobile"):
            raise RuntimeError("profile probe returned empty")

    _, _, _, err = mgr.ensure_session(
        user_id, username, password, cookies, probe=_probe, require_probe=True,
    )
    if err:
        return False, err
    return True, None


def main() -> int:
    p = argparse.ArgumentParser(description="单账号单课程学习（SCZJPX B 型）")
    p.add_argument("--cookies", help="已登录 cookies JSON 文件")
    p.add_argument("--account", help="账号 JSON（含 username/password）")
    p.add_argument("-u", "--username")
    p.add_argument("-p", "--password")
    p.add_argument("--course-id", dest="course_id", help="课程 ID")
    p.add_argument("--project-id", dest="course_id", help="同 --course-id（兼容 A 型参数名）")
    p.add_argument(
        "--probe-progress", action="store_true",
        help="~60 秒进度增量门禁，不与完整运行同跑",
    )
    p.add_argument("--probe-seconds", type=int, default=60)
    p.add_argument("--report-mode", choices=("normal", "fast"), default="normal")
    p.add_argument("--max-hours", type=int, help="最多学习几个课节（冒烟/续跑）")
    p.add_argument("--max-study-seconds", type=int, help="单课节最多上报秒数（冒烟用，不跑完整节视频）")
    p.add_argument("--dry-run", action="store_true", help="仅列出课节计划")
    p.add_argument("--user-id", default="default")
    p.add_argument("--output-cookies", default=str(DEFAULT_COOKIES_FILE))
    args = p.parse_args()

    if not args.course_id:
        print("需要 --course-id 或 --project-id", file=sys.stderr)
        return 2

    mgr = get_session_manager()
    username = password = ""

    if args.cookies:
        cookies = json.loads(Path(args.cookies).read_text(encoding="utf-8"))
        mgr.get_client(args.user_id).load_cookies(cookies)
    elif args.account:
        cfg = json.loads(Path(args.account).read_text(encoding="utf-8"))
        username, password = cfg["username"], cfg["password"]
    elif args.username and args.password:
        username, password = args.username, args.password
    else:
        print("需要 --cookies / --account / -u+-p 之一", file=sys.stderr)
        return 2

    if username:
        client = mgr.get_client(args.user_id)
        cookies = client.export_cookies() if client.export_cookies() else None
        ok, err = _ensure_session(mgr, args.user_id, username, password, cookies)
        if not ok:
            print(f"登录失败：{err}", file=sys.stderr)
            return 1
        cookies_out = mgr.get_client(args.user_id).export_cookies()
        out = Path(args.output_cookies)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(cookies_out, ensure_ascii=False, indent=2), encoding="utf-8")

    study = mgr.get_study_service(args.user_id)
    course = mgr.get_course_service(args.user_id)

    if args.probe_progress:
        result = study.probe_progress(
            args.course_id,
            probe_seconds=args.probe_seconds,
            report_mode=args.report_mode,
        )
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        return 0 if result.ok else 1

    if args.dry_run:
        hours = course.list_course_hours(args.course_id)
        print(json.dumps({
            "course_id": args.course_id,
            "purchased": course.is_purchased(args.course_id),
            "hours": hours,
        }, ensure_ascii=False, indent=2))
        return 0

    results = study.study_course(
        args.course_id,
        report_mode=args.report_mode,
        max_hours=args.max_hours,
        max_study_seconds=args.max_study_seconds,
    )
    payload = {
        "course_id": args.course_id,
        "ok": all(r.ok for r in results) if results else False,
        "results": [r.__dict__ for r in results],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
