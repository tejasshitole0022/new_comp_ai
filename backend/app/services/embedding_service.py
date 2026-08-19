"""
Embedding Service
─────────────────
Wraps Sentence Transformers (all-MiniLM-L6-v2) as a LangChain Embeddings
interface so it can be swapped for OpenAI, Cohere, or Bedrock embeddings
without changing the vector service.
"""

from functools import lru_cache
from langchain.embeddings.base import Embeddings
from sentence_transformers import SentenceTransformer

from app.config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SentenceTransformerEmbeddings(Embeddings):
    """
    LangChain-compatible wrapper around SentenceTransformers.
    Swap the model name in .env → EMBEDDING_MODEL to change the model.
    """

    def __init__(self, model_name: str):
        logger.info("Loading embedding model: %s", model_name)
        self._model = SentenceTransformer(model_name)
        logger.info("Embedding model loaded")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        embeddings = self._model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        return embeddings.tolist()

    def embed_query(self, text: str) -> list[float]:
        embedding = self._model.encode([text], show_progress_bar=False, convert_to_numpy=True)
        return embedding[0].tolist()


@lru_cache()
def get_embeddings() -> SentenceTransformerEmbeddings:
    """
    Cached singleton.
    The model is loaded once and reused across requests.
    """
    return SentenceTransformerEmbeddings(settings.embedding_model)
