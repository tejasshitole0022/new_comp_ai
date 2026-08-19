"""
Pydantic models for MongoDB documents.
These act as both validation schemas and response models.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from bson import ObjectId


# ─── ObjectId helper ──────────────────────────────────────────────────────────

class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError(f"Invalid ObjectId: {v}")
        return str(v)


# ─── User ─────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str
    email: str
    password: str  # plain text — hashed in auth service


class UserInDB(BaseModel):
    id: PyObjectId | None = Field(default=None, alias="_id")
    username: str
    email: str
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


class UserOut(BaseModel):
    id: str
    username: str
    email: str
    created_at: datetime


# ─── Competitor Metadata ──────────────────────────────────────────────────────

class CompetitorMetadata(BaseModel):
    id: PyObjectId | None = Field(default=None, alias="_id")
    user_id: str
    source_url: str                # the URL the user submitted
    competitor_url: str
    name: str | None = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    scrape_status: str = "pending"   # pending | success | failed
    chunk_count: int = 0

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


# ─── Report ───────────────────────────────────────────────────────────────────

class ReportCreate(BaseModel):
    user_id: str
    source_url: str
    competitors: list[str]


class ReportInDB(BaseModel):
    id: PyObjectId | None = Field(default=None, alias="_id")
    user_id: str
    source_url: str
    competitors: list[str]
    report_markdown: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "pending"    # pending | generating | done | failed

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


class ReportOut(BaseModel):
    id: str
    source_url: str
    competitors: list[str]
    report_markdown: str
    created_at: datetime
    status: str


# ─── Chat ─────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str    # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatSession(BaseModel):
    id: PyObjectId | None = Field(default=None, alias="_id")
    user_id: str
    report_id: str
    messages: list[ChatMessage] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


class ChatRequest(BaseModel):
    report_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict[str, Any]] = []
    session_id: str
