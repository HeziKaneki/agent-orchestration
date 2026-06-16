# Tên file: client.py
import gradio as gr
import requests

SERVER_URL = "http://127.0.0.1:8000"
SESSION_ID = "gradio_user_1"

def process_ui(user_input, chat_history, current_logs):
    if not user_input.strip():
        return "", chat_history, current_logs
        
    # 1. Cập nhật tin nhắn của User vào giao diện chat
    chat_history.append({"role": "user", "content": user_input})
    
    # 2. Gọi API đến Server
    try:
        res = requests.post(
            f"{SERVER_URL}/chat", 
            json={"user_message": user_input, "session_id": SESSION_ID},
            timeout=120
        )
        if res.status_code == 200:
            data = res.json()
            bot_response = data.get("response", "Lỗi dữ liệu trả về từ server.")
            # Bóc tách danh sách các tool đã gọi từ server
            tools_list = data.get("executed_tools", [])
            new_logs = "\n\n".join(tools_list)
        else:
            bot_response = f"Lỗi Server: Mã HTTP {res.status_code}"
            new_logs = "⚠️ Không thể lấy log do lỗi server."
    except Exception as e:
        bot_response = f"Mất kết nối đến Server FastAPI: {e}"
        new_logs = "❌ Mất kết nối backend."
        
    # 3. Cập nhật phản hồi của Assistant
    chat_history.append({"role": "assistant", "content": bot_response})
    
    # Cộng dồn hoặc hiển thị log mới nhất của lượt chat
    updated_logs = f"--- Lượt chat gần nhất ---\n{new_logs}\n\n{current_logs}"
    
    return "", chat_history, updated_logs

def clear_history():
    try:
        requests.post(f"{SERVER_URL}/clear", json={"session_id": SESSION_ID})
    except:
        pass
    return [], "Chưa có tiến trình nào được gọi."

with gr.Blocks(theme=gr.themes.Soft()) as demo:
    gr.Markdown("### 🤖 Giao Diện Giám Sát Điều Phối Agent Orchestration")
    
    # Thiết lập giao diện song song (Layout chia cột)
    with gr.Row():
        # Cột bên trái: Khung Chat chính
        with gr.Column(scale=2):
            gr.Markdown("#### 💬 Khung Trò Chuyện")
            chatbot = gr.Chatbot(label="Orchestrator Assistant")
            with gr.Row():
                txt_input = gr.Textbox(
                    show_label=False, 
                    placeholder="Nhập yêu cầu (VD: Kiểm tra đơn OD123)...",
                    lines=2
                )
                btn_submit = gr.Button("Gửi", variant="primary")
            btn_clear = gr.Button("Xóa Lịch Sử")

        # Cột bên phải: Hiển thị danh sách Tool đã gọi
        with gr.Column(scale=1):
            gr.Markdown("#### 🛠️ Tiến Trình Gọi Agent Phụ (Backend Logs)")
            tool_logs = gr.TextArea(
                value="Chưa có tiến trình nào được gọi.",
                label="Trạng thái thực thi của Orchestrator",
                lines=15,
                interactive=False # Khóa không cho người dùng sửa chữ trong log
            )
    
    # Cấu hình sự kiện truyền thêm trạng thái và đầu ra cho ô log
    txt_input.submit(
        process_ui, 
        inputs=[txt_input, chatbot, tool_logs], 
        outputs=[txt_input, chatbot, tool_logs]
    )
    btn_submit.click(
        process_ui, 
        inputs=[txt_input, chatbot, tool_logs], 
        outputs=[txt_input, chatbot, tool_logs]
    )
    btn_clear.click(
        clear_history, 
        outputs=[chatbot, tool_logs]
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)