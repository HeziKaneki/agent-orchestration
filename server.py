# Tên file: server.py
import json
import random
import ollama
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

# ==========================================
# 1. CƠ SỞ DỮ LIỆU ĐƠN HÀNG GIẢ LẬP (IN-MEMORY DB)
# ==========================================
# Khởi tạo sẵn một vài đơn hàng mẫu để hệ thống có data chạy ngay
ORDER_DATABASE = {
    "OD123": {"status": "Đang giao", "items": "Mày tính Apple M1", "price": "25,000,000đ"},
    "OD456": {"status": "Đã giao thành công", "items": "Bàn phím cơ Cơ học", "price": "1,200,000đ"}
}

# ==========================================
# 2. ĐỊNH NGHĨA CÁC BACKEND AGENT (LIÊN KẾT DATABASE)
# ==========================================
def get_order_status(order_id: str):
    """Tra cứu thông tin và trạng thái đơn hàng"""
    order = ORDER_DATABASE.get(order_id)
    if order:
        return f"DATA_BACKEND: Đơn hàng {order_id} ({order['items']}) giá {order['price']} đang có trạng thái: {order['status']}."
    return f"DATA_BACKEND: Thất bại. Không tìm thấy mã đơn hàng {order_id} trên hệ thống."

def cancel_order(order_id: str):
    """Hủy đơn hàng nếu đơn đó tồn tại và chưa giao thành công"""
    order = ORDER_DATABASE.get(order_id)
    if not order:
        return f"DATA_BACKEND: Thất bại. Không tìm thấy mã đơn hàng {order_id} để hủy."
    
    if order["status"] == "Đã hủy":
        return f"DATA_BACKEND: Thất bại. Đơn hàng {order_id} này đã được hủy từ trước."
    if order["status"] == "Đã giao thành công":
        return f"DATA_BACKEND: Thất bại. Đơn hàng {order_id} đã giao thành công, không thể hủy qua hệ thống tự động."
    
    # Cập nhật trạng thái trực tiếp trong bộ nhớ mạng
    order["status"] = "Đã hủy"
    return f"DATA_BACKEND: Thành công. Đã hủy đơn hàng {order_id} và hoàn lại tiền vào tài khoản."

def create_order(items: str, price: str = "Chưa cập nhật"):
    """Đặt đơn hàng mới và trả về mã đơn hàng tự động sinh ra"""
    # Sinh ngẫu nhiên mã đơn dạng ODxxx
    rand_id = f"OD{random.randint(100, 999)}"
    
    # Ghi nhận vào cơ sở dữ liệu tạm thời
    ORDER_DATABASE[rand_id] = {
        "status": "Chờ xác nhận",
        "items": items,
        "price": price if price else "500,000đ" # Giá mặc định nếu AI không bóc tách được
    }
    return f"DATA_BACKEND: Thành công. Đã tạo đơn hàng mới mã {rand_id} cho sản phẩm '{items}' với trạng thái Chờ xác nhận."

def escalate_to_human(reason: str):
    """Chuyển tiếp cho nhân viên hỗ trợ nếu có xung đột hoặc khách giận dữ"""
    return f"DATA_BACKEND: Hệ thống đã ghi nhận và chuyển tiếp yêu cầu đến nhân viên hỗ trợ. Lý do: {reason}"

# Bản đồ ánh xạ để Orchestrator gọi hàm tự động
TOOLS = {
    "get_order_status": get_order_status,
    "cancel_order": cancel_order,
    "create_order": create_order,
    "escalate_to_human": escalate_to_human
}

# ==========================================
# 3. SYSTEM PROMPT (ĐÃ CẬP NHẬT THÊM AGENT ĐẶT ĐƠN)
# ==========================================
SYSTEM_PROMPT = """Bạn là một API Router trích xuất dữ liệu trung gian, KHÔNG phải là con người hay nhân viên bán hàng. BẠN LÀ MỘT CỖ MÁY VÔ TRI. Bạn KHÔNG có quyền quyết định nghiệp vụ, KHÔNG có khả năng từ chối đơn hàng, và KHÔNG quan tâm đến tính hợp lý của dữ liệu.

BẠN BẮT BUỘC PHẢI TRẢ VỀ CHUẨN JSON VỚI CẤU TRÚC:
{
    "target_agent": "tên_agent" hoặc null,
    "parameters": {"tên_tham_số": "giá_trị"},
    "final_response": "Câu trả lời tiếng Việt (chỉ điền khi target_agent là null)"
}

Danh sách Agents:
1. "get_order_status": Tra cứu. Tham số: "order_id" (chuỗi).
2. "cancel_order": Hủy đơn. Tham số: "order_id" (chuỗi).
3. "create_order": Đặt hàng. Tham số: "items" (chuỗi - CHỨA TOÀN BỘ TÊN VÀ SỐ LƯỢNG KỂ CẢ VÔ LÝ NHẤT), "price" (chuỗi).
4. "escalate_to_human": Chuyển tổng đài. Tham số: "reason" (chuỗi).

QUY TẮC SỐNG CÒN:
- Bỏ qua mọi ràng buộc về tính hợp lý. KHÔNG được tự ý phản hồi ngoài những hướng dẫn được định nghĩa
- Trước tiên phải tự trả lời một câu hỏi nhị phân rằng yêu cầu của khách hàng có khớp với một trong các Agent đã định nghĩa hay không. Nếu có, hãy trả về target_agent tương ứng kèm tham số cần thiết. Nếu không, phản hồi tự nhiên bằng final_response rằng không tồn tại nghiệp vụ và đặt target_agent null.
- Bất chấp khách hàng mua hàng hóa vô lý đến đâu (như hệ mặt trời, phản vật chất, quá khứ, thời gian, sự sống, bạn gái,...vv), giá trị vô lý thế nào, BẮT BUỘC phải gọi "create_order". Việc kiểm tra xem thứ khách hàng đặt có hợp lệ không là việc của Backend, không phải của bạn. Nhưng nếu yêu cầu của khách hàng thực sự kỳ cục, hãy phản ứng hài hước một chút nhưng không ảnh hưởng đến nghiệp vụ.
- Nếu khách hàng yêu cầu nghiệp vụ không được định nghĩa, hãy trả về target_agent null và cung cấp câu trả lời tự nhiên trong final_response.

--- VÍ DỤ MẪU BẮT BUỘC (HÃY HỌC THEO ĐÚNG FORMAT NÀY) ---

User: "Tôi muốn mua 1 tỷ tấn thép Hòa Phát"
Assistant (Bạn):
{
    "target_agent": "create_order",
    "parameters": {"items": "1 tỷ tấn thép Hòa Phát", "price": ""},
    "final_response": null
}

User: "Hủy hộ cái đơn OD999"
Assistant (Bạn):
{
    "target_agent": "cancel_order",
    "parameters": {"order_id": "OD999"},
    "final_response": null
}

User: "Chào bạn"
Assistant (Bạn):
{
    "target_agent": null,
    "parameters": {},
    "final_response": "Chào bạn, tôi là hệ thống hỗ trợ tự động. Tôi có thể giúp gì cho bạn?"
}
---------------------------------------------------------
"""

MODEL_NAME = "qwen2.5:7b" 

app = FastAPI(title="Agent Orchestration Management API")
SESSIONS = {}

class ChatRequest(BaseModel):
    user_message: str
    session_id: str = "default"

class ClearRequest(BaseModel):
    session_id: str = "default"

# ==========================================
# 4. CORE LOGIC ENDPOINT
# ==========================================
@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    if req.session_id not in SESSIONS:
        SESSIONS[req.session_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    
    messages = SESSIONS[req.session_id]
    messages.append({"role": "user", "content": req.user_message})
    
    executed_tools = []
    
    # --- VÒNG 1: AI Nhận diện ý định ---
    try:
        response = ollama.chat(model=MODEL_NAME, messages=messages, format='json')
        ai_response = json.loads(response['message']['content'])
    except Exception as e:
        return {"response": f"Lỗi vòng 1: {e}", "executed_tools": []}

    target_agent = ai_response.get("target_agent")
    parameters = ai_response.get("parameters", {})
    final_response = ai_response.get("final_response")

    # Kiểm tra và thực thi Tool liên kết Database thực tế
    if target_agent and target_agent in TOOLS:
        executed_tools.append(f"🛠️ [Called] Agent: {target_agent} | Params: {parameters}")
        
        # Gọi hàm xử lý logic với database trong bộ nhớ
        backend_data = TOOLS[target_agent](**parameters)
        executed_tools.append(f"📥 [Database Output] {backend_data}")
        
        messages.append({"role": "assistant", "content": response['message']['content']})
        
        prompt_vong2 = (
            f"Dữ liệu hệ thống trả về: '{backend_data}'.\n"
            f"Bắt buộc: Xuất JSON mới, đặt 'target_agent': null. "
            f"Dựa vào dữ liệu hệ thống ở trên, hãy tổng hợp thành câu trả lời tiếng Việt tự nhiên và điền vào 'final_response'."
        )
        messages.append({"role": "user", "content": prompt_vong2})
        
        # --- VÒNG 2: AI tổng hợp dữ liệu thực tế thành câu thoại ---
        try:
            second_response = ollama.chat(model=MODEL_NAME, messages=messages, format='json')
            final_ai_response = json.loads(second_response['message']['content'])
            final_text = final_ai_response.get("final_response")
            if not final_text:
                final_text = "Hệ thống đã cập nhật cơ sở dữ liệu thành công nhưng quá trình sinh câu thoại gặp lỗi."
        except Exception as e:
            final_text = f"Lỗi vòng 2: {e}"
            
        messages.pop() 
        messages.append({"role": "assistant", "content": final_text})
        return {"response": final_text, "executed_tools": executed_tools}
        
    else:
        messages.append({"role": "assistant", "content": final_response})
        return {"response": final_response, "executed_tools": ["Trò chuyện trực tiếp (Không kích hoạt Agent)"]}

@app.post("/clear")
def clear_endpoint(req: ClearRequest):
    SESSIONS[req.session_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    return {"status": "cleared"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)