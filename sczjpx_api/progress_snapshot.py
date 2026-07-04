"""SCZJPX 课节/年度进度快照 — Worker 与 Web UI 共用。"""
from __future__ import annotations

from typing import Any

TARGET_PUBLIC_HOURS = 31


def fraction_to_display_percent(frac: float) -> float:
    if frac <= 0:
        return 0.0
    if frac >= 1:
        return 100.0
    pct = frac * 100
    if pct < 1:
        return round(pct, 1)
    return float(round(pct))


def resolve_snapshot_progress(snapshot: dict[str, Any]) -> float:
    annual = float(snapshot.get("annual_progress_percent") or 0)
    if annual > 0:
        return annual
    for key in ("progress_percent", "course_learning_percent"):
        val = float(snapshot.get(key) or 0)
        if val > 0:
            return val
    courses = snapshot.get("courses") or []
    best_frac = max((float(c.get("percent") or 0) for c in courses), default=0.0)
    if best_frac > 0:
        return fraction_to_display_percent(best_frac)
    required = float(snapshot.get("required_hours") or 0)
    earned = float(snapshot.get("earned_hours") or 0)
    if required > 0 and earned > 0:
        return fraction_to_display_percent(earned / required)
    return 0.0


def _float_percent(raw: Any) -> float:
    try:
        val = float(raw or 0)
    except (TypeError, ValueError):
        return 0.0
    if val > 1:
        return min(1.0, val / 100.0)
    return val


def percent_label(percent: float, percent_name: str = "") -> str:
    if percent_name and float(percent or 0) <= 0:
        return str(percent_name)
    if percent >= 1:
        return "100%"
    pct = float(percent) * 100
    if pct <= 0:
        return "0%"
    if pct < 1:
        return f"{round(pct, 1)}%"
    return f"{int(round(pct))}%"


def collect_learn_hours(course_svc, course_id: str) -> list[dict[str, Any]]:
    hours: list[dict[str, Any]] = []
    for row in course_svc.list_course_hours(course_id):
        status = str(row.get("status") or "")
        # 预览页只有 completed / learning / uncompleted 三态，learning 不代表 50%
        pct = 1.0 if status == "completed" else 0.0
        title = str(row.get("title") or "")
        hours.append({
            "hour_id": str(row.get("hour_id") or ""),
            "title": title,
            "hour_title": title,
            "chapter_title": "",
            "percent": pct,
            "percent_name": percent_label(pct),
            "finished": status == "completed",
        })
    return hours


def snapshot_hour(
    study_svc,
    course_id: str,
    hour_id: str,
    *,
    learn_hours: list[dict[str, Any]] | None = None,
    course_svc=None,
    live_saved: int | None = None,
    live_duration: int | None = None,
    skip_live_fetch: bool = False,
) -> dict[str, Any]:
    if course_svc is None:
        from .course import CourseService
        course_svc = CourseService(study_svc.client)
    if learn_hours is None:
        learn_hours = collect_learn_hours(course_svc, course_id)

    hour_title = ""
    chapter_title = ""
    tree_pct = 0.0
    for item in learn_hours:
        if item["hour_id"] == str(hour_id):
            hour_title = item["title"]
            chapter_title = item["chapter_title"]
            tree_pct = float(item.get("percent") or 0)
            break

    try:
        if skip_live_fetch:
            saved = int(live_saved or 0)
            duration = int(live_duration or 0) or 7200
            live_pct = min(1.0, saved / duration) if duration > 0 else 0.0
        else:
            ctx = study_svc.get_hour_context(course_id, hour_id)
            saved = int(ctx.saved_time or 0)
            duration = int(ctx.duration or 0) or 7200
            live_pct = min(1.0, saved / duration) if duration > 0 else 0.0
    except Exception:
        saved = 0
        duration = 0
        live_pct = 0.0

    if tree_pct >= 1.0:
        pct = 1.0
    else:
        pct = live_pct

    return {
        "hour_id": str(hour_id),
        "hour_title": hour_title,
        "chapter_title": chapter_title,
        "percent": pct,
        "percent_name": percent_label(pct),
        "learned_seconds": saved,
        "total_seconds": duration,
        "seconds": saved,
        "duration": duration,
    }


def _effective_course_fraction(entry: dict[str, Any]) -> float:
    """课程有效进度：优先档案页 percent；否则从课节均值推算。"""
    pct = _float_percent(entry.get("percent"))
    if entry.get("finished"):
        return max(pct, 1.0)
    hours = entry.get("hours") or []
    if hours and pct <= 0:
        hour_pcts = [float(h.get("percent") or 0) for h in hours]
        if hour_pcts:
            derived = sum(hour_pcts) / len(hour_pcts)
            if derived > pct:
                pct = derived
                entry["percent"] = pct
                entry["percent_name"] = percent_label(pct)
    return pct


def build_year_progress(
    course_svc,
    study_svc,
    year: str | int,
    *,
    target_hours: int = TARGET_PUBLIC_HOURS,
    active_course_id: str | None = None,
    cert_svc=None,
) -> dict[str, Any]:
    year_str = str(year)
    annual = course_svc.annual_completion(year_str)
    public_num = float(annual.get("publicNum") or 0)
    required = int(annual.get("required_hours") or target_hours or TARGET_PUBLIC_HOURS)
    progress_percent = min(100, round(100 * public_num / required)) if required > 0 else 0

    cert_row = None
    if cert_svc is not None:
        try:
            cert_row = cert_svc.get_year_certificate(year_str)
            if cert_row and cert_row.get("auditStatus") == 1:
                public_num = required
                progress_percent = 100
        except Exception:
            cert_row = None

    enrolled = course_svc.list_year_enrolled(year_str)
    try:
        archives = course_svc.list_year_archives(year_str)
    except Exception:
        archives = []
    courses: list[dict[str, Any]] = []
    current_course_id = ""
    current_course_title = ""

    for row in enrolled:
        course_id = str(row["id"])
        title = str(row.get("courseName") or course_id)
        archive = course_svc.find_archive_for_course(
            year_str, course_id, title, archives=archives,
        )
        if archive is not None:
            archive_pct = float(archive.get("progress_percent") or 0)
            pct = min(1.0, archive_pct / 100.0)
            finished = course_svc.archive_is_finished(archive)
        else:
            finished = course_svc.course_is_finished(row, year=year_str)
            pct = 1.0 if finished else _float_percent(row.get("progress_percent"))
        entry: dict[str, Any] = {
            "course_id": course_id,
            "title": title,
            "percent": pct,
            "percent_name": percent_label(pct),
            "finished": finished,
        }
        if archive is not None:
            entry["archive_progress_percent"] = float(archive.get("progress_percent") or 0)
            entry["earned_hours"] = float(archive.get("earned_hours") or 0)
            entry["credit_hours"] = float(archive.get("credit_hours") or 0)
        try:
            entry["hours"] = collect_learn_hours(course_svc, course_id)
        except Exception:
            entry["hours"] = []
        if not finished and not current_course_id:
            current_course_id = course_id
            current_course_title = title
        courses.append(entry)

    course_learning_percent = 0
    if courses:
        if archives:
            archive_pcts = [
                float(c.get("archive_progress_percent") or 0)
                for c in courses
                if c.get("archive_progress_percent") is not None
            ]
            if archive_pcts:
                course_learning_percent = round(sum(archive_pcts) / len(archive_pcts))
            else:
                effective = [_effective_course_fraction(c) for c in courses]
                course_learning_percent = round(100 * sum(effective) / len(effective))
        else:
            effective = [_effective_course_fraction(c) for c in courses]
            course_learning_percent = round(100 * sum(effective) / len(effective))

    display_percent = progress_percent

    return {
        "year": year_str,
        "required_hours": required,
        "earned_hours": public_num,
        "annual_progress_percent": progress_percent,
        "course_learning_percent": course_learning_percent,
        "progress_percent": display_percent,
        "completed": progress_percent >= 100 or (
            cert_row is not None and cert_row.get("auditStatus") == 1
        ),
        "current_course_id": current_course_id,
        "current_course_title": current_course_title,
        "courses": courses,
        "updated_from": "server",
    }


def build_learning_progress(
    *,
    year: str,
    course_id: str,
    course_title: str,
    hour_snapshot: dict[str, Any],
) -> dict[str, Any]:
    return {
        "year": str(year),
        "course_id": course_id,
        "course_title": course_title,
        **hour_snapshot,
    }


def format_status_msg(
    year: str,
    course_title: str = "",
    hour_title: str = "",
    percent_name: str = "",
) -> str:
    parts = [f"{year}年"]
    if course_title:
        parts.append(course_title)
    if hour_title:
        parts.append(f"{hour_title} {percent_name}".strip())
    return " · ".join(parts)
