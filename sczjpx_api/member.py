from __future__ import annotations

import re
from typing import Any

from .client import HttpClient
from .responses import ApiResponse, parse_code_response


class MemberService:
    def __init__(self, client: HttpClient) -> None:
        self.client = client

    def get_profile(self) -> dict[str, Any]:
        if self.client.user_profile:
            return dict(self.client.user_profile)
        text = self.client.get_text("/home/User/info.html", referer="/home/User/index.html")
        profile: dict[str, Any] = {"user_id": self.client.export_cookies().get("user_id")}
        for field in ("realname", "mobile", "company_name"):
            m = re.search(rf'name="{field}"[^>]*value="([^"]*)"', text)
            if m:
                profile[field] = m.group(1)
        return profile

    def list_orders(self, *, page: int = 1, status: str = "") -> ApiResponse:
        self.client.session.headers["X-Requested-With"] = "XMLHttpRequest"
        self.client.set_referer("/home/User/order_list.html")
        payload: dict[str, Any] = {"page": page}
        if status and status != "all":
            payload["status"] = status
        data = self.client.form_post("/home/User/order_list_ajax.html", payload)
        resp = parse_code_response(data)
        if resp.ok:
            resp.data = data.get("data") or []
        return resp

    def cancel_order(self, order_id: int | str) -> ApiResponse:
        data = self.client.form_post("/home/User/cancel_order.html", {"order_id": order_id})
        return parse_code_response(data)

    def get_order(self, order_id: int | str) -> ApiResponse:
        data = self.client.form_post("/home/User/get_order.html", {"order_id": order_id})
        resp = parse_code_response(data)
        if resp.ok:
            resp.data = {
                "order_info": data.get("order_info") or {},
                "course_info": data.get("course_info") or {},
            }
        return resp
