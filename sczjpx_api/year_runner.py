"""B 型年度任务运行器 — 供 run_year.py 与 Phase 5 Worker 调用。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .certificate import CertificateService
from .course import CourseService
from .exam import ExamService
from .study import ProgressProbeResult, StudyService
from .year_task import run_year_task


@dataclass
class StageLog:
    stage: str
    ok: bool
    message: str = ""
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class YearRunnerResult:
    year: str
    success: bool
    earned_hours: float = 0.0
    required_hours: float = 0.0
    summary: str = ""
    error: str | None = None
    logs: list[StageLog] = field(default_factory=list)
    raw: Any = None


class YearTaskRunner:
    def __init__(
        self,
        course_svc: CourseService,
        study_svc: StudyService,
        cert_svc: CertificateService,
        exam_svc: ExamService | None = None,
    ) -> None:
        self.course = course_svc
        self.study = study_svc
        self.cert = cert_svc
        self.exam = exam_svc
        self._logs: list[StageLog] = []

    def _on_phase(self, phase: str, msg: str) -> None:
        self._logs.append(StageLog(phase, True, msg))

    def probe_year(
        self,
        year: str,
        *,
        probe_seconds: int = 60,
        min_delta: float = 1,
        report_mode: str = "normal",
    ) -> ProgressProbeResult:
        from .year_task import probe_year_progress

        return probe_year_progress(
            self.course, self.study, year,
            probe_seconds=probe_seconds, min_delta=min_delta, report_mode=report_mode,
        )

    def run_year(
        self,
        year: str,
        *,
        report_mode: str = "normal",
        max_hours_per_course: int | None = None,
    ) -> YearRunnerResult:
        self._logs = []
        cert_row = self.cert.get_year_certificate(year)
        required = float((cert_row or {}).get("required_hours") or 31)
        earned_before = float((cert_row or {}).get("earned_hours") or 0)

        result = run_year_task(
            self.course,
            self.study,
            self.cert,
            self.exam,
            year,
            report_mode=report_mode,
            target_public_hours=required,
            max_hours_per_course=max_hours_per_course,
            on_phase=self._on_phase,
        )

        cert_after = result.certificate or self.cert.get_year_certificate(year)
        earned_after = float((cert_after or {}).get("earned_hours") or earned_before)

        return YearRunnerResult(
            year=str(year),
            success=result.ok,
            earned_hours=earned_after,
            required_hours=required,
            summary=result.message,
            error=None if result.ok else result.message,
            logs=list(self._logs),
            raw=result,
        )
