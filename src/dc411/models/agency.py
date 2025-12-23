"""Agency Pydantic models."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Agency(BaseModel):
    """DC Government Agency schema."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    acronym: str | None = None
    description: str | None = None
    jurisdiction_areas: list[str] = []
    website: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    hours: str | None = None
    service_request_types: list[str] = []
    parent_agency_id: str | None = None
    last_verified: datetime | None = None
    source_url: str | None = None


class AgencyResponse(Agency):
    """Agency response with additional metadata."""

    created_at: datetime | None = None
    updated_at: datetime | None = None


class AgencyListResponse(BaseModel):
    """Response for listing agencies."""

    agencies: list[AgencyResponse]
    total: int

