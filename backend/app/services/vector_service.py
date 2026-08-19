"""
Vector Service — ChromaDB
──────────────────────────
Stores and retrieves document embeddings using ChromaDB.
Each report gets its own collection (keyed by report_id) so
context never leaks between analysis sessions.
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain.vectorstores import Chroma
from langchain.schema import Document

from app.config.settings import settings
from app.services.embedding_service import get_embeddings
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _get_chroma_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(
        path=settings.chroma_persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


# ─── Store ────────────────────────────────────────────────────────────────────

def store_documents(report_id: str, documents: list[Document]) -> int:
    """
    Embed and persist a list of LangChain Documents for a given report.

    Returns the number of chunks stored.
    """
    if not documents:
        logger.warning("No documents to store for report_id=%s", report_id)
        return 0

    embeddings = get_embeddings()
    collection_name = f"report_{report_id}"

    logger.info(
        "Storing %d chunks in ChromaDB collection: %s", len(documents), collection_name
    )

    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name=collection_name,
        client=_get_chroma_client(),
    )

    logger.info("Stored %d chunks successfully", len(documents))
    return len(documents)


# ─── Retrieve ─────────────────────────────────────────────────────────────────

def get_retriever(report_id: str, k: int = 5):
    """
    Returns a LangChain retriever for the given report's collection.
    k = number of chunks to retrieve per query.
    """
    collection_name = f"report_{report_id}"
    embeddings = get_embeddings()

    vectorstore = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        client=_get_chroma_client(),
    )

    return vectorstore.as_retriever(search_kwargs={"k": k})


def similarity_search(report_id: str, query: str, k: int = 5) -> list[Document]:
    """Direct similarity search — useful for debugging."""
    collection_name = f"report_{report_id}"
    embeddings = get_embeddings()

    vectorstore = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        client=_get_chroma_client(),
    )

    return vectorstore.similarity_search(query, k=k)


# ─── Delete ───────────────────────────────────────────────────────────────────

def delete_collection(report_id: str) -> None:
    """Remove all vectors for a report (e.g., on report deletion)."""
    collection_name = f"report_{report_id}"
    client = _get_chroma_client()
    try:
        client.delete_collection(collection_name)
        logger.info("Deleted ChromaDB collection: %s", collection_name)
    except Exception as exc:
        logger.warning("Failed to delete collection %s: %s", collection_name, exc)
