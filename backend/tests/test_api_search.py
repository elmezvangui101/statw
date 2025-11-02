"""Tests for search endpoint."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_search_players(client: AsyncClient, test_player):
    """Test searching for players."""
    response = await client.get(
        "/api/v1/search",
        params={"q": "Test"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "players" in data
    assert "teams" in data


@pytest.mark.asyncio
async def test_search_teams(client: AsyncClient, test_team):
    """Test searching for teams."""
    response = await client.get(
        "/api/v1/search",
        params={"q": "Storm"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "teams" in data


@pytest.mark.asyncio
async def test_search_min_length(client: AsyncClient):
    """Test search query minimum length requirement."""
    response = await client.get(
        "/api/v1/search",
        params={"q": "a"}  # Too short
    )
    
    assert response.status_code == 422  # Validation error
