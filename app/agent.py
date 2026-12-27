import asyncio
from langchain.agents import create_agent
from app.config import Config
from app.llm import get_llm
from app.tools import TOOLS
from app.prompt import SYSTEM_PROMPT
from app.middleware import tool_error_handler
from app.vision import clean_model_text


class AIAgent:
    def __init__(self, checkpointer):
        self.checkpointer = checkpointer
        self.llm = get_llm()
        self.semaphore = asyncio.Semaphore(Config.AGENT_MAX_CONCURRENT)
        self.agent = create_agent(
            model=self.llm,
            tools=TOOLS,
            system_prompt=SYSTEM_PROMPT,
            checkpointer=self.checkpointer,
            middleware=[tool_error_handler]
        )

    def get_config(self, user_id: str) -> dict:
        return {
            "configurable": {"thread_id": str(user_id)},
            "recursion_limit": Config.AGENT_RECURSION_LIMIT
        }

    def build_problem_message(
        self,
        problem: str,
        caption: str = "",
        source: str = "text"
    ) -> str:
        parts = [problem.strip()]

        caption = (caption or "").strip()
        if caption:
            parts.append(caption)

        return "\n\n".join(part for part in parts if part)

    async def achat(self, message: str, user_id: str = "default") -> str:
        config = self.get_config(user_id)
        async with self.semaphore:
            result = await self.agent.ainvoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": message
                        }
                    ]
                },
                config=config
            )
        last_message = result["messages"][-1]
        text = clean_model_text(
            last_message.text or ""
        )

        return text or "پاسخ متنی دریافت نشد."

    async def solve_problem(
        self,
        problem: str,
        user_id: str = "default",
        caption: str = "",
        source: str = "text"
    ) -> str:
        message = self.build_problem_message(
            problem=problem,
            caption=caption,
            source=source
        )
        return await self.achat(
            message=message,
            user_id=user_id
        )

    async def clear_history(self, user_id: str):
        async with self.semaphore:
            await self.checkpointer.adelete_thread(str(user_id))
