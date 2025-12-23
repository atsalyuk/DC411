"""Agency lookup and search operations."""

import logging
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from dc411.db.models import Agency
from dc411.models.agency import AgencyResponse

logger = logging.getLogger(__name__)


class AgencyLookup:
    """Service for looking up DC agencies."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, agency_id: str) -> AgencyResponse | None:
        """Get agency by ID."""
        result = await self.db.execute(
            select(Agency).where(Agency.id == agency_id)
        )
        agency = result.scalar_one_or_none()
        return AgencyResponse.model_validate(agency) if agency else None

    async def get_by_acronym(self, acronym: str) -> AgencyResponse | None:
        """Get agency by acronym (e.g., 'DMV', 'DCRA')."""
        result = await self.db.execute(
            select(Agency).where(Agency.acronym.ilike(acronym))
        )
        agency = result.scalar_one_or_none()
        return AgencyResponse.model_validate(agency) if agency else None

    async def search(
        self,
        query: str,
        limit: int = 10,
    ) -> list[AgencyResponse]:
        """Search agencies by name, acronym, or description."""
        pattern = f"%{query}%"
        
        result = await self.db.execute(
            select(Agency)
            .where(
                or_(
                    Agency.name.ilike(pattern),
                    Agency.acronym.ilike(pattern),
                    Agency.description.ilike(pattern),
                )
            )
            .limit(limit)
        )
        agencies = result.scalars().all()
        return [AgencyResponse.model_validate(a) for a in agencies]

    async def search_by_jurisdiction(
        self,
        topic: str,
        limit: int = 5,
    ) -> list[AgencyResponse]:
        """Find agencies by jurisdiction area."""
        # Search in jurisdiction_areas JSONB field
        result = await self.db.execute(
            select(Agency)
            .where(Agency.jurisdiction_areas.cast(str).ilike(f"%{topic}%"))
            .limit(limit)
        )
        agencies = result.scalars().all()
        return [AgencyResponse.model_validate(a) for a in agencies]

    async def get_all(self, limit: int = 100) -> list[AgencyResponse]:
        """Get all agencies."""
        result = await self.db.execute(
            select(Agency).order_by(Agency.name).limit(limit)
        )
        agencies = result.scalars().all()
        return [AgencyResponse.model_validate(a) for a in agencies]

