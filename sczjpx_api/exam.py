from __future__ import annotations

import re
from typing import Any

from .client import HttpClient
from .responses import ApiResponse


class ExamService:
    def __init__(self, client: HttpClient) -> None:
        self.client = client

    def get_exam_html(self, exam_id: str | int) -> str:
        return self.client.get_text(f"/home/User/exam/id/{exam_id}.html", referer="/home/User/my_course.html")

    def get_pager_id(self, exam_id: str | int) -> str:
        html = self.get_exam_html(exam_id)
        m = re.search(r'name="pager_id"\s+value="(\d+)"', html)
        if not m:
            raise RuntimeError(f"exam {exam_id}: pager_id not found")
        return m.group(1)

    def submit_answers(self, exam_id: str | int, answers: dict[str, Any]) -> ApiResponse:
        pager_id = answers.get("pager_id") or self.get_pager_id(exam_id)
        payload = dict(answers)
        payload.setdefault("pager_id", pager_id)
        self.client.set_referer(f"/home/User/exam/id/{exam_id}.html")
        r = self.client.session.post(
            f"{self.client.base_url}/home/User/submit_exam_answer.html",
            data=payload,
            timeout=60,
        )
        r.raise_for_status()
        text = r.text
        ok = "成功" in text or "及格" in text or "提交" in text
        return ApiResponse(ok=ok, raw={"html": text[:500]}, message="submitted" if ok else "submit_unknown", data=text[:2000])

    def parse_exam_form(self, exam_id: str | int) -> dict[str, Any]:
        html = self.get_exam_html(exam_id)
        pager_id = self.get_pager_id(exam_id)
        answers: dict[str, Any] = {"pager_id": pager_id}
        for m in re.finditer(r'name="(answer_\d+)"', html):
            name = m.group(1)
            if name not in answers:
                answers[name] = "1"
        for m in re.finditer(r'name="(q\d+)"', html):
            name = m.group(1)
            if name not in answers:
                answers[name] = "A"
        if len(answers) <= 1:
            for m in re.finditer(r'type="radio"[^>]*name="([^"]+)"[^>]*value="([^"]+)"', html):
                name, value = m.group(1), m.group(2)
                if name not in answers:
                    answers[name] = value
        return answers

    def pass_exam(self, exam_id: str | int) -> ApiResponse:
        answers = self.parse_exam_form(exam_id)
        if len(answers) <= 1:
            return ApiResponse(ok=False, raw={}, message=f"exam {exam_id}: 未能解析题目")
        return self.submit_answers(exam_id, answers)
