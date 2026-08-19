"""
Chat Routes — /api/chat
RAG-powered Q&A with competitor data.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.dependencies.auth import get_current_active_user
from app.services.chat_service import chat, get_history, clear_history
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    report_id: str
    question: str


@router.post("/")
async def send_message(
    body: ChatRequest,
    current_user: dict = Depends(get_current_active_user),
):
    """
    Send a question about a specific report's competitor data.
    Returns an AI-generated answer with sources.
    """
    user_id = current_user["id"]
    result = await chat(
        user_id=user_id,
        report_id=body.report_id,
        question=body.question,
    )
    return result


@router.get("/{report_id}/history")
async def get_chat_history(
    report_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Retrieve full chat history for a report."""
    history = await get_history(user_id=current_user["id"], report_id=report_id)
    return {"report_id": report_id, "messages": history}


@router.delete("/{report_id}/history")
async def clear_chat_history(
    report_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Clear all messages in a chat session."""
    success = await clear_history(user_id=current_user["id"], report_id=report_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"message": "Chat history cleared"}
