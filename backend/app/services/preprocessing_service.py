"""
Preprocessing & Chunking Service
──────────────────────────────────
• Cleans raw scraped text (strip boilerplate, normalise whitespace).
• Chunks using LangChain RecursiveCharacterTextSplitter.
• Returns LangChain Document objects ready for embedding.
"""

import re
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

from app.utils.logger import get_logger

logger = get_logger(__name__)

# ─── Defaults ─────────────────────────────────────────────────────────────────
DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 150


# ─── Text cleaning ────────────────────────────────────────────────────────────

def _clean_text(text: str) -> str:
    """Remove repeated whitespace, URLs, and common boilerplate phrases."""
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove standalone URLs
    text = re.sub(r"https?://\S+", "", text)
    # Remove email addresses
    text = re.sub(r"\S+@\S+\.\S+", "", text)
    # Collapse spaces
    text = re.sub(r"[ \t]{2,}", " ", text)
    # Strip lines that are just noise (single chars, numbers only, etc.)
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if len(ln) > 3]
    return "\n".join(lines).strip()


# ─── Chunking ─────────────────────────────────────────────────────────────────

def chunk_documents(
    scraped_results: list[dict],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """
    Takes a list of scrape results (dicts with 'url' and 'text') and returns
    a flat list of LangChain Documents with metadata.

    Parameters
    ----------
    scraped_results : list[dict]
        Output from scraper_service.scrape_urls().
    chunk_size : int
        Target characters per chunk.
    chunk_overlap : int
        Overlap between adjacent chunks to preserve context.

    Returns
    -------
    list[Document]
        Each Document has page_content (chunk text) + metadata (url, chunk_index).
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_docs: list[Document] = []

    for result in scraped_results:
        url = result.get("url", "")
        raw_text = result.get("text", "")

        if not raw_text or result.get("status") == "failed":
            logger.warning("Skipping empty/failed scrape for: %s", url)
            continue

        clean = _clean_text(raw_text)
        if len(clean) < 100:
            logger.warning("Cleaned text too short for %s — skipping", url)
            continue

        chunks = splitter.split_text(clean)
        logger.info("URL %s → %d chunks (chunk_size=%d)", url, len(chunks), chunk_size)

        for idx, chunk in enumerate(chunks):
            doc = Document(
                page_content=chunk,
                metadata={
                    "source": url,
                    "chunk_index": idx,
                    "total_chunks": len(chunks),
                },
            )
            all_docs.append(doc)

    logger.info("Total documents after chunking: %d", len(all_docs))
    return all_docs
