import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Config:

    OLLAMA_BASE_URL = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    )

    OLLAMA_MODEL = os.getenv(
        "OLLAMA_MODEL",
        "qwen3.5:9b"
    )

    LLM_TEMPERATURE = float(
        os.getenv("LLM_TEMPERATURE", "0.3")
    )

    AGENT_RECURSION_LIMIT = int(
        os.getenv("AGENT_RECURSION_LIMIT", "30")
    )

    AGENT_MAX_CONCURRENT = int(
        os.getenv("AGENT_MAX_CONCURRENT", "1")
    )

    MEMORY_DB_PATH = BASE_DIR / os.getenv(
        "MEMORY_DB_PATH",
        "data/memory.db"
    )

    TELEGRAM_BOT_TOKEN = os.getenv(
        "TELEGRAM_BOT_TOKEN", ""
    ).strip()

    TELEGRAM_ALLOWED_USERS = {
        int(user_id.strip())
        for user_id in os.getenv(
            "TELEGRAM_ALLOWED_USERS", ""
        ).split(",")
        if user_id.strip()
    }

    DEBUG = os.getenv(
        "DEBUG", "false"
    ).lower() == "true"
