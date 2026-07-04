from __future__ import annotations

import random
import re
import struct
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from .client import HttpClient
from .responses import ApiResponse, parse_code_response


HourStartCallback = Callable[[str, str, dict[str, str]], None]
HourCompleteCallback = Callable[[str, str, dict[str, str], Any], None]
ProgressTickCallback = Callable[[str, str, dict[str, str], int], None]
ShouldStopCallback = Callable[[], bool]


@dataclass
class PlayContext:
    course_id: str
    user_id: str
    list_id: str
    study_code: str
    course_status: int
    duration: int = 0
    purchased: bool = True
    saved_time: int = 0
    hour_title: str = ""


@dataclass
class ProgressProbeResult:
    ok: bool
    course_id: str
    hour_id: str = ""
    play_time_before: float = 0
    play_time_after: float = 0
    delta: float = 0
    probe_seconds: int = 60
    error: str | None = None
    logs: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class StudyHourResult:
    ok: bool
    course_id: str
    hour_id: str
    message: str = ""
    exam_id: str = ""
    final_time: int = 0
    reports: int = 0


REPORT_SCHEDULE = {
    "normal": {"step": 15},
    "fast": {"step": 5},
}
DEFAULT_REPORT_DURATION = 7200
SCZJPX_TYPICAL_HOUR_SECONDS = 2888
CONCURRENT_VIDEO_MARKERS = ("不能同时打开", "多个视频", "跳转", "播放会话")
HOUR_COMPLETE_MARKERS = ("本章已学完", "已学习完成")
CONCURRENT_VIDEO_RETRY_WAIT = 30
CONCURRENT_VIDEO_MAX_RETRIES = 18
HOUR_TRANSITION_WAIT_MIN = 25
HOUR_TRANSITION_WAIT_MAX = 45
_MP4_TAIL_BYTES = 10 * 1024 * 1024
_MP4_FETCH_TIMEOUT = 20
_DURATION_CACHE: dict[str, int] = {}
# 同一账号正在 watch_hour 的课节；禁止再次 GET study 页（会生成新 study_code 导致并发冲突）
_ACTIVE_WATCH_KEYS: dict[str, set[str]] = {}


def _parse_mp4_url(html: str) -> str:
    m = re.search(r'https?://[^"\']+\.mp4', html)
    return m.group(0) if m else ""


def _is_study_redirect_page(html: str) -> bool:
    return len(html) < 4000 and ("跳转提示" in html or "window.location" in html)


def _mp4_duration_seconds(client: HttpClient, url: str) -> int:
    """从 MP4 尾部 moov/mvhd 解析时长（秒）；失败返回 0。"""
    if not url:
        return 0
    cached = _DURATION_CACHE.get(url)
    if cached:
        return cached
    try:
        head = client.session.head(url, timeout=_MP4_FETCH_TIMEOUT)
        head.raise_for_status()
        size = int(head.headers.get("content-length") or 0)
        if size <= 0:
            return 0
        tail = min(size, _MP4_TAIL_BYTES)
        start = max(0, size - tail)
        data = client.session.get(
            url,
            headers={"Range": f"bytes={start}-{size - 1}"},
            timeout=_MP4_FETCH_TIMEOUT,
        ).content
        idx = data.find(b"mvhd")
        if idx < 0:
            return 0
        base = idx + 4
        version = data[base]
        if version == 0:
            timescale = struct.unpack(">I", data[base + 12 : base + 16])[0]
            duration = struct.unpack(">I", data[base + 16 : base + 20])[0]
        else:
            timescale = struct.unpack(">I", data[base + 20 : base + 24])[0]
            duration = struct.unpack(">Q", data[base + 24 : base + 32])[0]
        if not timescale:
            return 0
        seconds = max(1, int(round(duration / timescale)))
        _DURATION_CACHE[url] = seconds
        return seconds
    except Exception:
        return 0


def _interruptible_sleep(seconds: float, should_stop: ShouldStopCallback | None = None) -> bool:
    """Sleep up to `seconds`; return True if stopped early."""
    if seconds <= 0:
        return bool(should_stop and should_stop())
    deadline = time.monotonic() + seconds
    while True:
        if should_stop and should_stop():
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(1.0, remaining))


def _wait_next_report_slot(
    *,
    anchor: float,
    report_index: int,
    step: int,
    should_stop: ShouldStopCallback | None = None,
) -> bool:
    """按墙钟对齐下次上报；若 should_stop 触发则返回 True。"""
    target = anchor + report_index * step
    while True:
        if should_stop and should_stop():
            return True
        delay = target - time.monotonic()
        if delay <= 0:
            return False
        if _interruptible_sleep(delay, should_stop):
            return True


def _wait_between_hours(should_stop: ShouldStopCallback | None = None) -> bool:
    """课节切换前随机等待，便于平台释放上一节播放会话。返回 True 表示已取消。"""
    delay = random.uniform(HOUR_TRANSITION_WAIT_MIN, HOUR_TRANSITION_WAIT_MAX)
    return _interruptible_sleep(delay, should_stop)


def is_concurrent_video_error(message: str) -> bool:
    text = message or ""
    return any(marker in text for marker in CONCURRENT_VIDEO_MARKERS)


class StudyService:
    def __init__(self, client: HttpClient) -> None:
        self.client = client

    def _watch_user_key(self) -> str:
        cookies = self.client.export_cookies()
        return str(cookies.get("user_id") or cookies.get("PHPSESSID") or "anon")

    def _study_path(self, course_id: str | int, hour_id: str | int) -> str:
        return f"/home/User/study/course_id/{course_id}/id/{hour_id}.html"

    def _register_active_watch(self, course_id: str | int, hour_id: str | int) -> str:
        key = f"{course_id}:{hour_id}"
        uid = self._watch_user_key()
        _ACTIVE_WATCH_KEYS.setdefault(uid, set()).add(key)
        return key

    def _unregister_active_watch(self, course_id: str | int, hour_id: str | int) -> None:
        key = f"{course_id}:{hour_id}"
        uid = self._watch_user_key()
        active = _ACTIVE_WATCH_KEYS.get(uid)
        if not active:
            return
        active.discard(key)
        if not active:
            _ACTIVE_WATCH_KEYS.pop(uid, None)

    def _is_active_watch(self, course_id: str | int, hour_id: str | int) -> bool:
        key = f"{course_id}:{hour_id}"
        return key in _ACTIVE_WATCH_KEYS.get(self._watch_user_key(), set())

    @staticmethod
    def _copy_play_context(dst: PlayContext, src: PlayContext) -> None:
        dst.course_id = src.course_id
        dst.user_id = src.user_id
        dst.list_id = src.list_id
        dst.study_code = src.study_code
        dst.course_status = src.course_status
        dst.duration = src.duration
        dst.purchased = src.purchased
        dst.saved_time = src.saved_time
        dst.hour_title = src.hour_title

    def _fetch_hour_context(
        self,
        course_id: str | int,
        hour_id: str | int,
        *,
        allow_while_watching: bool = False,
    ) -> tuple[str, PlayContext]:
        """GET 课节页并解析上下文；播放中默认禁止重复打开。"""
        if not allow_while_watching and self._is_active_watch(course_id, hour_id):
            raise RuntimeError("播放中禁止重复打开课节页")
        path = self._study_path(course_id, hour_id)
        referer = f"/home/User/coursePreview/course_id/{course_id}.html"
        html = self.client.get_text(path, referer=referer)
        if _is_study_redirect_page(html):
            raise RuntimeError("课节页跳转，可能已有其他播放会话")
        return html, self.get_hour_context(course_id, hour_id, html=html)

    def _resolve_hour_duration(
        self,
        course_id: str | int,
        hour_id: str | int,
        html: str,
    ) -> int:
        cache_key = f"{course_id}:{hour_id}"
        cached = _DURATION_CACHE.get(cache_key)
        if cached:
            return cached
        mp4_url = _parse_mp4_url(html)
        if mp4_url:
            cached = _DURATION_CACHE.get(mp4_url)
            if cached:
                _DURATION_CACHE[cache_key] = cached
                return cached
        duration = _mp4_duration_seconds(self.client, mp4_url)
        if duration > 0:
            _DURATION_CACHE[cache_key] = duration
        return duration

    def get_play_context(self, course_id: str | int, *, html: str | None = None) -> PlayContext:
        text = html or self.client.get_text(
            f"/home/User/coursePreview/course_id/{course_id}.html",
            referer="/home/User/my_course.html",
        )
        if "请先购买后再学习" in text:
            raise RuntimeError("课程未购买，请先调用 CourseService.purchase_or_enter")

        def _pick(pattern: str, default: str = "") -> str:
            m = re.search(pattern, text)
            return m.group(1) if m else default

        saved_m = re.search(r'savedTime = parseInt\("(\d+)"\)', text)
        return PlayContext(
            course_id=str(course_id),
            user_id=_pick(r'user_id:\s*"(\d+)"') or str(self.client.export_cookies().get("user_id") or ""),
            list_id=_pick(r'list_id:\s*"(\d+)"') or _pick(r'list_id:\s*(\d+)'),
            study_code=_pick(r'study_code:\s*"([a-z0-9]+)"'),
            course_status=int(_pick(r'course_status\s*=\s*parseInt\("(\d+)"\)', "0") or 0),
            duration=0,
            purchased=True,
            saved_time=int(saved_m.group(1)) if saved_m else 0,
        )

    def get_hour_context(
        self,
        course_id: str | int,
        hour_id: str | int,
        *,
        html: str | None = None,
        allow_while_watching: bool = False,
    ) -> PlayContext:
        if html is None:
            if not allow_while_watching and self._is_active_watch(course_id, hour_id):
                raise RuntimeError("播放中禁止重复打开课节页")
            path = self._study_path(course_id, hour_id)
            text = self.client.get_text(path, referer=f"/home/User/coursePreview/course_id/{course_id}.html")
        else:
            text = html
        if _is_study_redirect_page(text):
            raise RuntimeError("课节页跳转，可能已有其他播放会话")
        ctx = self.get_play_context(course_id, html=text)
        ctx.list_id = str(hour_id)
        title_m = re.search(r"<title>([^<|]+)", text)
        if title_m:
            ctx.hour_title = title_m.group(1).strip()
        duration = self._resolve_hour_duration(course_id, hour_id, text)
        if duration > 0:
            ctx.duration = duration
        return ctx

    def report_progress(
        self,
        ctx: PlayContext,
        *,
        current_time: int,
        report_type: int = 1,
        duration: int | None = None,
    ) -> ApiResponse:
        self.client.set_referer(f"/home/User/study/course_id/{ctx.course_id}/id/{ctx.list_id}.html")
        dur = int(duration if duration is not None else ctx.duration or 0)
        if dur <= 0:
            dur = SCZJPX_TYPICAL_HOUR_SECONDS
        payload: dict[str, Any] = {
            "course_id": ctx.course_id,
            "user_id": ctx.user_id,
            "currentTime": int(current_time),
            "duration": dur,
            "type": report_type,
            "study_code": ctx.study_code,
            "list_id": ctx.list_id,
        }
        data = self.client.form_post("/home/User/reckon_by_time.html", payload)
        code = data.get("code")
        try:
            code_int = int(code)
        except (TypeError, ValueError):
            code_int = None
        ok = code_int in (200, 1)
        resp = ApiResponse(ok=ok, raw=data, message=str(data.get("msg") or ""), code=code_int)
        extra: dict[str, Any] = {}
        if data.get("question_id"):
            extra["question_id"] = data.get("question_id")
        if extra:
            resp.data = extra
        return resp

    def _hour_duration(self, ctx: PlayContext) -> int:
        if int(ctx.duration or 0) > 0:
            return int(ctx.duration)
        return SCZJPX_TYPICAL_HOUR_SECONDS

    def _finalize_hour(
        self,
        ctx: PlayContext,
        *,
        duration: int,
        reports: int = 0,
    ) -> StudyHourResult:
        """模拟前端播完：type=2 结束 + type=3 暂停，标记课节完成。"""
        dur = int(duration)
        self.report_progress(ctx, current_time=dur, report_type=2, duration=dur)
        resp = self.report_progress(ctx, current_time=dur, report_type=3, duration=dur)
        reports += 2
        if resp.data and resp.data.get("question_id"):
            return StudyHourResult(
                ok=True,
                course_id=ctx.course_id,
                hour_id=ctx.list_id,
                message="课节完成，可考试",
                exam_id=str(resp.data["question_id"]),
                final_time=dur,
                reports=reports,
            )
        msg = resp.message or "课节已完成"
        ok = resp.ok or any(marker in msg for marker in HOUR_COMPLETE_MARKERS)
        return StudyHourResult(
            ok=ok,
            course_id=ctx.course_id,
            hour_id=ctx.list_id,
            message=msg if ok else (msg or "课节结束上报失败"),
            final_time=dur,
            reports=reports,
        )

    def _hour_completed_on_preview(self, course_id: str | int, hour_id: str | int) -> bool:
        from .course import CourseService

        hours = CourseService(self.client).list_course_hours(course_id)
        row = next((h for h in hours if str(h.get("hour_id")) == str(hour_id)), None)
        return bool(row and row.get("status") == "completed")

    def _wait_out_concurrent_video_block(
        self,
        course_id: str | int,
        hour_id: str | int,
        ctx: PlayContext,
        *,
        current_time: int,
        attempt: int,
        should_stop: ShouldStopCallback | None = None,
        on_heartbeat: Callable[[], None] | None = None,
    ) -> bool:
        """暂停当前会话 → 等待平台释放；仅在多次失败后刷新 study_code。返回 True 表示已取消。"""
        for _ in range(3):
            try:
                self.report_progress(ctx, current_time=current_time, report_type=3)
            except Exception:
                pass
        wait_secs = CONCURRENT_VIDEO_RETRY_WAIT + min(attempt, 10) * 15
        deadline = time.monotonic() + wait_secs
        while True:
            if should_stop and should_stop():
                return True
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            if on_heartbeat:
                try:
                    on_heartbeat()
                except Exception:
                    pass
            time.sleep(min(3.0, remaining))
        if attempt >= 3:
            try:
                _, fresh = self._fetch_hour_context(
                    course_id, hour_id, allow_while_watching=True,
                )
                self._copy_play_context(ctx, fresh)
            except Exception:
                pass
        return False

    def probe_progress(
        self,
        course_id: str | int,
        *,
        probe_seconds: int = 60,
        min_delta: float = 1,
        report_mode: str = "normal",
    ) -> ProgressProbeResult:
        from .course import CourseService

        course_svc = CourseService(self.client)
        if not course_svc.is_purchased(course_id):
            purchase = course_svc.purchase_free_or_enter(course_id)
            if not purchase.ok:
                return ProgressProbeResult(
                    ok=False,
                    course_id=str(course_id),
                    error=f"购课失败: {purchase.message}",
                    probe_seconds=probe_seconds,
                )

        hours = course_svc.list_course_hours(course_id)
        target = next((h for h in hours if h.get("status") != "completed"), None)
        if target is None and hours:
            target = hours[0]
        if target is None:
            return ProgressProbeResult(
                ok=False,
                course_id=str(course_id),
                error="未找到可探测课节",
                probe_seconds=probe_seconds,
            )

        hour_id = str(target["hour_id"])
        path = target["path"]
        html_before = self.client.get_text(path, referer=f"/home/User/coursePreview/course_id/{course_id}.html")
        ctx = self.get_hour_context(course_id, hour_id, html=html_before)
        before = float(ctx.saved_time)
        schedule = REPORT_SCHEDULE.get(report_mode, REPORT_SCHEDULE["normal"])
        step = schedule["step"]
        anchor = time.monotonic()

        deadline = time.monotonic() + max(1, probe_seconds)
        current = int(before)
        reports = 0
        while time.monotonic() < deadline:
            current += step
            resp = self.report_progress(ctx, current_time=current, report_type=1)
            if not resp.ok:
                return ProgressProbeResult(
                    ok=False,
                    course_id=str(course_id),
                    hour_id=hour_id,
                    play_time_before=before,
                    play_time_after=before,
                    delta=0,
                    probe_seconds=probe_seconds,
                    error=f"上报失败: {resp.message}",
                    logs=[{"stage": "probe", "ok": False, "message": resp.message}],
                )
            reports += 1
            if time.monotonic() >= deadline:
                break
            _wait_next_report_slot(anchor=anchor, report_index=reports, step=step)

        html_after = self.client.get_text(path, referer=f"/home/User/coursePreview/course_id/{course_id}.html")
        ctx_after = self.get_hour_context(course_id, hour_id, html=html_after)
        after = float(ctx_after.saved_time)
        delta = after - before
        ok = delta >= min_delta
        return ProgressProbeResult(
            ok=ok,
            course_id=str(course_id),
            hour_id=hour_id,
            play_time_before=before,
            play_time_after=after,
            delta=delta,
            probe_seconds=probe_seconds,
            error=None if ok else f"progress delta {delta} < min_delta {min_delta}",
            logs=[{
                "stage": "probe",
                "ok": ok,
                "message": f"delta={delta:.1f}s (before={before}, after={after})",
            }],
        )

    def watch_hour(
        self,
        course_id: str | int,
        hour_id: str | int,
        *,
        report_mode: str = "normal",
        max_seconds: int | None = None,
        on_hour_start: HourStartCallback | None = None,
        on_progress_tick: ProgressTickCallback | None = None,
        course_title: str = "",
        should_stop: ShouldStopCallback | None = None,
    ) -> StudyHourResult:
        ctx: PlayContext | None = None
        finalized = False
        title = course_title or str(hour_id)
        hour_info: dict[str, str] = {}
        current = 0
        reports = 0
        duration = SCZJPX_TYPICAL_HOUR_SECONDS
        start_time = 0

        def _heartbeat() -> None:
            if on_progress_tick and hour_info:
                on_progress_tick(str(course_id), title, hour_info, current)

        self._register_active_watch(course_id, hour_id)
        try:
            _, ctx = self._fetch_hour_context(course_id, hour_id, allow_while_watching=True)
            # course_status 为服务端每课节的真实完成标记（1=已完成计时），预览页可能滞后/不准。
            if ctx.course_status != 0:
                return StudyHourResult(
                    ok=True,
                    course_id=str(course_id),
                    hour_id=str(hour_id),
                    message="课节已完成",
                    final_time=ctx.saved_time,
                )

            schedule = REPORT_SCHEDULE.get(report_mode, REPORT_SCHEDULE["normal"])
            step = schedule["step"]
            duration = self._hour_duration(ctx)
            start_time = int(ctx.saved_time)
            if start_time >= duration:
                finalized = True
                return self._finalize_hour(ctx, duration=duration)
            current = max(min(start_time, duration - 1), step)
            reports = 0
            title = course_title or ctx.hour_title or str(hour_id)
            hour_info = {
                "hour_id": str(hour_id),
                "title": title,
                "chapter_title": "",
                "saved_time": str(start_time),
                "total_seconds": str(duration),
            }
            if on_hour_start:
                on_hour_start(str(course_id), title, hour_info)
            concurrent_retries = 0
            anchor = time.monotonic()

            while True:
                if should_stop and should_stop():
                    return StudyHourResult(
                        ok=False,
                        course_id=str(course_id),
                        hour_id=str(hour_id),
                        message="已取消",
                        final_time=current,
                        reports=reports,
                    )
                report_time = min(current, duration)
                resp = self.report_progress(ctx, current_time=report_time, report_type=1, duration=duration)
                reports += 1
                if on_progress_tick:
                    on_progress_tick(str(course_id), title, hour_info, report_time)
                if not resp.ok:
                    if (
                        is_concurrent_video_error(resp.message)
                        and concurrent_retries < CONCURRENT_VIDEO_MAX_RETRIES
                    ):
                        concurrent_retries += 1
                        _heartbeat()
                        if self._wait_out_concurrent_video_block(
                            course_id,
                            hour_id,
                            ctx,
                            current_time=report_time,
                            attempt=concurrent_retries,
                            should_stop=should_stop,
                            on_heartbeat=_heartbeat,
                        ):
                            return StudyHourResult(
                                ok=False,
                                course_id=str(course_id),
                                hour_id=str(hour_id),
                                message="已取消",
                                final_time=report_time,
                                reports=reports,
                            )
                        reports -= 1
                        continue
                    return StudyHourResult(
                        ok=False,
                        course_id=str(course_id),
                        hour_id=str(hour_id),
                        message=resp.message,
                        final_time=report_time,
                        reports=reports,
                    )
                concurrent_retries = 0
                if resp.data and resp.data.get("question_id"):
                    finalized = True
                    return StudyHourResult(
                        ok=True,
                        course_id=str(course_id),
                        hour_id=str(hour_id),
                        message="课节完成，可考试",
                        exam_id=str(resp.data["question_id"]),
                        final_time=report_time,
                        reports=reports,
                    )

                if max_seconds is not None and (report_time - start_time) >= max_seconds:
                    return StudyHourResult(
                        ok=True,
                        course_id=str(course_id),
                        hour_id=str(hour_id),
                        message=f"已达 max_seconds={max_seconds}，可续跑",
                        final_time=report_time,
                        reports=reports,
                    )

                if report_time >= duration:
                    result = self._finalize_hour(ctx, duration=duration, reports=reports)
                    finalized = True
                    if on_progress_tick:
                        on_progress_tick(str(course_id), title, hour_info, duration)
                    return result

                current += step
                if _wait_next_report_slot(
                    anchor=anchor, report_index=reports, step=step, should_stop=should_stop,
                ):
                    return StudyHourResult(
                        ok=False,
                        course_id=str(course_id),
                        hour_id=str(hour_id),
                        message="已取消",
                        final_time=report_time,
                        reports=reports,
                    )
        finally:
            self._unregister_active_watch(course_id, hour_id)
            if ctx is not None and not finalized:
                try:
                    self.report_progress(
                        ctx,
                        current_time=min(int(current or 0), duration),
                        report_type=3,
                        duration=duration,
                    )
                except Exception:
                    pass

    def study_course(
        self,
        course_id: str | int,
        *,
        course_title: str = "",
        report_mode: str = "normal",
        max_hours: int | None = None,
        max_study_seconds: int | None = None,
        year: str | int | None = None,
        on_hour_start: HourStartCallback | None = None,
        on_hour_complete: HourCompleteCallback | None = None,
        on_progress_tick: ProgressTickCallback | None = None,
        should_stop: ShouldStopCallback | None = None,
    ) -> list[StudyHourResult]:
        from .course import CourseService

        course_svc = CourseService(self.client)
        if not course_svc.is_purchased(course_id):
            purchase = course_svc.purchase_free_or_enter(course_id)
            if not purchase.ok:
                return [StudyHourResult(
                    ok=False,
                    course_id=str(course_id),
                    hour_id="",
                    message=f"购课失败: {purchase.message}",
                )]

        title = course_title or f"课程{course_id}"
        hours = course_svc.list_course_hours(course_id)
        pending = [h for h in hours if h.get("status") != "completed"]
        if not pending and year is not None and hours:
            # 预览页显示已全部学完，但平台「获得学时」尚未入账：
            # 逐节按服务端 course_status 复核（watch_hour 会跳过真正已完成的课节）。
            archive = course_svc.find_archive_for_course(year, course_id, title)
            if archive is not None and not course_svc.archive_is_finished(archive):
                pending = list(hours)
        if not pending:
            return [StudyHourResult(
                ok=True,
                course_id=str(course_id),
                hour_id="",
                message="课程已全部完成",
            )]

        if max_hours is not None:
            pending = pending[:max_hours]

        results: list[StudyHourResult] = []
        for idx, hour in enumerate(pending):
            hour_id = str(hour["hour_id"])
            hour_title = str(hour.get("title") or hour_id)
            hour_info = {
                "hour_id": hour_id,
                "title": hour_title,
                "chapter_title": "",
            }
            result = self.watch_hour(
                course_id,
                hour_id,
                report_mode=report_mode,
                max_seconds=max_study_seconds,
                on_hour_start=on_hour_start,
                on_progress_tick=on_progress_tick,
                course_title=title,
                should_stop=should_stop,
            )
            results.append(result)
            if on_hour_complete:
                on_hour_complete(str(course_id), title, hour_info, result)
            if not result.ok:
                break
            if idx + 1 < len(pending):
                if _wait_between_hours(should_stop):
                    results.append(StudyHourResult(
                        ok=False,
                        course_id=str(course_id),
                        hour_id="",
                        message="已取消",
                    ))
                    break
        return results
