"""Search endpoint."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.core.database import get_db
from app.core.redis import cache
from app.core.config import settings
from app.models.database import Player, Team


router = APIRouter()


@router.get("/search")
@cache(ttl=settings.CACHE_TTL_STATS, key_prefix="search")
async def search(
    q: str = Query(..., min_length=2, description="Search query"),
    db: AsyncSession = Depends(get_db)
):
    """
    Unified search across players, teams, and stats.
    
    - **q**: Search query (minimum 2 characters)
    """
    search_term = f"%{q}%"
    
    # Search players
    player_query = (
        select(Player)
        .where(
            or_(
                Player.name.ilike(search_term),
                Player.college.ilike(search_term)
            )
        )
        .limit(10)
    )
    
    player_result = await db.execute(player_query)
    players = list(player_result.scalars().all())
    
    # Search teams
    team_query = (
        select(Team)
        .where(
            or_(
                Team.name.ilike(search_term),
                Team.city.ilike(search_term),
                Team.abbreviation.ilike(search_term)
            )
        )
        .limit(5)
    )
    
    team_result = await db.execute(team_query)
    teams = list(team_result.scalars().all())
    
    return {
        "query": q,
        "players": [
            {
                "id": p.id,
                "name": p.name,
                "team_id": p.team_id,
                "position": p.position,
                "type": "player"
            }
            for p in players
        ],
        "teams": [
            {
                "id": t.id,
                "name": t.name,
                "city": t.city,
                "abbreviation": t.abbreviation,
                "type": "team"
            }
            for t in teams
        ]
    }
