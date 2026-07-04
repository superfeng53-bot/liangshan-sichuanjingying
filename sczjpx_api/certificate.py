from __future__ import annotations

import re
from typing import Any

from .client import HttpClient


class CertificateService:
    """解析「我的证书」页，供 B 型年度完成判定。"""

    def __init__(self, client: HttpClient) -> None:
        self.client = client

    def _fetch_html(self) -> str:
        return self.client.get_text("/home/User/certificate.html", referer="/home/User/index.html")

    def list_certificates(self) -> list[dict[str, Any]]:
        return self._parse_rows(self._fetch_html())

    @staticmethod
    def _parse_rows(html: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        pattern = re.compile(
            r"<tr>\s*<td>([^<]+)</td>\s*<td>([^<]*)</td>\s*<td>([^<]*)</td>\s*"
            r"<td[^>]*><b>([\d.]+)</b></td>\s*"
            r"<td[^>]*>\s*<b>([\d.]+)</b>\s*</td>\s*"
            r"<td[^>]*>(.*?)</td>\s*</tr>",
            re.S,
        )
        for m in pattern.finditer(html):
            cat_label = m.group(1).strip()
            year_m = re.search(r"(\d{4})", cat_label)
            if not year_m:
                continue
            year = year_m.group(1)
            required = float(m.group(4))
            earned = float(m.group(5))
            action_html = m.group(6)
            is_open = 1 if "打印" in action_html else 0
            if earned >= required and required > 0:
                audit_status = 1
            elif earned > 0:
                audit_status = 0
            else:
                audit_status = -1
            rows.append({
                "year": year,
                "cat_name": cat_label,
                "org_name": m.group(2).strip(),
                "create_time": m.group(3).strip(),
                "required_hours": required,
                "earned_hours": earned,
                "auditStatus": audit_status,
                "is_open": is_open,
            })
        return rows

    def get_year_certificate(self, year: str | int) -> dict[str, Any] | None:
        year_str = str(year)
        for row in self.list_certificates():
            if row["year"] == year_str:
                return row
        return None

    def is_year_public_completed(self, year: str | int, target_hours: float) -> bool:
        row = self.get_year_certificate(year)
        if not row:
            return False
        return float(row.get("earned_hours") or 0) >= float(target_hours)

    @staticmethod
    def audit_status_label(audit_status: int) -> str:
        if audit_status == 1:
            return "已通过"
        if audit_status >= 0:
            return "已提交待审"
        return "未提交"
