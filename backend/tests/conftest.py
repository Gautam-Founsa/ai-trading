"""
Pytest configuration and fixtures for the test suite.
"""
import asyncio
import pytest
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import Base, engine


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    """Create test database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as c:
        yield c


@pytest.fixture
async def authed_client(client: AsyncClient) -> AsyncClient:
    """Client with valid authentication token."""
    # Register and login
    await client.post("/api/v1/auth/register", json={
        "email": "authed@example.com",
        "password": "SecurePass123!",
        "full_name": "Auth User",
    })
    resp = await client.post("/api/v1/auth/login", data={
        "username": "authed@example.com",
        "password": "SecurePass123!",
    })
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client
