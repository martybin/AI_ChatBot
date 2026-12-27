import asyncio
import logging
from pathlib import Path
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from app.agent import AIAgent
from app.config import Config
from app.vision import UnreadableImageError, extract_math_from_image

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def is_image_path(value: str) -> bool:
    path = Path(value).expanduser()
    return path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES


async def solve_image(agent: AIAgent, image_path: Path, user_id: str):
    image_bytes = image_path.read_bytes()
    extracted = await extract_math_from_image(image_bytes)
    print("\nExtracted problem:")
    print(extracted)
    response = await agent.solve_problem(
        problem=extracted,
        user_id=user_id,
        source="image"
    )
    print("\nAI:", response)


async def main():
    Config.MEMORY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSqliteSaver.from_conn_string(str(Config.MEMORY_DB_PATH)) as checkpointer:
        agent = AIAgent(checkpointer)
        user_id = "terminal:default"
        print("MathGPT Started")
        print("/clear - Clear memory")
        print("/image <path> - Solve a problem from an image")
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

                if message.startswith("/image "):
                    image_path = Path(message[7:].strip()).expanduser()
                    if not image_path.is_file():
                        print("Image file not found.")
                        continue
                    await solve_image(agent, image_path, user_id)
                    continue

                if is_image_path(message):
                    await solve_image(agent, Path(message).expanduser(), user_id)
                    continue

                response = await agent.solve_problem(
                    problem=message,
                    user_id=user_id,
                    source="text"
                )
                print("\nAI:", response)

            except UnreadableImageError:
                print("نتوانستم صورت سؤال را از روی عکس بخوانم.")

            except Exception:
                logging.exception("Agent request failed")
                print("خطایی رخ داد.")


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        print("\nGoodbye!")
