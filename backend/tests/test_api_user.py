"""Tests for user endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_favorites_unauthenticated(client: AsyncClient):
    """Test getting favorites without authentication."""
    response = await client.get("/api/v1/user/favorites")
    
    assert response.status_code == 403  # No auth header


@pytest.mark.asyncio
async def test_get_favorites(client: AsyncClient, auth_headers):
    """Test getting user favorites."""
    response = await client.get(
        "/api/v1/user/favorites",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "favorites" in data


@pytest.mark.asyncio
async def test_add_favorite(client: AsyncClient, auth_headers, test_player):
    """Test adding favorite player."""
    response = await client.post(
        f"/api/v1/user/favorites/{test_player.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Player added to favorites"


@pytest.mark.asyncio
async def test_add_duplicate_favorite(client: AsyncClient, auth_headers, test_player):
    """Test adding duplicate favorite."""
    # Add first time
    await client.post(
        f"/api/v1/user/favorites/{test_player.id}",
        headers=auth_headers
    )
    
    # Add second time
    response = await client.post(
        f"/api/v1/user/favorites/{test_player.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_remove_favorite(client: AsyncClient, auth_headers, test_player):
    """Test removing favorite player."""
    # First add
    await client.post(
        f"/api/v1/user/favorites/{test_player.id}",
        headers=auth_headers
    )
    
    # Then remove
    response = await client.delete(
        f"/api/v1/user/favorites/{test_player.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_comparison_history(client: AsyncClient, auth_headers):
    """Test getting comparison history."""
    response = await client.get(
        "/api/v1/user/comparison-history",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "comparisons" in data


@pytest.mark.asyncio
async def test_save_comparison(client: AsyncClient, auth_headers):
    """Test saving comparison to history."""
    response = await client.post(
        "/api/v1/user/comparison-history",
        headers=auth_headers,
        params={"player_ids": [1, 2], "comparison_type": "season"}
    )
    
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_alerts(client: AsyncClient, auth_headers):
    """Test getting user alerts."""
    response = await client.get(
        "/api/v1/user/alerts",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "alerts" in data


@pytest.mark.asyncio
async def test_create_alert(client: AsyncClient, auth_headers, test_player):
    """Test creating custom alert."""
    response = await client.post(
        "/api/v1/user/alerts",
        headers=auth_headers,
        params={
            "player_id": test_player.id,
            "alert_type": "performance",
            "stat_type": "points",
            "threshold_value": 25.0
        }
    )
    
    assert response.status_code == 200
