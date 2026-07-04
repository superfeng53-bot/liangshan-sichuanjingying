from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

from .client import HttpClient
from .responses import ApiResponse, parse_code_response


@dataclass
class CourseCard:
    course_id: str
    title: str
    progress_percent: float
    action: str
    preview_path: str


class CourseService:
    PARENT_GONGXU = "1"
    PARENT_MAJOR = "10"

    def __init__(self, client: HttpClient) -> None:
        self.client = client

    def list_year_courses(self, year: str | int, *, list_type: str = "") -> list[CourseCard]:
        suffix = f"/type/{list_type}" if list_type else ""
        base_path = f"/home/User/courseList/cat_id/{year}{suffix}.html"
        cards: list[CourseCard] = []
        for text in self._iter_paginated_pages(base_path, referer="/home/User/index.html"):
            for card in self._parse_course_cards(text):
                if any(c.course_id == card.course_id for c in cards):
                    continue
                cards.append(card)
        return cards

    def list_choose_courses(self, parent_id: str, *, year: str | int | None = None) -> list[dict[str, Any]]:
        if year is not None:
            base_path = f"/home/User/choose_curse/parent_id/{parent_id}/sub_id/0/sub3_id/0/sub4_id/0/year/{year}.html"
        else:
            base_path = f"/home/User/choose_curse/parent_id/{parent_id}.html"
        courses: list[dict[str, Any]] = []
        for text in self._iter_paginated_pages(base_path, referer="/home/User/choose_curse/parent_id/1.html"):
            for row in self._parse_choose_courses(text):
                if any(c["course_id"] == row["course_id"] for c in courses):
                    continue
                courses.append(row)
        return courses

    def purchase_or_enter(self, course_id: str | int) -> ApiResponse:
        self.client.set_referer("/home/User/courseList/cat_id/2026.html")
        data = self.client.form_post("/home/User/selection.html", {"course_id": str(course_id)})
        resp = parse_code_response(data)
        if resp.ok:
            resp.data = {
                "order_id": data.get("order_id"),
                "url": self._abs_url(str(data.get("url") or "")),
            }
        return resp

    def add_to_cart(self, course_id: str | int) -> ApiResponse:
        self.client.set_referer("/home/User/choose_curse/parent_id/10.html")
        data = self.client.form_post("/home/User/course_cart_add.html", {"course_id": str(course_id)})
        resp = parse_code_response(data)
        if resp.ok:
            resp.data = {
                "cart_count": data.get("cart_count"),
                "url": self._abs_url(str(data.get("url") or "")),
            }
        return resp

    def cart_checkout(self) -> ApiResponse:
        self.client.set_referer("/home/User/course_cart.html")
        data = self.client.form_post("/home/User/course_cart_checkout.html", {})
        resp = parse_code_response(data)
        if resp.ok:
            resp.data = {
                "order_id": data.get("order_id"),
                "url": self._abs_url(str(data.get("url") or "")),
            }
        return resp

    def pay_with_balance(self, order_id: str | int) -> ApiResponse:
        self.client.set_referer(f"/home/User/course_pay/order_id/{order_id}.html")
        data = self.client.form_post("/home/User/balancepay.html", {"order_id": str(order_id)})
        resp = parse_code_response(data)
        if resp.ok and data.get("url"):
            resp.data = {"url": self._abs_url(str(data["url"]))}
        return resp

    def purchase_free_or_enter(self, course_id: str | int) -> ApiResponse:
        """公需课包：已购则进播放；未购则下单，0 元则余额支付。"""
        step = self.purchase_or_enter(course_id)
        if not step.ok:
            return step
        order_id = (step.data or {}).get("order_id")
        if order_id:
            pay = self.pay_with_balance(order_id)
            if not pay.ok:
                return pay
            step.message = pay.message or step.message
            if pay.data:
                step.data["pay_url"] = pay.data.get("url")
        return step

    def get_preview_html(self, course_id: str | int) -> str:
        path = f"/home/User/coursePreview/course_id/{course_id}.html"
        return self.client.get_text(path, referer="/home/User/my_course.html")

    def is_purchased(self, course_id: str | int) -> bool:
        text = self.get_preview_html(course_id)
        return "请先购买后再学习" not in text

    def list_year_enrolled(self, year: str | int) -> list[dict[str, Any]]:
        cards = self.list_year_courses(str(year))
        rows: list[dict[str, Any]] = []
        for card in cards:
            exam_id = self._find_exam_id(card.course_id)
            rows.append({
                "id": card.course_id,
                "courseName": card.title or f"课程{card.course_id}",
                "progress_percent": card.progress_percent,
                "action": card.action,
                "examId": exam_id,
            })
        return rows

    def list_year_archives(self, year: str | int) -> list[dict[str, Any]]:
        """解析证书档案页 — 平台计入学时的权威进度。"""
        path = f"/home/User/archives/cat_id/{year}.html"
        html = self.client.get_text(path, referer="/home/User/certificate.html")
        rows: list[dict[str, Any]] = []
        pattern = re.compile(
            r"<tr>\s*<td>([^<]+)</td>\s*<td>([\d.]+)</td>\s*<td>\s*([\d.]+)%\s*</td>\s*"
            r"<td>\s*([^<]*)\s*</td>\s*<td>([\d.]+)</td>\s*<td>([\d.]+)</td>\s*<td>([^<]*)</td>\s*</tr>",
            re.S,
        )
        for m in pattern.finditer(html):
            rows.append({
                "title": m.group(1).strip(),
                "credit_hours": float(m.group(2)),
                "progress_percent": float(m.group(3)),
                "exam_required": m.group(4).strip(),
                "max_exam_score": float(m.group(5)),
                "earned_hours": float(m.group(6)),
                "earned_at": m.group(7).strip(),
            })
        return rows

    @staticmethod
    def _normalize_title(title: str) -> str:
        text = re.sub(r"\.{2,}", "", str(title or ""))
        text = re.sub(r"[""\"''']", "", text)
        return re.sub(r"\s+", "", text).lower()

    @classmethod
    def _titles_match(cls, left: str, right: str) -> bool:
        a = cls._normalize_title(left)
        b = cls._normalize_title(right)
        if not a or not b:
            return False
        if a == b or a.startswith(b) or b.startswith(a):
            return True
        n = min(len(a), len(b), 12)
        return a[:n] == b[:n]

    def find_archive_for_course(
        self,
        year: str | int,
        course_id: str | int,
        course_name: str,
        *,
        archives: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any] | None:
        rows = archives if archives is not None else self.list_year_archives(year)
        name = str(course_name or "")
        for row in rows:
            if self._titles_match(name, row.get("title") or ""):
                return row
        return None

    @staticmethod
    def archive_is_finished(archive: dict[str, Any] | None) -> bool:
        if not archive:
            return False
        # 平台按「获得学时」计入公需；进度条 100% 但获得学时为 0 时仍未入账，需继续学习。
        credit = float(archive.get("credit_hours") or 0)
        earned = float(archive.get("earned_hours") or 0)
        if credit > 0:
            return earned + 1e-6 >= credit
        return float(archive.get("progress_percent") or 0) >= 99.9

    def course_is_finished(self, row: dict[str, Any], *, year: str | int | None = None) -> bool:
        if year is not None:
            archive = self.find_archive_for_course(
                year, row.get("id") or "", row.get("courseName") or "",
            )
            if archive is not None:
                return self.archive_is_finished(archive)

        progress = float(row.get("progress_percent") or 0)
        if progress >= 100:
            return True
        course_id = str(row.get("id") or "")
        if not course_id:
            return False
        try:
            hours = self.list_course_hours(course_id)
        except Exception:
            return False
        if not hours:
            return progress >= 100
        return all(h.get("status") == "completed" for h in hours)

    def needs_exam(self, row: dict[str, Any], *, year: str | int | None = None) -> bool:
        exam_id = str(row.get("examId") or "")
        if not exam_id:
            return False
        progress = float(row.get("progress_percent") or 0)
        return progress >= 100 or self.course_is_finished(row, year=year)

    def annual_completion(self, year: str | int) -> dict[str, Any]:
        from .certificate import CertificateService

        cert = CertificateService(self.client).get_year_certificate(year)
        if not cert:
            return {"publicNum": 0, "required_hours": 31}
        return {
            "publicNum": float(cert.get("earned_hours") or 0),
            "required_hours": float(cert.get("required_hours") or 31),
        }

    def list_course_hours(self, course_id: str | int) -> list[dict[str, Any]]:
        html = self.get_preview_html(course_id)
        hours: list[dict[str, Any]] = []
        seen: set[str] = set()
        # 状态取自紧邻课节链接的 <div class="chapter-item STATUS"> 包裹层；
        # 旧实现向前扫 400 字符会误取上一课节的 completed，导致“学习中”被判为已完成。
        pattern = re.compile(
            rf'class="chapter-item([^"]*)"[^>]*>\s*<a[^>]*'
            rf'href="/home/User/study/course_id/{course_id}/id/(\d+)\.html"[^>]*>([^<]+)</a>',
            re.S,
        )
        for m in pattern.finditer(html):
            status_raw = m.group(1)
            hour_id = m.group(2)
            if hour_id in seen:
                continue
            seen.add(hour_id)
            title = re.sub(r"\s+", " ", m.group(3)).strip()
            if "completed" in status_raw:
                status = "completed"
            elif "learning" in status_raw:
                status = "learning"
            else:
                status = "uncompleted"
            hours.append({
                "hour_id": hour_id,
                "title": title,
                "course_id": str(course_id),
                "status": status,
                "path": f"/home/User/study/course_id/{course_id}/id/{hour_id}.html",
            })
        return hours

    def _find_exam_id(self, course_id: str | int) -> str:
        html = self.get_preview_html(course_id)
        m = re.search(r"/home/User/exam/id/(\d+)", html)
        return m.group(1) if m else ""

    def _iter_paginated_pages(
        self,
        base_path: str,
        *,
        referer: str,
        max_pages: int = 100,
    ):
        """站点列表页统一用 ?page=N 翻页；空页或重复 ID 时停止。"""
        seen_ids: set[str] = set()
        for page in range(1, max_pages + 1):
            path = base_path if page == 1 else f"{base_path}?page={page}"
            text = self.client.get_text(path, referer=referer)
            page_ids = set(re.findall(r"coursePreview/course_id/(\d+)", text))
            if not page_ids:
                break
            new_ids = page_ids - seen_ids
            if not new_ids:
                break
            seen_ids |= page_ids
            yield text

    def _parse_choose_courses(self, text: str) -> list[dict[str, Any]]:
        courses: list[dict[str, Any]] = []
        for m in re.finditer(r"coursePreview/course_id/(\d+)", text):
            cid = m.group(1)
            if any(c["course_id"] == cid for c in courses):
                continue
            chunk = text[m.start() : m.start() + 1500]
            title_m = re.search(r"<h3[^>]*>([^<]+)</h3>", chunk)
            price_m = re.search(r"price-sale[^>]*>([^<]+)<", chunk) or re.search(r"(免费)", chunk)
            courses.append({
                "course_id": cid,
                "title": title_m.group(1).strip() if title_m else "",
                "price": price_m.group(1).strip() if price_m else "",
                "preview_path": f"/home/User/coursePreview/course_id/{cid}.html",
            })
        return courses

    def _parse_course_cards(self, text: str) -> list[CourseCard]:
        cards: list[CourseCard] = []
        for m in re.finditer(r"coursePreview/course_id/(\d+)", text):
            cid = m.group(1)
            if any(c.course_id == cid for c in cards):
                continue
            chunk = text[max(0, m.start() - 400) : m.start() + 1200]
            title_m = re.search(r'<p class="tt">([^<]+)</p>', chunk)
            if not title_m:
                title_m = re.search(r'class="course-title"[^>]*>([^<]+)', chunk)
            if not title_m:
                title_m = re.search(r"<h3[^>]*>([^<]+)</h3>", chunk)
            prog_m = re.search(r"width:\s*([\d.]+)%", chunk)
            action = "学习"
            if "购买课程" in chunk:
                action = "购买课程"
            cards.append(CourseCard(
                course_id=cid,
                title=title_m.group(1).strip() if title_m else "",
                progress_percent=float(prog_m.group(1)) if prog_m else 0.0,
                action=action,
                preview_path=f"/home/User/coursePreview/course_id/{cid}.html",
            ))
        return cards

    def _abs_url(self, url: str) -> str:
        if not url:
            return ""
        if url.startswith("http"):
            return url
        return urljoin(self.client.base_url + "/", url.lstrip("/"))
