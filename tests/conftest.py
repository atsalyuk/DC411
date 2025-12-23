"""Pytest configuration and fixtures."""

import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Test database URL (use a separate test database)
TEST_DATABASE_URL = "postgresql+asyncpg://dc411:dc411_dev_password@localhost:5432/dc411_test"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session
        await session.rollback()

    await engine.dispose()


@pytest.fixture
def sample_agency_data():
    """Sample agency data for testing."""
    return {
        "id": "test-agency",
        "name": "Test Agency",
        "acronym": "TA",
        "description": "A test agency for unit tests",
        "jurisdiction_areas": ["testing", "quality_assurance"],
        "website": "https://test.dc.gov",
        "phone": "(202) 555-1234",
        "email": "test@dc.gov",
        "address": "123 Test Street NW, Washington, DC 20001",
        "hours": "Monday-Friday 9:00 AM - 5:00 PM",
    }


@pytest.fixture
def sample_chat_request():
    """Sample chat request for testing."""
    return {
        "message": "How do I get a business license in DC?",
        "conversation_id": None,
    }

