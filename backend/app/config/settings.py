"""
Application configuration — reads from .env via pydantic-settings.
All services import from here so swapping a value is a one-line change.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    app_name: str = "CompAI Analyzer"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "changeme"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "compai_analyzer"

    # Groq
    groq_api_key: str = ""
    groq_model: str = "llama3-8b-8192"

    # SerpAPI
    serpapi_key: str = ""

    # ChromaDB
    chroma_persist_dir: str = "./chroma_store"

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"

    # JWT
    jwt_secret_key: str = "changeme-jwt-secret"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # CORS
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Cached singleton — call get_settings() anywhere in the app."""
    return Settings()


settings = get_settings()
