import asyncio
from langchain.agents import create_agent
from app.config import Config
from app.llm import get_llm
from app.tools import TOOLS
from app.prompt import SYSTEM_PROMPT
from app.middleware import tool_error_handler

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

        return (last_message.text or "پاسخ متنی دریافت نشد.")

    async def clear_history(self, user_id: str):
        async with self.semaphore:
            await self.checkpointer.adelete_thread(str(user_id))
