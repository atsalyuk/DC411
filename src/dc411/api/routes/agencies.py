"""Agency API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dc411.db.models import Agency
from dc411.db.session import get_db
from dc411.models.agency import AgencyResponse, AgencyListResponse

router = APIRouter()


@router.get("", response_model=AgencyListResponse)
async def list_agencies(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """List all DC agencies."""
    result = await db.execute(
        select(Agency).offset(skip).limit(limit).order_by(Agency.name)
    )
    agencies = result.scalars().all()

    count_result = await db.execute(select(Agency))
    total = len(count_result.scalars().all())

    return AgencyListResponse(
        agencies=[AgencyResponse.model_validate(a) for a in agencies],
        total=total,
    )


@router.get("/{agency_id}", response_model=AgencyResponse)
async def get_agency(
    agency_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific agency by ID."""
    result = await db.execute(select(Agency).where(Agency.id == agency_id))
    agency = result.scalar_one_or_none()

    if not agency:
        raise HTTPException(status_code=404, detail=f"Agency '{agency_id}' not found")

    return AgencyResponse.model_validate(agency)


@router.get("/search/{query}")
async def search_agencies(
    query: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    """Search agencies by name or description."""
    # Simple ILIKE search - will be enhanced with vector search later
    search_pattern = f"%{query}%"
    result = await db.execute(
        select(Agency)
        .where(
            (Agency.name.ilike(search_pattern))
            | (Agency.acronym.ilike(search_pattern))
            | (Agency.description.ilike(search_pattern))
        )
        .limit(limit)
    )
    agencies = result.scalars().all()

    return {
        "query": query,
        "results": [AgencyResponse.model_validate(a) for a in agencies],
        "count": len(agencies),
    }

