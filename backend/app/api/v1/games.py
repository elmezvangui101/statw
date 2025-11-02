"""Game endpoints."""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import cache
from app.core.config import settings
from app.schemas.game import GameResponse, GameDetailResponse, GameFilters, LiveGameResponse
from app.schemas.common import PaginatedResponse, PaginationParams
from app.services.game_service import GameService


router = APIRouter()


@router.get("/games", response_model=PaginatedResponse[GameResponse])
@cache(ttl=settings.CACHE_TTL_GAMES, key_prefix="games_list")
async def list_games(
    team_id: Optional[int] = None,
    season: Optional[int] = None,
    game_type: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Get game schedule/results with filters.
    
    - **team_id**: Filter games for specific team
    - **season**: Filter by season year
    - **game_type**: Filter by type (regular, playoff, preseason)
    - **status**: Filter by status (scheduled, in_progress, completed)
    - **date_from**: Filter games from this date
    - **date_to**: Filter games until this date
    """
    game_service = GameService(db)
    
    filters = GameFilters(
        team_id=team_id,
        season=season,
        game_type=game_type,
        status=status_filter,
        date_from=date_from,
        date_to=date_to
    )
    
    games, total = await game_service.get_list(
        filters,
        page=pagination.page,
        page_size=pagination.page_size
    )
    
    # Convert to response models
    game_responses = []
    for game in games:
        game_dict = {
            "id": game.id,
            "home_team_id": game.home_team_id,
            "away_team_id": game.away_team_id,
            "home_team_name": game.home_team.name if game.home_team else None,
            "away_team_name": game.away_team.name if game.away_team else None,
            "home_team_abbreviation": game.home_team.abbreviation if game.home_team else None,
            "away_team_abbreviation": game.away_team.abbreviation if game.away_team else None,
            "game_date": game.game_date,
            "season": game.season,
            "game_type": game.game_type,
            "status": game.status,
            "venue": game.venue,
            "home_score": game.home_score,
            "away_score": game.away_score,
            "home_quarter_scores": game.home_quarter_scores,
            "away_quarter_scores": game.away_quarter_scores,
        }
        game_responses.append(GameResponse(**game_dict))
    
    total_pages = (total + pagination.page_size - 1) // pagination.page_size
    
    return PaginatedResponse(
        data=game_responses,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=total_pages,
        has_next=pagination.page < total_pages,
        has_previous=pagination.page > 1
    )


@router.get("/games/{game_id}", response_model=dict)
@cache(ttl=settings.CACHE_TTL_GAMES, key_prefix="game_detail")
async def get_game(
    game_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get game details with box score and play-by-play.
    """
    game_service = GameService(db)
    
    game = await game_service.get_by_id(game_id)
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )
    
    # Get box score
    box_score = await game_service.get_box_score(game_id)
    
    # Get play-by-play
    play_by_play = await game_service.get_play_by_play(game_id)
    
    return {
        "game": GameResponse(
            id=game.id,
            home_team_id=game.home_team_id,
            away_team_id=game.away_team_id,
            home_team_name=game.home_team.name if game.home_team else None,
            away_team_name=game.away_team.name if game.away_team else None,
            home_team_abbreviation=game.home_team.abbreviation if game.home_team else None,
            away_team_abbreviation=game.away_team.abbreviation if game.away_team else None,
            game_date=game.game_date,
            season=game.season,
            game_type=game.game_type,
            status=game.status,
            venue=game.venue,
            home_score=game.home_score,
            away_score=game.away_score,
            home_quarter_scores=game.home_quarter_scores,
            away_quarter_scores=game.away_quarter_scores,
        ),
        "attendance": game.attendance,
        "game_duration_minutes": game.game_duration_minutes,
        "box_score": {
            "home_team_stats": [
                {
                    "player_id": s.player_id,
                    "player_name": s.player.name if s.player else None,
                    "points": s.points,
                    "rebounds": s.rebounds,
                    "assists": s.assists,
                    "minutes_played": float(s.minutes_played) if s.minutes_played else 0,
                }
                for s in box_score.get("home_team_stats", [])
            ],
            "away_team_stats": [
                {
                    "player_id": s.player_id,
                    "player_name": s.player.name if s.player else None,
                    "points": s.points,
                    "rebounds": s.rebounds,
                    "assists": s.assists,
                    "minutes_played": float(s.minutes_played) if s.minutes_played else 0,
                }
                for s in box_score.get("away_team_stats", [])
            ]
        },
        "play_by_play_count": len(play_by_play)
    }


@router.get("/games/live", response_model=List[dict])
@cache(ttl=settings.CACHE_TTL_LIVE, key_prefix="live_games")
async def get_live_games(
    db: AsyncSession = Depends(get_db)
):
    """
    Get current live games with real-time stats.
    """
    game_service = GameService(db)
    
    live_games = await game_service.get_live_games()
    
    return [
        {
            "id": game.id,
            "home_team_id": game.home_team_id,
            "away_team_id": game.away_team_id,
            "home_team_name": game.home_team.name if game.home_team else None,
            "away_team_name": game.away_team.name if game.away_team else None,
            "home_team_abbreviation": game.home_team.abbreviation if game.home_team else None,
            "away_team_abbreviation": game.away_team.abbreviation if game.away_team else None,
            "game_date": game.game_date,
            "season": game.season,
            "game_type": game.game_type,
            "status": game.status,
            "venue": game.venue,
            "home_score": game.home_score,
            "away_score": game.away_score,
        }
        for game in live_games
    ]
