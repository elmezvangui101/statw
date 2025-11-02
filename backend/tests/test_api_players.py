"""Tests for player endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_players(client: AsyncClient, test_player):
    """Test listing players."""
    response = await client.get("/api/v1/players")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_list_players_with_filters(client: AsyncClient, test_player):
    """Test listing players with filters."""
    response = await client.get(
        "/api/v1/players",
        params={"position": "G", "is_active": True}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data


@pytest.mark.asyncio
async def test_get_player(client: AsyncClient, test_player):
    """Test getting player details."""
    response = await client.get(f"/api/v1/players/{test_player.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_player.id
    assert data["name"] == test_player.name


@pytest.mark.asyncio
async def test_get_player_not_found(client: AsyncClient):
    """Test getting non-existent player."""
    response = await client.get("/api/v1/players/99999")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_player_stats(client: AsyncClient, test_player, test_player_stats):
    """Test getting player stats."""
    response = await client.get(
        f"/api/v1/players/{test_player.id}/stats",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["player_id"] == test_player.id
    assert "stats" in data


@pytest.mark.asyncio
async def test_get_player_game_log(client: AsyncClient, test_player, test_player_stats):
    """Test getting player game log."""
    response = await client.get(
        f"/api/v1/players/{test_player.id}/game-log",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_player_shot_chart(client: AsyncClient, test_player):
    """Test getting player shot chart."""
    response = await client.get(
        f"/api/v1/players/{test_player.id}/shot-chart",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["player_id"] == test_player.id


@pytest.mark.asyncio
async def test_get_player_trends(client: AsyncClient, test_player, test_player_stats):
    """Test getting player trends."""
    response = await client.get(
        f"/api/v1/players/{test_player.id}/trends",
        params={"games": 10}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["player_id"] == test_player.id
    assert "averages" in data


@pytest.mark.asyncio
async def test_get_player_splits(client: AsyncClient, test_player, test_player_stats):
    """Test getting player splits."""
    response = await client.get(
        f"/api/v1/players/{test_player.id}/splits",
        params={"season": 2025}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["player_id"] == test_player.id
    assert "home" in data
    assert "away" in data


@pytest.mark.asyncio
async def test_compare_players(client: AsyncClient, test_player):
    """Test comparing players."""
    response = await client.get(
        "/api/v1/players/compare",
        params={
            "player_ids": f"{test_player.id},{test_player.id}",
            "season": 2025
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "players" in data


@pytest.mark.asyncio
async def test_compare_players_invalid_count(client: AsyncClient):
    """Test comparing invalid number of players."""
    response = await client.get(
        "/api/v1/players/compare",
        params={"player_ids": "1", "season": 2025}
    )
    
    assert response.status_code == 400
