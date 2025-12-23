"""Conversation and chat Pydantic models."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    """Citation for a source used in response."""

    source_id: str
    url: str
    title: str
    quote: str | None = None
    accessed_at: datetime = Field(default_factory=datetime.utcnow)


class SuggestedAction(BaseModel):
    """Suggested action for the user."""

    action_type: Literal["visit_url", "call", "email", "submit_form", "generate_artifact"]
    description: str
    target: str  # URL, phone, email, or artifact type
    requires_approval: bool = True


class Message(BaseModel):
    """Chat message."""

    id: str
    role: Literal["user", "assistant", "system"]
    content: str
    citations: list[Citation] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    """Chat request from user."""

    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    """Chat response to user."""

    conversation_id: str
    message_id: str
    answer: str
    citations: list[Citation] = []
    confidence: Literal["high", "medium", "low"] = "medium"
    suggested_actions: list[SuggestedAction] = []
    caveats: list[str] = []
    needs_human_review: bool = False

