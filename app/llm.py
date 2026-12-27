from langchain_ollama import ChatOllama
from app.config import Config


def get_llm() -> ChatOllama:
    """Create the math-solving chat model."""
    return ChatOllama(
        model=Config.OLLAMA_MODEL,
        base_url=Config.OLLAMA_BASE_URL,
        temperature=Config.LLM_TEMPERATURE,
        num_ctx=Config.LLM_NUM_CTX,
        reasoning=True,
    )


def get_vision_llm() -> ChatOllama:
    """Create the vision model used only for reading math problems from images."""
    return ChatOllama(
        model=Config.OLLAMA_MODEL,
        base_url=Config.OLLAMA_BASE_URL,
        temperature=0,
        num_ctx=Config.LLM_NUM_CTX,
        reasoning=False,
    )
