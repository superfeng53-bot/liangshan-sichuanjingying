"""B 型公需年度 Worker — SCZJPX。"""
from __future__ import annotations

import json
import time
from typing import Any

from sczjpx_api.captcha_limiter import get_cooldown_remaining
from sczjpx_api.progress_snapshot import (
    TARGET_PUBLIC_HOURS,
    build_learning_progress,
    build_year_progress,
    format_status_msg,
    percent_label,
    resolve_snapshot_progress,
)
from sczjpx_api.study import is_concurrent_video_error
from sczjpx_api.year_task import run_year_task

from .worker_base import AccountWorkerBase, PipelineResult


class AccountWorker(AccountWorkerBase):
    PROGRESS_TICK_INTERVAL = 20.0
    YEAR_SNAPSHOT_INTERVAL = 60.0

    def run_pipeline(self, account: dict, client) -> PipelineResult:
        return PipelineResult(
            success=False,
            final_state="failed",
            status_msg="本站为 B 型公需年度，请使用 run_year_pipeline",
            hard_failure=True,
        )

    def get_session_probe(self):
        user_id = str(self._account["id"])

        def _probe() -> None:
            profile = self._sm.get_member_service(user_id).get_profile()
            if not profile.get("user_id") and not profile.get("mobile") and not profile.get("realname"):
                raise RuntimeError("profile probe returned empty")

        return _probe

    def fetch_member_profile(self, client) -> dict[str, Any]:
        data = self._sm.get_member_service(str(self._account["id"])).get_profile()
        real_name = str(data.get("realname") or data.get("realName") or data.get("userName") or "").strip()
        return {
            "display_name": real_name,
            "real_name": real_name,
            "id_card": str(data.get("idCard") or data.get("idcard") or "").strip(),
            "user_profile": data,
        }

    def _merge_extra(self, acc_id: int, patch: dict[str, Any]) -> dict[str, Any]:
        account = self._store.get_account(acc_id) or {}
        extra = json.loads(account.get("extra_json") or "{}")
        extra.update(patch)
        self._store.update_extra(acc_id, extra)
        return extra

    def _refresh_year_snapshot(
        self,
        acc_id: int,
        user_id: str,
        year: str,
        *,
        active_course_id: str | None = None,
    ) -> dict[str, Any]:
        course_svc = self._sm.get_course_service(user_id)
        study_svc = self._sm.get_study_service(user_id)
        cert_svc = self._sm.get_certificate_service(user_id)
        snapshot = build_year_progress(
            course_svc,
            study_svc,
            year,
            target_hours=TARGET_PUBLIC_HOURS,
            active_course_id=active_course_id,
            cert_svc=cert_svc,
        )
        account = self._store.get_account(acc_id) or {}
        extra = json.loads(account.get("extra_json") or "{}")
        year_status = dict(extra.get("year_status") or {})
        prev = dict(year_status.get(str(year)) or {})
        prev.update(snapshot)
        year_status[str(year)] = prev
        extra["year_status"] = year_status
        extra["progress_percent"] = resolve_snapshot_progress(snapshot)
        self._store.update_extra(acc_id, extra)
        return snapshot

    def _hour_snap_live(
        self,
        study_svc,
        course_svc,
        course_id: str,
        hour: dict[str, Any],
        play_seconds: int,
    ) -> dict[str, Any]:
        hour_id = str(hour.get("hour_id") or "")
        title = str(hour.get("title") or "")
        total = int(hour.get("total_seconds") or 7200)
        learned = int(play_seconds if play_seconds is not None else hour.get("saved_time") or 0)
        frac = min(1.0, learned / total) if total > 0 and learned > 0 else 0.0
        return {
            "hour_id": hour_id,
            "hour_title": title,
            "title": title,
            "chapter_title": hour.get("chapter_title") or "",
            "percent": frac,
            "percent_name": percent_label(frac),
            "learned_seconds": learned,
            "total_seconds": total,
            "seconds": learned,
            "duration": total,
        }

    def run_year_pipeline(self, account: dict, client, year: str) -> PipelineResult:
        acc_id = account["id"]
        username = account["username"]
        password = account["password"]
        extra = json.loads(account.get("extra_json") or "{}")
        user_id = str(acc_id)
        report_mode = extra.get("report_mode") or "normal"
        course_svc = self._sm.get_course_service(user_id)
        study_svc = self._sm.get_study_service(user_id)
        last_tick_write = [0.0]
        last_snapshot_write = [0.0]

        def on_phase(phase: str, msg: str) -> None:
            cur_extra = json.loads((self._store.get_account(acc_id) or account).get("extra_json") or "{}")
            cur_extra["phase"] = phase
            cur_extra["current_year"] = year
            if phase == "video_play" and "：" in msg:
                cur_extra["current_course_title"] = msg.split("：", 1)[-1]
            self._store.update_extra(acc_id, cur_extra)

        def on_hour_start(course_id: str, course_title: str, hour: dict[str, str]) -> None:
            hour_id = hour.get("hour_id") or ""
            saved = int(hour.get("saved_time") or 0)
            total = int(hour.get("total_seconds") or 7200)
            frac = min(1.0, saved / total) if total > 0 and saved > 0 else 0.0
            hour_snap = {
                "hour_id": hour_id,
                "hour_title": hour.get("title") or "",
                "chapter_title": hour.get("chapter_title") or "",
                "percent": frac,
                "percent_name": percent_label(frac),
                "learned_seconds": saved,
                "total_seconds": total,
            }
            learning = build_learning_progress(
                year=year,
                course_id=course_id,
                course_title=course_title,
                hour_snapshot=hour_snap,
            )
            status = format_status_msg(
                year, course_title,
                hour_snap.get("hour_title") or hour.get("title") or "",
                hour_snap.get("percent_name") or "",
            )
            self._store.update_account_status(acc_id, "running", status)
            self._merge_extra(acc_id, {
                "learning_progress": learning,
                "current_course_id": course_id,
                "current_course_title": course_title,
            })

        def on_progress_tick(course_id: str, course_title: str, hour: dict[str, str], play_seconds: int) -> None:
            now = time.monotonic()
            if now - last_tick_write[0] < self.PROGRESS_TICK_INTERVAL:
                return
            last_tick_write[0] = now
            hour_snap = self._hour_snap_live(study_svc, course_svc, course_id, hour, play_seconds)
            learning = build_learning_progress(
                year=year, course_id=course_id, course_title=course_title, hour_snapshot=hour_snap,
            )
            status = format_status_msg(
                year, course_title,
                hour_snap.get("hour_title") or hour.get("title") or "",
                hour_snap.get("percent_name") or "",
            )
            self._store.update_account_status(acc_id, "running", status)
            patch: dict[str, Any] = {"learning_progress": learning}
            if now - last_snapshot_write[0] >= self.YEAR_SNAPSHOT_INTERVAL:
                last_snapshot_write[0] = now
                snapshot = self._refresh_year_snapshot(
                    acc_id, user_id, year, active_course_id=course_id,
                )
                patch["progress_percent"] = resolve_snapshot_progress(snapshot)
            self._merge_extra(acc_id, patch)

        def on_hour_complete(course_id: str, course_title: str, hour: dict[str, str], resp) -> None:
            snapshot = self._refresh_year_snapshot(
                acc_id, user_id, year, active_course_id=course_id,
            )
            hour_id = hour.get("hour_id") or ""
            final_time = int(getattr(resp, "final_time", 0) or 0)
            total = int(hour.get("total_seconds") or 7200)
            finished = bool(getattr(resp, "ok", False))
            frac = 1.0 if finished else (min(1.0, final_time / total) if total > 0 else 0.0)
            hour_snap = {
                "hour_id": hour_id,
                "hour_title": hour.get("title") or "",
                "title": hour.get("title") or "",
                "chapter_title": hour.get("chapter_title") or "",
                "percent": frac,
                "percent_name": percent_label(frac),
                "learned_seconds": final_time,
                "total_seconds": total,
                "seconds": final_time,
                "duration": total,
            }
            learning = build_learning_progress(
                year=year, course_id=course_id, course_title=course_title, hour_snapshot=hour_snap,
            )
            status = format_status_msg(
                year, course_title,
                hour_snap.get("hour_title") or hour.get("title") or "",
                hour_snap.get("percent_name") or "",
            )
            self._store.update_account_status(acc_id, "running", status)
            self._merge_extra(acc_id, {
                "learning_progress": learning,
                "progress_percent": resolve_snapshot_progress(snapshot),
            })

        def _execute(_client):
            if self._check_cancelled():
                from sczjpx_api.year_task import YearTaskResult
                return YearTaskResult(ok=False, year=year, message="已取消", phase="video_play")
            return run_year_task(
                course_svc,
                study_svc,
                self._sm.get_certificate_service(user_id),
                self._sm.get_exam_service(user_id),
                year,
                report_mode=report_mode,
                on_phase=on_phase,
                on_hour_start=on_hour_start,
                on_hour_complete=on_hour_complete,
                on_progress_tick=on_progress_tick,
                should_stop=self._check_cancelled,
            )

        try:
            result = self.call_with_session_retry(acc_id, username, password, extra, _execute)
        except Exception as exc:
            msg = str(exc)
            hard = self._is_hard_auth_error(msg)
            if "验证码" in msg and get_cooldown_remaining() > 0:
                hard = False
            return PipelineResult(
                success=False, final_state="failed", status_msg=msg, error=msg, hard_failure=hard,
            )

        if self._check_cancelled() or result.message == "已取消":
            return PipelineResult(success=False, final_state="failed", status_msg="已取消")

        logs = [{"stage": result.phase, "ok": result.ok, "message": result.message, "year": result.year}]
        extra_updates: dict[str, Any] = {}
        try:
            final_snapshot = self._refresh_year_snapshot(acc_id, user_id, year)
        except Exception:
            final_snapshot = {}
        year_status = dict(extra.get("year_status") or {})
        year_entry = dict(year_status.get(str(year)) or {})
        year_entry.update(final_snapshot)
        year_entry.update({
            "ok": result.ok, "skipped": result.skipped, "phase": result.phase, "message": result.message,
        })
        year_status[str(year)] = year_entry
        extra_updates["year_status"] = year_status
        extra_updates["progress_percent"] = resolve_snapshot_progress(
            final_snapshot or year_entry,
        )
        if result.certificate:
            extra_updates["certificate_status"] = result.certificate

        cur_extra = json.loads((self._store.get_account(acc_id) or account).get("extra_json") or "{}")
        cur_extra.update(extra_updates)
        self._store.update_extra(acc_id, cur_extra)

        if result.ok or result.skipped:
            return PipelineResult(
                success=True, final_state="completed", status_msg=result.message,
                logs=logs, extra_updates=extra_updates,
            )

        hard = result.phase in ("purchase_check",) and "未购" in result.message
        skip_retry = is_concurrent_video_error(result.message)
        final_state = "retrying" if skip_retry else "failed"
        return PipelineResult(
            success=False, final_state=final_state, status_msg=result.message, error=result.message,
            logs=logs, extra_updates=extra_updates, hard_failure=hard, skip_retry_bump=skip_retry,
        )
