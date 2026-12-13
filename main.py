from typing import Literal
from pydantic import BaseModel, Field

class IntentClassification(BaseModel):
    intent: Literal["check_order", "check_stock", "return_refund", "policy_inquiry", "support_ticket", "out_of_scope"]
    order_id: str | None = Field(default=None, description="Mã đơn hàng có dạng GS-xxxx với x là số, ví dụ GS-1234. Trả về null nếu khách không cung cấp")
    phone: str | None = Field(default=None, description="Số điện thoại liên hệ của khách hàng. Trả về null nếu khách không cung cấp")
    