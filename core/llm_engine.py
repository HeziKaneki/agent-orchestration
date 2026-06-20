# core/llm_engine.py
import requests
import json
import re

# Cấu hình mặc định cho Ollama
OLLAMA_API_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:7b"

def call_llm(messages: list, temperature: float = 0.0) -> str:
    """
    Gửi mảng lịch sử hội thoại lên Ollama và nhận về chuỗi văn bản thô.
    temperature=0.0 để AI đưa ra quyết định nhất quán (deterministic), hạn chế ảo giác.
    """
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature
        }
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload)
        response.raise_for_status() # Bắt lỗi HTTP nếu có (như 404, 500)
        
        result = response.json()
        # Trả về nguyên văn chuỗi string AI sinh ra
        return result.get("message", {}).get("content", "")
    
    except requests.exceptions.RequestException as e:
        print(f"[LLM_ENGINE ERROR] Lỗi kết nối Ollama: {e}")
        return ""

def parse_tool_call(raw_text: str) -> dict:
    """
    Quét chuỗi văn bản AI trả về để bóc tách JSON.
    Hỗ trợ cả trường hợp có thẻ <tool_call> và trường hợp AI chỉ trả về mỗi JSON.
    """
    if not raw_text:
        return None

    # Bước 1: Dọn dẹp rác markdown nếu AI có lỡ thêm vào (ví dụ: ```json ... ```)
    text_clean = raw_text.strip()
    if text_clean.startswith("```json"):
        text_clean = text_clean[7:]
    elif text_clean.startswith("```"):
        text_clean = text_clean[3:]
    if text_clean.endswith("```"):
        text_clean = text_clean[:-3]
    
    text_clean = text_clean.strip()

    # Bước 2: Tìm thẻ <tool_call> (Kế hoạch A)
    match = re.search(r'<tool_call>(.*?)</tool_call>', text_clean, re.DOTALL)
    
    if match:
        json_string = match.group(1).strip()
    else:
        # Kế hoạch B: Giả định toàn bộ chuỗi văn bản sạch chính là JSON
        json_string = text_clean
        
    # Bước 3: Ép kiểu thành Dictionary
    try:
        tool_data = json.loads(json_string)
        return tool_data
    except json.JSONDecodeError as e:
        print(f"[LLM_ENGINE ERROR] Lỗi phân tích JSON: {e}")
        print(f"Chuỗi gây lỗi:\n{json_string}")
        return None

# --- Khối code kiểm thử độc lập ---
if __name__ == "__main__":
    # Test 1: Bóc tách XML thủ công
    sample_raw_text = """
    Tôi đã phân tích yêu cầu của người dùng.
    <tool_call>
    {
        "name": "handoff_to",
        "args": {
            "target_agent": "email_agent",
            "message": "Cần quét hòm thư"
        }
    }
    </tool_call>
    """
    print("--- Test hàm parse_tool_call ---")
    parsed_dict = parse_tool_call(sample_raw_text)
    print(parsed_dict)
    
    # Test 2: Gọi Ollama thực tế với Prompt Kỷ luật thép
    print("\n--- Test hàm call_llm ---")
    test_messages = [
        {
            "role": "system", 
            "content": """Bạn là một cỗ máy xử lý tự động, KHÔNG PHẢI là trợ lý trò chuyện. 
Tuyệt đối KHÔNG chào hỏi, KHÔNG giải thích, KHÔNG thêm bất kỳ văn bản nào khác.
Bạn BẮT BUỘC phải trả về định dạng sau:
<tool_call>
{"name": "<tên_công_cụ>"}
</tool_call>"""
        },
        {
            "role": "user", 
            "content": "người dùng yêu cầu quét hòm thư, gọi công cụ scan_email_inbox"
        }
    ]
    ai_reply = call_llm(test_messages)
    print(f"AI trả về:\n{ai_reply}")
    print(f"Bóc tách được: {parse_tool_call(ai_reply)}")