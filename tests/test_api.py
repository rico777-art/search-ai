import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.database import init_db


@pytest_asyncio.fixture(autouse=True)
async def database_schema():
    await init_db()


@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_disabled_search_providers_return_status():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/search", json={"query": "test", "category": "web"})
    assert response.status_code == 200
    assert "statuses" in response.json()
    assert all(item["status"] in {"disabled", "ok", "error"} for item in response.json()["statuses"])


@pytest.mark.asyncio
async def test_invalid_category():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/search", json={"query": "test", "category": "unknown"})
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_ai_provider_disabled_message():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/chat", json={"message": "Salom", "language": "uz"})
    assert response.status_code == 200
    assert "disabled" in response.json()["response"]
