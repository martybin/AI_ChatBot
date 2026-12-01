import logging
from langchain_core.messages import SystemMessage, HumanMessage
from app.llm import get_llm
from app.tools import TOOLS
from app.prompt import SYSTEM_PROMPT
from app.registry import ToolRegistry


logger = logging.getLogger(__name__)

class AIAgent:
    def __init__(self, max_iterations: int = 10, max_tool_calls: int = 20, debug: bool = False):
        self.max_iterations = max_iterations
        self.max_tool_calls = max_tool_calls
        self.debug = debug
        self.registry = ToolRegistry(TOOLS)
        self.llm = get_llm().bind_tools(self.registry.get_tools())
        self.sessions = {}

    def get_history(self, user_id: str):
        if user_id not in self.sessions:
            self.sessions[user_id] = [SystemMessage(content=SYSTEM_PROMPT)]

        return self.sessions[user_id]

    def clear_history(self, user_id: str):
        self.sessions.pop(user_id, None)

    def chat(self, message: str, user_id: str = "default") -> str:
        history = self.get_history(user_id)
        messages = list(history)
        messages.append(HumanMessage(content=message))
        total_tool_calls = 0

        for step in range(self.max_iterations):
            response = self.llm.invoke(messages)
            messages.append(response)
            if response.invalid_tool_calls:
                return "در پردازش درخواست ابزار خطایی رخ داد."

            if not response.tool_calls:
                self.sessions[user_id] = messages
                return (response.text or "پاسخ متنی دریافت نشد.")

            total_tool_calls += len(response.tool_calls)

            if total_tool_calls > self.max_tool_calls:
                return "تعداد فراخوانی ابزارها از حد مجاز عبور کرد."

            for tool_call in response.tool_calls:
                if self.debug:
                    logger.info("Step %s | Tool: %s", step + 1, tool_call["name"])

                tool_result = self.registry.execute(tool_call)
                messages.append(tool_result)

        return "Agent نتوانست در تعداد مراحل مجاز به پاسخ نهایی برسد."
