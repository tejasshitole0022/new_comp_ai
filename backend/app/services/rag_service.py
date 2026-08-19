"""
RAG Service
────────────
Combines ChromaDB retriever + Groq LLM via LangChain to answer
questions about indexed competitor content.
"""

from langchain.chains import RetrievalQA
from langchain.schema import Document

from app.services.vector_service import get_retriever, similarity_search
from app.services.llm_service import get_default_llm
from app.prompts.templates import RAG_CHAT_PROMPT, CHAT_WITH_HISTORY_PROMPT
from app.utils.logger import get_logger

logger = get_logger(__name__)


def answer_question(
    report_id: str,
    question: str,
    chat_history: list[dict] | None = None,
    k: int = 5,
) -> dict:
    """
    Answer a question using RAG over the report's indexed content.

    Parameters
    ----------
    report_id : str
        MongoDB report ID — used as ChromaDB collection key.
    question : str
        User's question.
    chat_history : list[dict], optional
        Previous messages [{role, content}] for multi-turn conversation.
    k : int
        Number of context chunks to retrieve.

    Returns
    -------
    dict
        {answer: str, sources: list[{url, snippet}]}
    """
    logger.info("RAG query for report_id=%s: %s", report_id, question[:80])

    retriever = get_retriever(report_id, k=k)
    llm = get_default_llm()

    # Retrieve relevant chunks
    docs: list[Document] = retriever.get_relevant_documents(question)
    if not docs:
        return {
            "answer": "I couldn't find relevant information in the indexed competitor data. Try rephrasing your question.",
            "sources": [],
        }

    # Build context string
    context = "\n\n---\n\n".join(
        f"[Source: {doc.metadata.get('source', 'unknown')}]\n{doc.page_content}"
        for doc in docs
    )

    # Format prompt
    if chat_history:
        # Multi-turn: include history
        history_messages = []
        for msg in chat_history[-6:]:  # last 3 turns
            role = msg.get("role", "human")
            content = msg.get("content", "")
            history_messages.append((role, content))

        prompt = CHAT_WITH_HISTORY_PROMPT.format_messages(
            context=context,
            chat_history=history_messages,
            question=question,
        )
    else:
        prompt = RAG_CHAT_PROMPT.format_messages(
            context=context,
            question=question,
        )

    response = llm.invoke(prompt)
    answer = response.content if hasattr(response, "content") else str(response)

    sources = [
        {
            "url": doc.metadata.get("source", ""),
            "snippet": doc.page_content[:200] + "...",
        }
        for doc in docs
    ]

    logger.info("RAG answer generated (%d chars)", len(answer))
    return {"answer": answer, "sources": sources}
