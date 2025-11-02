"""Statistics and leaderboard endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import cache
from app.core.config import settings
from app.schemas.stats import (
    LeaderboardResponse,
    AdvancedMetricsResponse,
    PotentialAssistsResponse,
    PlayTypeEfficiencyResponse
)
from app.schemas.defensive_impact import (
    DefensiveImpactResponse,
    DefensiveImpactPlayer,
    TeamDefensiveImpactResponse
)
from app.services.stats_service import StatsService
from app.services.advanced_metrics import (
    calculate_player_defensive_impact,
    get_team_defensive_impact
)


router = APIRouter()


@router.get("/stats/leaders", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="stats_leaders")
async def get_stat_leaders(
    stat_type: str = Query("points", description="Stat type (points, rebounds, assists, steals, blocks)"),
    season: int = Query(..., description="Season year"),
    limit: int = Query(10, ge=5, le=50),
    db: AsyncSession = Depends(get_db)
):
    """
    Get leaderboards for various statistics (top 10 in each category).
    
    Available stat types: points, rebounds, assists, steals, blocks
    """
    stats_service = StatsService(db)
    
    leaders = await stats_service.get_leaders(stat_type, season, limit)
    
    return {
        "stat_type": stat_type,
        "season": season,
        "leaders": leaders
    }


@router.get("/stats/advanced", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="stats_advanced")
async def get_advanced_metrics_leaders(
    season: int = Query(..., description="Season year"),
    limit: int = Query(10, ge=5, le=50),
    db: AsyncSession = Depends(get_db)
):
    """
    Get advanced metrics leaderboard (TS%, PER, BPM).
    """
    stats_service = StatsService(db)
    
    leaders = await stats_service.get_advanced_metrics_leaders(season, limit)
    
    return {
        "season": season,
        "leaders": leaders
    }


@router.get("/stats/potential-assists", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="stats_potential_assists")
async def get_potential_assists_leaders(
    season: int = Query(..., description="Season year"),
    limit: int = Query(10, ge=5, le=50),
    db: AsyncSession = Depends(get_db)
):
    """
    Get leaders in potential assists (UNIQUE FEATURE).
    
    Potential assists are passes that would have been assists if the shot was made.
    """
    stats_service = StatsService(db)
    
    leaders = await stats_service.get_potential_assists_leaders(season, limit)
    
    return {
        "season": season,
        "leaders": leaders
    }


@router.get("/stats/play-types", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="stats_play_types")
async def get_play_type_efficiency(
    play_type: str = Query(..., description="Play type (isolation, pick_and_roll, post_up, etc)"),
    season: int = Query(..., description="Season year"),
    limit: int = Query(10, ge=5, le=50),
    db: AsyncSession = Depends(get_db)
):
    """
    Get efficiency by play type (UNIQUE FEATURE).
    
    Available play types: isolation, pick_and_roll, post_up, spot_up, transition
    """
    stats_service = StatsService(db)
    
    leaders = await stats_service.get_play_type_efficiency(season, play_type, limit)
    
    return {
        "play_type": play_type,
        "season": season,
        "leaders": leaders
    }


@router.get("/defensive-impact/{player_id}", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="defensive_impact_player")
async def get_player_defensive_impact(
    player_id: int,
    season: int = Query(..., description="Season year"),
    min_games: int = Query(5, ge=1, le=50, description="Minimum games threshold"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive defensive impact metrics for a player.
    
    Includes:
    - Opponent FG% differential when player is on court
    - Defensive Rebound Rate
    - Steal Rate (per 100 possessions)
    - Block Rate (per 100 possessions)
    - Defensive Box Plus-Minus
    
    All metrics include confidence levels indicating reliability.
    """
    try:
        metrics = await calculate_player_defensive_impact(db, player_id, season, min_games)
        
        # Convert to response format
        response_data = {
            "player_id": player_id,
            "season": season,
            "metrics": {
                "player_id": player_id,
                "games_played": metrics.games_played,
                "total_minutes": metrics.total_minutes,
                "opponent_fg_pct_differential": metrics.opponent_fg_pct_differential,
                "defensive_rebound_rate": metrics.defensive_rebound_rate,
                "steal_rate": metrics.steal_rate,
                "block_rate": metrics.block_rate,
                "defensive_box_plus_minus": metrics.defensive_box_plus_minus,
                "fg_diff_confidence": metrics.fg_diff_confidence.value,
                "rebound_rate_confidence": metrics.rebound_rate_confidence.value,
                "steal_rate_confidence": metrics.steal_rate_confidence.value,
                "block_rate_confidence": metrics.block_rate_confidence.value,
                "dbpm_confidence": metrics.dbpm_confidence.value,
            },
            "calculation_date": "2024-10-31T19:40:59Z"  # Mock current time
        }
        
        return response_data
        
    except Exception as e:
        # Return error response with graceful fallback
        return {
            "player_id": player_id,
            "season": season,
            "metrics": {
                "player_id": player_id,
                "games_played": 0,
                "total_minutes": 0.0,
                "opponent_fg_pct_differential": None,
                "defensive_rebound_rate": None,
                "steal_rate": None,
                "block_rate": None,
                "defensive_box_plus_minus": None,
                "fg_diff_confidence": "very_low",
                "rebound_rate_confidence": "very_low",
                "steal_rate_confidence": "very_low",
                "block_rate_confidence": "very_low",
                "dbpm_confidence": "very_low",
            },
            "error": str(e),
            "calculation_date": "2024-10-31T19:40:59Z"
        }


@router.get("/defensive-impact/team/{team_id}", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="defensive_impact_team")
async def get_team_defensive_impact(
    team_id: int,
    season: int = Query(..., description="Season year"),
    min_games: int = Query(10, ge=1, le=50, description="Minimum games threshold"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get defensive impact metrics for all players on a team.
    
    Returns ranked list of players by defensive impact with confidence levels.
    """
    try:
        metrics_list = await get_team_defensive_impact(db, team_id, season, min_games)
        
        # Convert to response format
        players_data = []
        for metrics in metrics_list:
            player_data = {
                "player_id": getattr(metrics, 'player_id', 0),
                "player_name": getattr(metrics, 'player_name', None),
                "games_played": metrics.games_played,
                "total_minutes": metrics.total_minutes,
                "opponent_fg_pct_differential": metrics.opponent_fg_pct_differential,
                "defensive_rebound_rate": metrics.defensive_rebound_rate,
                "steal_rate": metrics.steal_rate,
                "block_rate": metrics.block_rate,
                "defensive_box_plus_minus": metrics.defensive_box_plus_minus,
                "fg_diff_confidence": metrics.fg_diff_confidence.value,
                "rebound_rate_confidence": metrics.rebound_rate_confidence.value,
                "steal_rate_confidence": metrics.steal_rate_confidence.value,
                "block_rate_confidence": metrics.block_rate_confidence.value,
                "dbpm_confidence": metrics.dbpm_confidence.value,
            }
            players_data.append(player_data)
        
        return {
            "team_id": team_id,
            "season": season,
            "players": players_data,
            "total_players_analyzed": len(players_data),
            "calculation_date": "2024-10-31T19:40:59Z"
        }
        
    except Exception as e:
        # Return error response with graceful fallback
        return {
            "team_id": team_id,
            "season": season,
            "players": [],
            "total_players_analyzed": 0,
            "error": str(e),
            "calculation_date": "2024-10-31T19:40:59Z"
        }


@router.get("/defensive-impact/summary", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="defensive_impact_summary")
async def get_league_defensive_impact_summary(
    season: int = Query(..., description="Season year"),
    min_games: int = Query(20, ge=5, le=50, description="Minimum games threshold"),
    limit: int = Query(50, ge=10, le=100, description="Limit number of players"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get league-wide defensive impact summary.
    
    Returns top defensive players across all teams with high confidence estimates.
    """
    try:
        # This would require a more complex implementation to get all players
        # For now, return a placeholder response
        return {
            "season": season,
            "total_players": 0,
            "high_confidence_players": 0,
            "top_defensive_impact": [],
            "note": "League-wide summary requires additional implementation",
            "calculation_date": "2024-10-31T19:40:59Z"
        }
        
    except Exception as e:
        return {
            "season": season,
            "total_players": 0,
            "high_confidence_players": 0,
            "top_defensive_impact": [],
            "error": str(e),
            "calculation_date": "2024-10-31T19:40:59Z"
        }
