"""Knowledge graph Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class NodeType(str, Enum):
    """Types of nodes in the knowledge graph."""

    AGENCY = "agency"
    SERVICE = "service"
    DOCUMENT = "document"
    REGULATION = "regulation"
    PROCESS = "process"
    TOPIC = "topic"
    LOCATION = "location"


class EdgeType(str, Enum):
    """Types of edges in the knowledge graph."""

    # Agency relationships
    PROVIDES = "provides"  # Agency -> Service
    OVERSEES = "oversees"  # Agency -> Agency
    COORDINATES_WITH = "coordinates"  # Agency -> Agency

    # Service relationships
    REQUIRES_DOCUMENT = "requires_doc"  # Service -> Document
    GOVERNED_BY = "governed_by"  # Service -> Regulation
    PREREQUISITE = "prerequisite"  # Service -> Service
    ALTERNATIVE_TO = "alternative"  # Service -> Service

    # Topic relationships
    RELATED_TO = "related_to"  # Any -> Topic
    ANSWERS = "answers"  # Service -> Topic


class KGNode(BaseModel):
    """Knowledge graph node."""

    id: str
    node_type: NodeType
    name: str
    description: str | None = None
    properties: dict[str, Any] = Field(default_factory=dict)
    source_citations: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class KGEdge(BaseModel):
    """Knowledge graph edge."""

    id: str
    edge_type: EdgeType
    source_node_id: str
    target_node_id: str
    properties: dict[str, Any] = Field(default_factory=dict)
    source_citation: dict[str, Any] | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ServiceProperties(BaseModel):
    """Properties specific to service nodes."""

    owning_agency_id: str
    eligibility_criteria: list[str] = []
    required_documents: list[str] = []
    fees: dict[str, float] | None = None
    typical_timeline: str | None = None
    submission_channels: list[str] = []  # ["online", "in_person", "mail"]
    online_url: str | None = None


class RegulationProperties(BaseModel):
    """Properties specific to regulation nodes."""

    source: str  # "dc_code", "dcmr", "federal", "local_rule"
    citation: str  # "DC Code § 47-1803.02"
    title: str
    effective_date: datetime | None = None
    summary: str


class DocumentProperties(BaseModel):
    """Properties specific to document nodes."""

    document_type: str  # "form", "guide", "checklist", "certificate", "permit"
    url: str | None = None
    instructions: str | None = None
    related_service_ids: list[str] = []

