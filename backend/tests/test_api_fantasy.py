"""Tests for fantasy endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_fantasy_rankings(client: AsyncClient, test_player_stats):
    """Test getting fantasy rankings."""
    response = await client.get(
        "/api/v1/fantasy/rankings",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "rankings" in data


@pytest.mark.asyncio
async def test_get_player_projections(client: AsyncClient, test_player, test_player_stats):
    """Test getting player projections."""
    response = await client.get(
        f"/api/v1/fantasy/projections/{test_player.id}",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["player_id"] == test_player.id


@pytest.mark.asyncio
async def test_get_matchup_analysis(client: AsyncClient):
    """Test getting matchup analysis."""
    response = await client.get(
        "/api/v1/fantasy/matchups",
        params={"date_from": "2025-06-01", "date_to": "2025-06-07"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "matchups" in data


@pytest.mark.asyncio
async def test_analyze_trade(client: AsyncClient, auth_headers):
    """Test trade analyzer."""
    response = await client.post(
        "/api/v1/fantasy/trade-analyzer",
        headers=auth_headers,
        json={
            "team_a_players": [1, 2],
            "team_b_players": [3, 4],
            "scoring_format": "standard"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "winner" in data


@pytest.mark.asyncio
async def test_analyze_trade_unauthenticated(client: AsyncClient):
    """Test trade analyzer without authentication."""
    response = await client.post(
        "/api/v1/fantasy/trade-analyzer",
        json={
            "team_a_players": [1, 2],
            "team_b_players": [3, 4]
        }
    )
    
    assert response.status_code == 403
