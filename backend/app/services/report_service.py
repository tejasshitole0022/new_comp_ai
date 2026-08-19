"""
Report Service
───────────────
Orchestrates the full analysis pipeline:
  1. Discover competitors
  2. Scrape content
  3. Chunk + embed + store in ChromaDB
  4. Generate Markdown report via LLM  ← now uses RAG context from ChromaDB
  5. Persist to MongoDB
"""

from datetime import datetime

from app.services.competitor_service import discover_competitors
from app.services.scraper_service import scrape_urls
from app.services.preprocessing_service import chunk_documents
from app.services.vector_service import store_documents, similarity_search
from app.services.llm_service import get_default_llm
from app.prompts.templates import REPORT_TEMPLATE
from app.database.mongodb import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _build_rag_context(report_id: str, competitor_urls: list[str]) -> str:
    """
    Build a rich, grounded context for report generation by querying ChromaDB
    with topic-specific questions for each competitor.

    Instead of blindly taking the first 2000 chars of raw scraped text (which
    leads to hallucination), we retrieve the most semantically relevant chunks
    for the key report sections: products, pricing, features, audience, and
    positioning.

    Returns a formatted context string ready to be injected into the prompt.
    """
    REPORT_TOPICS = [
        "products and services offered",
        "pricing plans and cost",
        "key features and capabilities",
        "target audience and customers",
        "unique value proposition and differentiators",
        "company overview and market positioning",
        "strengths and competitive advantages",
        "weaknesses and limitations",
    ]

    context_sections: list[str] = []

    for url in competitor_urls:
        competitor_chunks: list[str] = []

        for topic in REPORT_TOPICS:
            query = f"{url} {topic}"
            try:
                docs = similarity_search(report_id, query, k=3)
                for doc in docs:
                    # Only include chunks actually sourced from this competitor's URL
                    source = doc.metadata.get("source", "")
                    if url in source or source in url:
                        chunk_text = doc.page_content.strip()
                        if chunk_text and chunk_text not in competitor_chunks:
                            competitor_chunks.append(chunk_text)
            except Exception as exc:
                logger.warning(
                    "RAG query failed for url=%s topic=%s: %s", url, topic, exc
                )

        if competitor_chunks:
            # Cap at ~4000 chars per competitor to keep prompt manageable
            combined = "\n\n".join(competitor_chunks)
            if len(combined) > 4000:
                combined = combined[:4000] + "\n[...truncated]"
            context_sections.append(f"### Competitor: {url}\n\n{combined}")
        else:
            # Fallback: broad search without URL filtering if no source-matched chunks
            try:
                company_name = url.split("//")[-1].split("/")[0].replace("www.", "")
                docs = similarity_search(report_id, f"{company_name} overview", k=5)
                if docs:
                    fallback_text = "\n\n".join(
                        d.page_content.strip() for d in docs if d.page_content.strip()
                    )[:3000]
                    context_sections.append(
                        f"### Competitor: {url}\n\n{fallback_text}"
                    )
                else:
                    context_sections.append(
                        f"### Competitor: {url}\n\nNo scraped content available."
                    )
            except Exception as exc:
                logger.warning("Fallback RAG query failed for url=%s: %s", url, exc)
                context_sections.append(
                    f"### Competitor: {url}\n\nNo scraped content available."
                )

    return "\n\n---\n\n".join(context_sections) or "No competitor data available."


async def create_report(user_id: str, source_url: str) -> dict:
    """
    Full pipeline — discover → scrape → chunk → embed → report → save.

    Returns a dict with report_id and status.
    """
    reports = get_collection("reports")
    competitors_col = get_collection("competitor_metadata")

    # ── 1. Insert a placeholder report ────────────────────────────────────────
    placeholder = {
        "user_id": user_id,
        "source_url": source_url,
        "competitors": [],
        "report_markdown": "",
        "created_at": datetime.utcnow(),
        "status": "generating",
    }
    result = await reports.insert_one(placeholder)
    report_id = str(result.inserted_id)
    logger.info("Report created with id=%s, status=generating", report_id)

    try:
        # ── 2. Discover competitors ────────────────────────────────────────────
        logger.info("Discovering competitors for %s", source_url)
        competitor_urls = discover_competitors(source_url)
        logger.info("Found competitors: %s", competitor_urls)

        # ── 3. Scrape ──────────────────────────────────────────────────────────
        logger.info("Scraping %d competitor URLs", len(competitor_urls))
        scraped = scrape_urls(competitor_urls)

        # Save competitor metadata to MongoDB
        for item in scraped:
            await competitors_col.insert_one({
                "report_id": report_id,
                "user_id": user_id,
                "source_url": source_url,
                "competitor_url": item["url"],
                "scrape_status": item["status"],
                "scraped_at": datetime.utcnow(),
                "text_length": len(item.get("text", "")),
            })

        # ── 4. Chunk + embed + store ───────────────────────────────────────────
        docs = chunk_documents(scraped)
        stored_count = store_documents(report_id, docs)
        logger.info("Stored %d chunks in ChromaDB for report %s", stored_count, report_id)

        # ── 5. Generate report using RAG context ───────────────────────────────
        # Query ChromaDB with topic-specific queries per competitor so the LLM
        # only sees content that was actually scraped — no hallucination.
        logger.info("Building RAG context from ChromaDB for report %s", report_id)
        competitor_data = _build_rag_context(report_id, competitor_urls)

        llm = get_default_llm()
        prompt_text = REPORT_TEMPLATE.format(
            source_url=source_url,
            competitors=", ".join(competitor_urls),
            competitor_data=competitor_data,
        )

        logger.info("Generating report with LLM...")
        response = llm.invoke(prompt_text)
        report_markdown = response.content if hasattr(response, "content") else str(response)

        # ── 6. Update MongoDB ──────────────────────────────────────────────────
        await reports.update_one(
            {"_id": result.inserted_id},
            {
                "$set": {
                    "competitors": competitor_urls,
                    "report_markdown": report_markdown,
                    "status": "done",
                    "completed_at": datetime.utcnow(),
                    "chunk_count": stored_count,
                }
            },
        )
        logger.info("Report %s completed successfully", report_id)
        return {"report_id": report_id, "status": "done"}

    except Exception as exc:
        logger.error("Report %s failed: %s", report_id, exc, exc_info=True)
        await reports.update_one(
            {"_id": result.inserted_id},
            {"$set": {"status": "failed", "error": str(exc)}},
        )
        return {"report_id": report_id, "status": "failed", "error": str(exc)}


async def get_report(report_id: str) -> dict | None:
    """Fetch a report by ID from MongoDB."""
    from bson import ObjectId
    reports = get_collection("reports")
    doc = await reports.find_one({"_id": ObjectId(report_id)})
    if doc:
        doc["id"] = str(doc.pop("_id"))
    return doc


async def list_reports(user_id: str) -> list[dict]:
    """List all reports for a user."""
    reports = get_collection("reports")
    cursor = reports.find({"user_id": user_id}).sort("created_at", -1)
    results = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        results.append(doc)
    return results
