"""User endpoints for favorites, alerts, and comparisons."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.database import User, UserFavorite, UserAlert, ComparisonHistory
from app.schemas.common import SuccessResponse


router = APIRouter()


@router.get("/user/favorites")
async def get_user_favorites(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's favorite players.
    
    Requires authentication.
    """
    query = (
        select(UserFavorite)
        .where(UserFavorite.user_id == current_user.id)
    )
    
    result = await db.execute(query)
    favorites = list(result.scalars().all())
    
    return {
        "favorites": [
            {
                "id": f.id,
                "player_id": f.player_id,
                "created_at": f.created_at
            }
            for f in favorites
        ]
    }


@router.post("/user/favorites/{player_id}", response_model=SuccessResponse)
async def add_favorite_player(
    player_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Add player to favorites.
    
    Requires authentication.
    """
    # Check if already favorited
    query = select(UserFavorite).where(
        UserFavorite.user_id == current_user.id,
        UserFavorite.player_id == player_id
    )
    result = await db.execute(query)
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Player already in favorites"
        )
    
    # Add favorite
    favorite = UserFavorite(
        user_id=current_user.id,
        player_id=player_id
    )
    db.add(favorite)
    await db.flush()
    
    return SuccessResponse(
        message="Player added to favorites",
        data={"player_id": player_id}
    )


@router.delete("/user/favorites/{player_id}", response_model=SuccessResponse)
async def remove_favorite_player(
    player_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove player from favorites.
    
    Requires authentication.
    """
    stmt = delete(UserFavorite).where(
        UserFavorite.user_id == current_user.id,
        UserFavorite.player_id == player_id
    )
    
    result = await db.execute(stmt)
    
    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Favorite not found"
        )
    
    return SuccessResponse(
        message="Player removed from favorites",
        data={"player_id": player_id}
    )


@router.get("/user/comparison-history")
async def get_comparison_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's past player comparisons.
    
    Requires authentication.
    """
    query = (
        select(ComparisonHistory)
        .where(ComparisonHistory.user_id == current_user.id)
        .order_by(ComparisonHistory.created_at.desc())
        .limit(20)
    )
    
    result = await db.execute(query)
    history = list(result.scalars().all())
    
    return {
        "comparisons": [
            {
                "id": h.id,
                "player_ids": h.player_ids,
                "comparison_type": h.comparison_type,
                "filters": h.filters,
                "created_at": h.created_at
            }
            for h in history
        ]
    }


@router.post("/user/comparison-history", response_model=SuccessResponse)
async def save_comparison(
    player_ids: List[int],
    comparison_type: str = "season",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Save a player comparison to history.
    
    Requires authentication.
    """
    comparison = ComparisonHistory(
        user_id=current_user.id,
        player_ids=player_ids,
        comparison_type=comparison_type
    )
    
    db.add(comparison)
    await db.flush()
    
    return SuccessResponse(
        message="Comparison saved to history",
        data={"id": comparison.id}
    )


@router.get("/user/alerts")
async def get_user_alerts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's custom stat alerts.
    
    Requires authentication.
    """
    query = (
        select(UserAlert)
        .where(UserAlert.user_id == current_user.id)
        .order_by(UserAlert.created_at.desc())
    )
    
    result = await db.execute(query)
    alerts = list(result.scalars().all())
    
    return {
        "alerts": [
            {
                "id": a.id,
                "player_id": a.player_id,
                "alert_type": a.alert_type,
                "stat_type": a.stat_type,
                "threshold_value": float(a.threshold_value) if a.threshold_value else None,
                "is_active": a.is_active,
                "created_at": a.created_at
            }
            for a in alerts
        ]
    }


@router.post("/user/alerts", response_model=SuccessResponse)
async def create_alert(
    player_id: int,
    alert_type: str,
    stat_type: str,
    threshold_value: float,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a custom stat alert.
    
    Requires authentication.
    """
    alert = UserAlert(
        user_id=current_user.id,
        player_id=player_id,
        alert_type=alert_type,
        stat_type=stat_type,
        threshold_value=threshold_value
    )
    
    db.add(alert)
    await db.flush()
    
    return SuccessResponse(
        message="Alert created successfully",
        data={"id": alert.id}
    )
