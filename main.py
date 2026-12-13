from typing import Literal
from pydantic import BaseModel, Field
import json


class IntentClassification(BaseModel):
    intent: Literal["check_order", "check_stock", "return_refund", "policy_inquiry", "support_ticket", "out_of_scope"]
    order_id: str | None = Field(default=None, description="Mã đơn hàng có dạng GS-xxxx với x là số, ví dụ GS-1234. Trả về null nếu khách không cung cấp")
    phone: str | None = Field(default=None, description="Số điện thoại liên hệ của khách hàng. Trả về null nếu khách không cung cấp")


def get_order_status(order_id: str | None = None, phone: str | None = None) -> dict:
    """Tra cứu trạng thái đơn hàng của GearS theo mã đơn (GS-xxxx) hoặc số điện thoại."""
    with open("data/orders.json", "r", encoding="utf-8") as f:
        orders = json.load(f)  # Chuyển nội dung JSON thành list[dict]

    for order in orders:
        if (order_id and order["order_id"].upper() == order_id.upper()) or (
            phone and order["phone"] == phone
        ):
            return {"found": True, "order": order}

    return {"found": False, "message": "Không tìm thấy đơn hàng phù hợp."}


def check_stock(query: str) -> dict:
    """Kiểm tra tồn kho và thông tin sản phẩm theo mã sản phẩm hoặc tên."""
    with open("data/products.json", "r", encoding="utf-8") as f:
        products = json.load(f)

    q = query.lower().strip()
    matches = []
    for product in products:
        if q and (q == product["id"].lower() or q in product["name"].lower()):
            matches.append(product)

    if matches:
        return {"found": True, "stock": matches}

    return {"found": False, "message": "Không tìm thấy sản phẩm phù hợp trong kho."}