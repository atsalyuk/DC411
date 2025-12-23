#!/usr/bin/env python3
"""Seed the database with DC agency data."""

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

# Load settings
from dc411.config import get_settings

settings = get_settings()


async def seed_agencies():
    """Load agency data from JSON and insert into database."""
    # Create engine
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Load agency data
    data_path = Path(__file__).parent.parent / "data" / "seed" / "agencies.json"
    with open(data_path) as f:
        agencies = json.load(f)

    print(f"Loading {len(agencies)} agencies...")

    async with async_session() as session:
        for agency in agencies:
            # Check if agency already exists
            result = await session.execute(
                text("SELECT id FROM agencies WHERE id = :id"),
                {"id": agency["id"]},
            )
            existing = result.scalar_one_or_none()

            jurisdiction_json = json.dumps(agency.get("jurisdiction_areas", []))
            last_verified = datetime.now(timezone.utc)

            if existing:
                # Update existing agency
                await session.execute(
                    text("""
                        UPDATE agencies SET
                            name = :name,
                            acronym = :acronym,
                            description = :description,
                            jurisdiction_areas = :jurisdiction_areas,
                            website = :website,
                            phone = :phone,
                            email = :email,
                            address = :address,
                            hours = :hours,
                            parent_agency_id = :parent_agency_id,
                            source_url = :source_url,
                            last_verified = :last_verified,
                            updated_at = NOW()
                        WHERE id = :id
                    """),
                    {
                        "id": agency["id"],
                        "name": agency["name"],
                        "acronym": agency.get("acronym"),
                        "description": agency.get("description"),
                        "jurisdiction_areas": jurisdiction_json,
                        "website": agency.get("website"),
                        "phone": agency.get("phone"),
                        "email": agency.get("email"),
                        "address": agency.get("address"),
                        "hours": agency.get("hours"),
                        "parent_agency_id": agency.get("parent_agency_id"),
                        "source_url": agency.get("source_url"),
                        "last_verified": last_verified,
                    },
                )
                print(f"  Updated: {agency['name']}")
            else:
                # Insert new agency
                await session.execute(
                    text("""
                        INSERT INTO agencies (
                            id, name, acronym, description, jurisdiction_areas,
                            website, phone, email, address, hours,
                            parent_agency_id, source_url, last_verified
                        ) VALUES (
                            :id, :name, :acronym, :description, :jurisdiction_areas,
                            :website, :phone, :email, :address, :hours,
                            :parent_agency_id, :source_url, :last_verified
                        )
                    """),
                    {
                        "id": agency["id"],
                        "name": agency["name"],
                        "acronym": agency.get("acronym"),
                        "description": agency.get("description"),
                        "jurisdiction_areas": jurisdiction_json,
                        "website": agency.get("website"),
                        "phone": agency.get("phone"),
                        "email": agency.get("email"),
                        "address": agency.get("address"),
                        "hours": agency.get("hours"),
                        "parent_agency_id": agency.get("parent_agency_id"),
                        "source_url": agency.get("source_url"),
                        "last_verified": last_verified,
                    },
                )
                print(f"  Inserted: {agency['name']}")

        await session.commit()
        print(f"\nSuccessfully seeded {len(agencies)} agencies!")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_agencies())
