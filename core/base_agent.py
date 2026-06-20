# core/base_agent.py
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    """
    Lớp trừu tượng nền tảng (Interface) cho mọi Agent trong hệ thống.
    Đảm bảo tính đồng bộ: Bất kỳ Agent nào cũng phải có tên và phải có hàm execute.
    """
    def __init__(self, agent_name: str):
        self.agent_name = agent_name

    @abstractmethod
    def execute(self, handoff_message: str) -> dict:
        """
        Hàm thực thi nghiệp vụ chính của Agent.
        
        Đầu vào: 
            handoff_message (str): Đoạn văn văn bản bàn giao bối cảnh từ lượt trước.
            
        Đầu ra:
            dict: Một Biên bản (Receipt) bắt buộc phải có cấu trúc phẳng sau:
                {
                    "decision": "HANDOFF" hoặc "COMPLETE",
                    "next_agent": "tên_agent_tiếp_theo" hoặc None,
                    "handoff_message": "đoạn văn bàn giao cho lượt sau" hoặc None,
                    "user_output": "câu trả lời cuối cùng cho user" hoặc None,
                    "trajectory": list (nhật ký hoạt động nội bộ của nhịp này)
                }
        """
        pass