"""Team endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import cache
from app.core.config import settings
from app.schemas.team import TeamResponse, TeamRosterResponse, TeamStatsResponse
from app.services.team_service import TeamService


router = APIRouter()


@router.get("/teams", response_model=List[TeamResponse])
@cache(ttl=settings.CACHE_TTL_TEAMS, key_prefix="teams_list")
async def list_teams(
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all WNBA teams.
    """
    team_service = TeamService(db)
    teams = await team_service.get_all(is_active)
    
    return [TeamResponse.model_validate(team) for team in teams]


@router.get("/teams/{team_id}", response_model=TeamResponse)
@cache(ttl=settings.CACHE_TTL_TEAMS, key_prefix="team_detail")
async def get_team(
    team_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get team details.
    """
    team_service = TeamService(db)
    team = await team_service.get_by_id(team_id)
    
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    return TeamResponse.model_validate(team)


@router.get("/teams/{team_id}/roster", response_model=dict)
@cache(ttl=settings.CACHE_TTL_TEAMS, key_prefix="team_roster")
async def get_team_roster(
    team_id: int,
    season: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get team current roster with player stats.
    """
    team_service = TeamService(db)
    team, roster = await team_service.get_roster(team_id, season)
    
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    return {
        "team": TeamResponse.model_validate(team),
        "season": season,
        "players": [
            {
                "id": r["player"].id,
                "name": r["player"].name,
                "position": r["player"].position,
                "jersey_number": r["player"].jersey_number,
                "height_inches": r["player"].height_inches,
                "weight_lbs": r["player"].weight_lbs,
                "experience_years": r["player"].experience_years,
                "photo_url": r["player"].photo_url,
                "season_stats": r["season_stats"]
            }
            for r in roster
        ]
    }


@router.get("/teams/{team_id}/stats", response_model=TeamStatsResponse)
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="team_stats")
async def get_team_stats(
    team_id: int,
    season: int = Query(..., description="Season year"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get team aggregate statistics.
    """
    team_service = TeamService(db)
    
    # Verify team exists
    team = await team_service.get_by_id(team_id)
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    stats = await team_service.get_team_stats(team_id, season)
    
    # Add team name
    stats["team_name"] = team.name
    
    return TeamStatsResponse(**stats)
