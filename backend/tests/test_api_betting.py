"""Tests for betting endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_prop_performance_requires_premium(client: AsyncClient, auth_headers):
    """Test that prop performance requires premium subscription."""
    response = await client.get(
        "/api/v1/betting/props/1",
        params={"season": 2025, "stat_type": "points", "line": 20.5},
        headers=auth_headers  # Free tier user
    )
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_prop_performance_with_premium(
    client: AsyncClient,
    premium_auth_headers,
    test_player,
    test_player_stats
):
    """Test getting prop performance with premium subscription."""
    response = await client.get(
        f"/api/v1/betting/props/{test_player.id}",
        params={"season": 2025, "stat_type": "points", "line": 20.5},
        headers=premium_auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "props" in data


@pytest.mark.asyncio
async def test_get_matchup_stats_requires_premium(client: AsyncClient, auth_headers):
    """Test that matchup stats requires premium subscription."""
    response = await client.get(
        "/api/v1/betting/matchup-stats",
        params={"game_id": 1},
        headers=auth_headers
    )
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_matchup_stats_with_premium(
    client: AsyncClient,
    premium_auth_headers,
    test_game
):
    """Test getting matchup stats with premium subscription."""
    response = await client.get(
        "/api/v1/betting/matchup-stats",
        params={"game_id": test_game.id},
        headers=premium_auth_headers
    )
    
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_betting_trends_requires_premium(client: AsyncClient, auth_headers):
    """Test that betting trends requires premium subscription."""
    response = await client.get(
        "/api/v1/betting/trends",
        params={"season": 2025},
        headers=auth_headers
    )
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_betting_trends_with_premium(
    client: AsyncClient,
    premium_auth_headers
):
    """Test getting betting trends with premium subscription."""
    response = await client.get(
        "/api/v1/betting/trends",
        params={"season": 2025},
        headers=premium_auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "hot_streaks" in data
    assert "cold_streaks" in data
