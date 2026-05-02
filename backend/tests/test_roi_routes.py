import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


@pytest.mark.asyncio
async def test_root(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "docs" in data


@pytest.mark.asyncio
async def test_roi_missing_session_id(client: AsyncClient):
    """session_id is required — omitting it should return 422."""
    response = await client.get("/api/v1/roi")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_roi_unknown_session_returns_404(client: AsyncClient):
    """A session with no records should return 404."""
    response = await client.get("/api/v1/roi?session_id=nonexistent_session")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_roi_sessions_empty(client: AsyncClient):
    """Sessions endpoint should return empty list when no data exists."""
    response = await client.get("/api/v1/roi/sessions")
    assert response.status_code == 200
    data = response.json()
    assert "sessions" in data
    assert isinstance(data["sessions"], list)


@pytest.mark.asyncio
async def test_roi_page_size_too_large(client: AsyncClient):
    """page_size above 200 should return 422."""
    response = await client.get(
        "/api/v1/roi?session_id=test_session&page_size=999"
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_roi_invalid_page(client: AsyncClient):
    """page=0 is invalid — should return 422."""
    response = await client.get(
        "/api/v1/roi?session_id=test_session&page=0"
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_snapshot_unknown_session(client: AsyncClient):
    """Snapshot for a session with no frames should return 404."""
    response = await client.get("/api/v1/stream/unknown_session/snapshot")
    assert response.status_code == 404