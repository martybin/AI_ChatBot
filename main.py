import logging
from app.agent import AIAgent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

def main():
    agent = AIAgent(max_iterations=10, max_tool_calls=20, debug=True)
    user_id = "terminal_user"
    print("Advanced AI Agent Started")
    print("/clear - Clear conversation")
    print("/exit  - Exit application")

    while True:
        try:
            message = input("\nYou: ").strip()
            if message == "exit":
                break

            if message == "clear":
                agent.clear_history(user_id)
                print("History cleared.")
                continue

            if not message:
                continue

            response = agent.chat(
                message=message,
                user_id=user_id
            )
            print("\nAI:", response)

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break

        except Exception:
            logging.exception("Agent request failed")
            print("AI: خطایی در پردازش درخواست رخ داد.")


if __name__ == "__main__":
    main()
