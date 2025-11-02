"""Tests for game endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_games(client: AsyncClient, test_game):
    """Test listing games."""
    response = await client.get("/api/v1/games")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_list_games_with_filters(client: AsyncClient, test_game, test_team):
    """Test listing games with filters."""
    response = await client.get(
        "/api/v1/games",
        params={
            "team_id": test_team.id,
            "season": 2025,
            "status": "completed"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data


@pytest.mark.asyncio
async def test_get_game(client: AsyncClient, test_game):
    """Test getting game details."""
    response = await client.get(f"/api/v1/games/{test_game.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert "game" in data
    assert "box_score" in data


@pytest.mark.asyncio
async def test_get_game_not_found(client: AsyncClient):
    """Test getting non-existent game."""
    response = await client.get("/api/v1/games/99999")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_live_games(client: AsyncClient):
    """Test getting live games."""
    response = await client.get("/api/v1/games/live")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
