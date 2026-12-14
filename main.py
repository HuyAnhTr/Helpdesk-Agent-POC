from typing import Literal
from pydantic import BaseModel, Field
import json
import os
from dotenv import load_dotenv
from openai import OpenAI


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


load_dotenv()

client = OpenAI(
    api_key=os.getenv("FIT_API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen-27B")

# Khai báo mô tả 2 Tool cho LLM
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Tra cứu trạng thái đơn hàng của GearS theo mã đơn (GS-xxxx) hoặc số điện thoại.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Mã đơn hàng, ví dụ GS-1001"},
                    "phone": {"type": "string", "description": "Số điện thoại đặt hàng, ví dụ 0901234567"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_stock",
            "description": "Kiểm tra tồn kho, giá và thông tin sản phẩm của GearS theo mã hoặc tên sản phẩm.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Mã sản phẩm (GS-P01) hoặc từ khóa tên sản phẩm"},
                },
                "required": ["query"],
            },
        },
    },
]

TOOL_MAP = {
    "get_order_status": get_order_status,
    "check_stock": check_stock,
}


def classify_intent(user_message: str) -> IntentClassification:
    """Phân loại ý định khách hàng theo schema Pydantic."""
    prompt = (
        "Phân loại câu hỏi khách hàng của shop GearS và trả về duy nhất JSON đúng các trường: "
        '{"intent": một trong các giá trị: ["check_order", "check_stock", "return_refund", "policy_inquiry", "support_ticket", "out_of_scope"], '
        '"order_id": string hoặc null, "phone": string hoặc null}.'
    )
    resp = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_message},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    raw = (resp.choices[0].message.content or "{}").strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    return IntentClassification.model_validate_json(raw)


def run_agent(user_message: str, max_steps: int = 5, max_repeats: int = 2) -> str:
    """Vòng lặp Agent có kiểm soát ngân sách bước và chống lặp vô tận."""
    print(f"\n=== KHÁCH HÀNG: {user_message} ===")
    intent_info = classify_intent(user_message)
    print(f"[Phân loại Intent]: {intent_info.model_dump()}")

    if intent_info.intent == "out_of_scope":
        reply = "Xin lỗi, GearS chỉ hỗ trợ các vấn đề liên quan đến đơn hàng, sản phẩm và chính sách của cửa hàng."
        print(f"[Trả lời]: {reply}")
        return reply

    messages = [
        {
            "role": "system",
            "content": (
                "Bạn là nhân viên CSKH của cửa hàng phụ kiện công nghệ GearS. "
                "Luôn dùng công cụ được cung cấp để tra cứu dữ liệu thật trước khi trả lời, "
                "không tự bịa thông tin đơn hàng hay tồn kho. Trả lời ngắn gọn, lịch sự bằng tiếng Việt."
            ),
        },
        {"role": "user", "content": user_message},
    ]
    seen: dict[str, int] = {}

    # Vòng lặp chính của Agent
    for step in range(1, max_steps + 1):
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=TOOLS,
            temperature=0,
        )
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        # Điều kiện dừng 1: Model đã có câu trả lời cuối cùng
        if not msg.tool_calls:
            final_text = msg.content or ""
            print(f"[Hoàn tất sau {step} bước]: {final_text}")
            return final_text

        # Thực thi từng Tool call và kiểm tra lặp
        for call in msg.tool_calls:
            fn_name = call.function.name
            args = json.loads(call.function.arguments or "{}")
            call_key = fn_name + json.dumps(args, sort_keys=True)
            seen[call_key] = seen.get(call_key, 0) + 1

            print(f"[Bước {step}] Gọi tool: {fn_name}({args})")

            # Điều kiện dừng 2: Phát hiện gọi lặp lại cùng 1 hành động quá ngưỡng
            if seen[call_key] > max_repeats:
                handoff = f"Phát hiện vòng lặp ({fn_name} lặp {seen[call_key]} lần) -> chuyển nhân viên hỗ trợ."
                print(f"[Dừng sớm]: {handoff}")
                return handoff

            tool_fn = TOOL_MAP.get(fn_name)
            result = tool_fn(**args) if tool_fn else {"error": f"Tool {fn_name} không tồn tại"}
            print(f"   -> Kết quả tool: {result}")

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    # Điều kiện dừng 3: Thực hiện hết số bước tối đa mà chưa có câu trả lời cuối
    exhausted = f"Đã dùng hết ngân sách {max_steps} bước mà chưa có câu trả lời cuối -> chuyển nhân viên hỗ trợ."
    print(f"[Dừng do hết ngân sách]: {exhausted}")
    return exhausted


if __name__ == "__main__":
    test_queries = [
        "Mình đặt hàng bằng số 0901234567, kiểm tra giúp mình đơn đang tới đâu rồi?",
        "Shop kiểm tra giúp mình tai nghe HyperX Cloud III Wireless và bàn phím Keychron Q1 Pro còn hàng không?",
        "Đơn GS-1002 mình đã nhận nhưng bàn phím bị kẹt nút, chính sách đổi trả bảo hành của GearS như thế nào?"
    ]
    for query in test_queries:
        run_agent(query)