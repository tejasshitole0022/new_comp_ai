"""
Chat Service
─────────────
RAG-powered chat with persistent history stored in MongoDB.
Each report has a single chat session per user.
"""

from datetime import datetime

from app.services.rag_service import answer_question
from app.database.mongodb import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def _get_or_create_session(user_id: str, report_id: str) -> dict:
    """Return existing session or create a new one."""
    sessions = get_collection("chat_sessions")
    session = await sessions.find_one({"user_id": user_id, "report_id": report_id})
    if not session:
        new_session = {
            "user_id": user_id,
            "report_id": report_id,
            "messages": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        result = await sessions.insert_one(new_session)
        new_session["_id"] = result.inserted_id
        return new_session
    return session


async def chat(user_id: str, report_id: str, question: str) -> dict:
    """
    Process a chat message and return the AI response.

    1. Load or create a session.
    2. Run RAG to get an answer.
    3. Append both messages to the session history.
    4. Return answer + sources + session_id.
    """
    sessions = get_collection("chat_sessions")

    session = await _get_or_create_session(user_id, report_id)
    session_id = str(session["_id"])
    history = session.get("messages", [])

    logger.info("Chat | session=%s | question: %s", session_id, question[:80])

    # Run RAG
    rag_result = answer_question(
        report_id=report_id,
        question=question,
        chat_history=history,
    )

    answer = rag_result["answer"]
    sources = rag_result["sources"]

    # Persist messages
    user_msg = {
        "role": "user",
        "content": question,
        "timestamp": datetime.utcnow(),
    }
    assistant_msg = {
        "role": "assistant",
        "content": answer,
        "timestamp": datetime.utcnow(),
    }

    await sessions.update_one(
        {"_id": session["_id"]},
        {
            "$push": {"messages": {"$each": [user_msg, assistant_msg]}},
            "$set": {"updated_at": datetime.utcnow()},
        },
    )

    logger.info("Chat response saved to session %s", session_id)
    return {
        "answer": answer,
        "sources": sources,
        "session_id": session_id,
    }


async def get_history(user_id: str, report_id: str) -> list[dict]:
    """Return all messages in a session."""
    session = await _get_or_create_session(user_id, report_id)
    messages = session.get("messages", [])
    # Convert datetime to ISO string for JSON serialisation
    for msg in messages:
        if isinstance(msg.get("timestamp"), datetime):
            msg["timestamp"] = msg["timestamp"].isoformat()
    return messages


async def clear_history(user_id: str, report_id: str) -> bool:
    """Wipe all messages from a session."""
    sessions = get_collection("chat_sessions")
    result = await sessions.update_one(
        {"user_id": user_id, "report_id": report_id},
        {"$set": {"messages": [], "updated_at": datetime.utcnow()}},
    )
    return result.modified_count > 0
