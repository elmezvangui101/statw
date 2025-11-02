"""Tests for stats endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_stat_leaders(client: AsyncClient, test_player_stats):
    """Test getting stat leaders."""
    response = await client.get(
        "/api/v1/stats/leaders",
        params={"stat_type": "points", "season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "leaders" in data
    assert data["stat_type"] == "points"


@pytest.mark.asyncio
async def test_get_advanced_metrics(client: AsyncClient, test_player_stats):
    """Test getting advanced metrics leaderboard."""
    response = await client.get(
        "/api/v1/stats/advanced",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "leaders" in data


@pytest.mark.asyncio
async def test_get_potential_assists_leaders(client: AsyncClient, test_player_stats):
    """Test getting potential assists leaders."""
    response = await client.get(
        "/api/v1/stats/potential-assists",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "leaders" in data


@pytest.mark.asyncio
async def test_get_play_type_efficiency(client: AsyncClient):
    """Test getting play type efficiency."""
    response = await client.get(
        "/api/v1/stats/play-types",
        params={"play_type": "isolation", "season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "leaders" in data
