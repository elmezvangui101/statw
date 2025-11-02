"""Player endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import cache
from app.core.config import settings
from app.schemas.player import (
    PlayerResponse,
    PlayerDetailResponse,
    PlayerStatsResponse,
    GameLogResponse,
    ShotChartResponse,
    PlayerTrendsResponse,
    PlayerSplitsResponse,
    PlayerComparisonResponse,
    PlayerFilters,
)
from app.schemas.common import PaginatedResponse, PaginationParams
from app.services.player_service import PlayerService


router = APIRouter()


@router.get("/players", response_model=PaginatedResponse[PlayerResponse])
@cache(ttl=settings.CACHE_TTL_PLAYERS, key_prefix="players_list")
async def list_players(
    team_id: Optional[int] = None,
    position: Optional[str] = None,
    is_active: Optional[bool] = None,
    is_rookie: Optional[bool] = None,
    search: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of all players with optional filters.
    
    - **team_id**: Filter by team ID
    - **position**: Filter by position (G, F, C, PG, SG, SF, PF)
    - **is_active**: Filter by active status
    - **is_rookie**: Filter rookies
    - **search**: Search by player name
    """
    player_service = PlayerService(db)
    
    filters = PlayerFilters(
        team_id=team_id,
        position=position,
        is_active=is_active,
        is_rookie=is_rookie,
        search=search
    )
    
    players, total = await player_service.get_list(
        filters,
        page=pagination.page,
        page_size=pagination.page_size
    )
    
    # Convert to response models
    player_responses = []
    for player in players:
        player_dict = {
            "id": player.id,
            "name": player.name,
            "team_id": player.team_id,
            "team_name": player.team.name if player.team else None,
            "team_abbreviation": player.team.abbreviation if player.team else None,
            "position": player.position,
            "jersey_number": player.jersey_number,
            "height_inches": player.height_inches,
            "weight_lbs": player.weight_lbs,
            "birth_date": player.birth_date,
            "age": None,  # Will be calculated
            "college": player.college,
            "country": player.country,
            "experience_years": player.experience_years,
            "photo_url": player.photo_url,
            "is_active": player.is_active,
            "is_rookie": player.is_rookie,
        }
        player_responses.append(PlayerResponse(**player_dict))
    
    total_pages = (total + pagination.page_size - 1) // pagination.page_size
    
    return PaginatedResponse(
        data=player_responses,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=total_pages,
        has_next=pagination.page < total_pages,
        has_previous=pagination.page > 1
    )


@router.get("/players/{player_id}", response_model=PlayerDetailResponse)
@cache(ttl=settings.CACHE_TTL_PLAYERS, key_prefix="player_detail")
async def get_player(
    player_id: int,
    season: Optional[int] = Query(None, description="Season for stats"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get full player profile with stats.
    
    Returns detailed player information including season and career statistics.
    """
    player_service = PlayerService(db)
    
    player = await player_service.get_by_id(player_id)
    if not player:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found"
        )
    
    # Get season stats
    season_stats = await player_service.get_season_stats(player_id, season)
    
    # Get career stats
    career_stats = await player_service.get_season_stats(player_id, None)
    
    player_dict = {
        "id": player.id,
        "name": player.name,
        "team_id": player.team_id,
        "team_name": player.team.name if player.team else None,
        "team_abbreviation": player.team.abbreviation if player.team else None,
        "position": player.position,
        "jersey_number": player.jersey_number,
        "height_inches": player.height_inches,
        "weight_lbs": player.weight_lbs,
        "birth_date": player.birth_date,
        "age": None,
        "college": player.college,
        "country": player.country,
        "experience_years": player.experience_years,
        "photo_url": player.photo_url,
        "is_active": player.is_active,
        "is_rookie": player.is_rookie,
        "season_stats": season_stats,
        "career_stats": career_stats,
    }
    
    return PlayerDetailResponse(**player_dict)


@router.get("/players/{player_id}/stats", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="player_stats")
async def get_player_stats(
    player_id: int,
    season: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get player season statistics with filters.
    """
    player_service = PlayerService(db)
    
    stats = await player_service.get_season_stats(player_id, season)
    
    return {
        "player_id": player_id,
        "season": season,
        "stats": stats
    }


@router.get("/players/{player_id}/game-log", response_model=List[dict])
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="player_game_log")
async def get_player_game_log(
    player_id: int,
    season: Optional[int] = None,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    Get player game-by-game performance log.
    """
    player_service = PlayerService(db)
    
    game_log = await player_service.get_game_log(player_id, season, limit)
    
    # Convert to response format
    log_data = []
    for stat in game_log:
        if stat.game:
            log_data.append({
                "game_id": stat.game_id,
                "game_date": stat.game_date,
                "opponent": "TBD",  # Would need to determine from game
                "stats": {
                    "points": stat.points,
                    "rebounds": stat.rebounds,
                    "assists": stat.assists,
                    "steals": stat.steals,
                    "blocks": stat.blocks,
                    "minutes_played": float(stat.minutes_played) if stat.minutes_played else 0,
                }
            })
    
    return log_data


@router.get("/players/{player_id}/shot-chart", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="player_shot_chart")
async def get_player_shot_chart(
    player_id: int,
    season: Optional[int] = None,
    zone: Optional[str] = None,
    game_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get player shot chart data filterable by zone, opponent, date.
    """
    player_service = PlayerService(db)
    
    shots = await player_service.get_shot_chart(player_id, season, zone, game_id)
    
    # Calculate zone aggregates
    zones = {}
    total_shots = len(shots)
    shots_made = sum(1 for s in shots if s.shot_made)
    
    # Group by zone
    for shot in shots:
        if shot.shot_zone not in zones:
            zones[shot.shot_zone] = {
                "attempts": 0,
                "makes": 0,
                "pct": 0.0
            }
        zones[shot.shot_zone]["attempts"] += 1
        if shot.shot_made:
            zones[shot.shot_zone]["makes"] += 1
    
    # Calculate percentages
    for zone_data in zones.values():
        if zone_data["attempts"] > 0:
            zone_data["pct"] = zone_data["makes"] / zone_data["attempts"]
    
    return {
        "player_id": player_id,
        "season": season,
        "total_shots": total_shots,
        "shots_made": shots_made,
        "shooting_pct": shots_made / total_shots if total_shots > 0 else 0,
        "zones": zones,
        "shots_count": total_shots
    }


@router.get("/players/{player_id}/trends", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="player_trends")
async def get_player_trends(
    player_id: int,
    games: int = Query(10, ge=5, le=20, description="Number of recent games"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get player trends over last N games with trend indicators.
    """
    player_service = PlayerService(db)
    
    trends_data = await player_service.get_trends(player_id, games)
    
    # Calculate averages
    if trends_data:
        avg_points = sum(s.points for s in trends_data) / len(trends_data)
        avg_rebounds = sum(s.rebounds for s in trends_data) / len(trends_data)
        avg_assists = sum(s.assists for s in trends_data) / len(trends_data)
    else:
        avg_points = avg_rebounds = avg_assists = 0
    
    return {
        "player_id": player_id,
        "games_count": len(trends_data),
        "averages": {
            "points": avg_points,
            "rebounds": avg_rebounds,
            "assists": avg_assists
        },
        "games": [
            {
                "game_date": s.game_date,
                "points": s.points,
                "rebounds": s.rebounds,
                "assists": s.assists
            }
            for s in trends_data
        ]
    }


@router.get("/players/{player_id}/splits", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="player_splits")
async def get_player_splits(
    player_id: int,
    season: int = Query(..., description="Season year"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get player stats split by home/away, vs opponent, by month.
    """
    player_service = PlayerService(db)
    
    splits = await player_service.get_splits(player_id, season)
    
    return {
        "player_id": player_id,
        "season": season,
        **splits
    }


@router.get("/players/compare", response_model=dict)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="players_compare")
async def compare_players(
    player_ids: str = Query(..., description="Comma-separated player IDs (2-6 players)"),
    season: int = Query(..., description="Season year"),
    db: AsyncSession = Depends(get_db)
):
    """
    Compare 2-6 players side-by-side.
    
    - **player_ids**: Comma-separated list of player IDs (e.g., "1,2,3")
    - **season**: Season year for comparison
    """
    # Parse player IDs
    try:
        ids = [int(pid.strip()) for pid in player_ids.split(",")]
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid player IDs format"
        )
    
    if len(ids) < 2 or len(ids) > 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must compare between 2 and 6 players"
        )
    
    player_service = PlayerService(db)
    
    comparison = await player_service.compare_players(ids, season)
    
    return comparison
