# core/state_manager.py
import json
import os
import datetime

WORKSPACE_STATE_PATH = "state/workspace_state.json"

def initialize_workspace(user_input: str):
    """
    Khởi tạo một chu kỳ làm việc mới.
    """
    os.makedirs(os.path.dirname(WORKSPACE_STATE_PATH), exist_ok=True)
    
    initial_state = {
        "session_id": datetime.datetime.now().strftime("%Y%m%d_%H%M%S"),
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "trigger_input": user_input,
        "history": [] 
    }
    
    with open(WORKSPACE_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(initial_state, f, indent=4, ensure_ascii=False)
    print(f"[STATE_MANAGER] Đã khởi tạo workspace mới cho trigger: '{user_input}'")

def archive_tick(agent_name: str, receipt: dict):
    """
    Nhận biên bản (receipt) và ghi đè xuống JSON theo đúng trình tự thời gian tuyến tính.
    """
    if not os.path.exists(WORKSPACE_STATE_PATH):
        initialize_workspace("Auto-triggered fallback")

    # Đọc lịch sử cũ
    with open(WORKSPACE_STATE_PATH, "r", encoding="utf-8") as f:
        current_state = json.load(f)
        
    # Đóng gói bản ghi log - SẮP XẾP KEY THEO ĐÚNG TƯ DUY TUYẾN TÍNH
    tick_log = {
        "tick_index": len(current_state["history"]) + 1,
        "agent": agent_name,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        
        # 1. Quá trình làm việc bên trong (Đưa lên trước kết quả)
        "trajectory": receipt.get("trajectory", []),
        
        # 2. Kết luận cuối cùng của nhịp (Nằm ở dưới cùng)
        "decision": receipt.get("decision"),
        "next_agent": receipt.get("next_agent"),
        "handoff_message": receipt.get("handoff_message"),
        "user_output": receipt.get("user_output")
    }
    
    # Nối vào lịch sử
    current_state["history"].append(tick_log)
    
    # Ghi file
    with open(WORKSPACE_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(current_state, f, indent=4, ensure_ascii=False)
    print(f"[STATE_MANAGER] Đã chốt sổ nhịp #{tick_log['tick_index']} cho {agent_name}")