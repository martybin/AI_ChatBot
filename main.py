import asyncio
import logging
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from app.agent import AIAgent
from app.config import Config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

async def main():
    Config.MEMORY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSqliteSaver.from_conn_string(str(Config.MEMORY_DB_PATH)) as checkpointer:
        agent = AIAgent(checkpointer)
        user_id = "terminal:default"
        print("AI Agent Started")
        print("/clear - Clear memory")
        print("/exit - Exit")

        while True:
            try:
                message = await asyncio.to_thread(input, "\nYou: ")
                message = message.strip()
                if message == "/exit":
                    break

                if message == "/clear":
                    await agent.clear_history(user_id)
                    print("Memory cleared.")
                    continue

                if not message:
                    continue

                response = await agent.achat(
                    message=message,
                    user_id=user_id
                )
                print("\nAI:", response)

            except Exception:
                logging.exception("Agent request failed")
                print("خطایی رخ داد.")


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        print("\nGoodbye!")
