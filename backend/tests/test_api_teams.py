"""Tests for team endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_teams(client: AsyncClient, test_team):
    """Test listing teams."""
    response = await client.get("/api/v1/teams")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_team(client: AsyncClient, test_team):
    """Test getting team details."""
    response = await client.get(f"/api/v1/teams/{test_team.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_team.id
    assert data["name"] == test_team.name


@pytest.mark.asyncio
async def test_get_team_not_found(client: AsyncClient):
    """Test getting non-existent team."""
    response = await client.get("/api/v1/teams/99999")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_team_roster(client: AsyncClient, test_team, test_player):
    """Test getting team roster."""
    response = await client.get(
        f"/api/v1/teams/{test_team.id}/roster",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "team" in data
    assert "players" in data
    assert isinstance(data["players"], list)


@pytest.mark.asyncio
async def test_get_team_stats(client: AsyncClient, test_team, test_player_stats):
    """Test getting team statistics."""
    response = await client.get(
        f"/api/v1/teams/{test_team.id}/stats",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["team_id"] == test_team.id
    assert "wins" in data
    assert "losses" in data
