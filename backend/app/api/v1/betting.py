"""Betting-related endpoints (Premium tier)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import cache
from app.core.config import settings
from app.core.auth import require_subscription
from app.models.database import User
from app.schemas.fantasy import (
    PropPerformanceResponse,
    BettingTrendsResponse,
    MatchupStatsResponse
)
from app.services.fantasy_service import FantasyService


router = APIRouter()


@router.get("/betting/props/{player_id}")
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="betting_props")
async def get_prop_performance(
    player_id: int,
    season: int = Query(..., description="Season year"),
    stat_type: str = Query("points", description="Stat type (points, rebounds, assists)"),
    line: float = Query(..., description="Prop line value"),
    current_user: User = Depends(require_subscription("premium")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get historical prop performance for betting context.
    
    Requires premium subscription.
    
    Shows how often a player has hit over/under a specific prop line.
    """
    fantasy_service = FantasyService(db)
    
    prop_data = await fantasy_service.get_prop_performance(
        player_id,
        season,
        stat_type,
        line
    )
    
    if not prop_data:
        return {
            "player_id": player_id,
            "season": season,
            "props": []
        }
    
    return {
        "player_id": player_id,
        "season": season,
        "props": [prop_data]
    }


@router.get("/betting/matchup-stats")
@cache(ttl=settings.CACHE_TTL_GAMES, key_prefix="betting_matchups")
async def get_matchup_stats(
    game_id: int = Query(..., description="Upcoming game ID"),
    current_user: User = Depends(require_subscription("premium")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get head-to-head stats for upcoming games.
    
    Requires premium subscription.
    """
    # This would require complex game and player stats logic
    return {
        "game_id": game_id,
        "home_team": "TBD",
        "away_team": "TBD",
        "game_date": "TBD",
        "home_key_players": [],
        "away_key_players": []
    }


@router.get("/betting/trends")
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="betting_trends")
async def get_betting_trends(
    season: int = Query(..., description="Season year"),
    current_user: User = Depends(require_subscription("premium")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get hot/cold streaks for betting context.
    
    Requires premium subscription.
    
    Shows players on hot or cold streaks compared to their season averages.
    """
    # This would require trend calculation logic
    return {
        "season": season,
        "hot_streaks": [],
        "cold_streaks": []
    }
