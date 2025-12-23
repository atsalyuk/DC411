"""Source document Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    """Types of source documents."""

    DC_GOV_PAGE = "dc_gov_page"
    DC_CODE = "dc_code"
    DCMR = "dcmr"
    FORM_PDF = "form_pdf"
    GUIDE_PDF = "guide_pdf"
    SERVICE_311 = "service_311"
    MANUAL_ENTRY = "manual_entry"


class DocumentChunk(BaseModel):
    """Document chunk with embedding for RAG."""

    id: str
    source_document_id: str
    chunk_index: int
    text: str
    embedding: list[float] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SourceDocument(BaseModel):
    """Source document for RAG."""

    id: str
    source_type: SourceType
    url: str | None = None
    title: str
    content_text: str | None = None
    content_hash: str | None = None
    chunks: list[DocumentChunk] = []
    crawled_at: datetime | None = None
    last_verified: datetime | None = None
    is_authoritative: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)

