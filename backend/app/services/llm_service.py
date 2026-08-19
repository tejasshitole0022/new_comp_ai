"""
LLM Service — Groq (configurable / swappable)
───────────────────────────────────────────────
The rest of the application only calls `get_llm()`.
To swap providers, change LLM_PROVIDER in .env — no business logic changes needed.

Supported providers:
  groq      → Groq API (default)
  openai    → OpenAI GPT models
  anthropic → Claude via Anthropic
  bedrock   → Amazon Nova / Claude via Bedrock
  gemini    → Google Gemini
"""

from functools import lru_cache
from app.config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_llm(provider: str = "groq", temperature: float = 0.2):
    """
    Factory function — returns an LLM instance for the requested provider.
    All returned objects implement the LangChain BaseChatModel interface.
    """
    provider = provider.lower()
    logger.info("Initialising LLM provider: %s", provider)

    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            api_key=settings.groq_api_key,
            model_name=settings.groq_model,
            temperature=temperature,
        )

    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        import os
        return ChatOpenAI(
            openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
            model_name=os.environ.get("OPENAI_MODEL", "gpt-4o"),
            temperature=temperature,
        )

    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        import os
        return ChatAnthropic(
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
            model=os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"),
            temperature=temperature,
        )

    elif provider == "bedrock":
        from langchain_aws import ChatBedrock
        import os
        return ChatBedrock(
            model_id=os.environ.get("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0"),
            region_name=os.environ.get("AWS_REGION", "us-east-1"),
            model_kwargs={"temperature": temperature},
        )

    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        import os
        return ChatGoogleGenerativeAI(
            model=os.environ.get("GEMINI_MODEL", "gemini-1.5-pro"),
            google_api_key=os.environ.get("GOOGLE_API_KEY", ""),
            temperature=temperature,
        )

    else:
        raise ValueError(f"Unknown LLM provider: {provider}. Choose from: groq, openai, anthropic, bedrock, gemini")


@lru_cache()
def get_default_llm():
    """Cached default LLM (Groq). Used by RAG and report services."""
    return get_llm(provider="groq")
