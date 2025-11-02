"""Game service for game-related operations."""
from typing import List, Optional, Tuple
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc
from sqlalchemy.orm import joinedload

from app.models.database import Game, Team, PlayerStats, PlayByPlay
from app.schemas.game import GameFilters


class GameService:
    """Game service for game operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_list(
        self,
        filters: GameFilters,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[Game], int]:
        """Get paginated list of games with filters."""
        query = (
            select(Game)
            .options(
                joinedload(Game.home_team),
                joinedload(Game.away_team)
            )
        )
        
        # Apply filters
        if filters.team_id:
            query = query.where(
                or_(
                    Game.home_team_id == filters.team_id,
                    Game.away_team_id == filters.team_id
                )
            )
        
        if filters.season:
            query = query.where(Game.season == filters.season)
        
        if filters.game_type:
            query = query.where(Game.game_type == filters.game_type)
        
        if filters.status:
            query = query.where(Game.status == filters.status)
        
        if filters.date_from:
            query = query.where(Game.game_date >= filters.date_from)
        
        if filters.date_to:
            query = query.where(Game.game_date <= filters.date_to)
        
        # Get total count
        from sqlalchemy import func
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        query = query.order_by(desc(Game.game_date))
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        result = await self.db.execute(query)
        games = result.scalars().all()
        
        return list(games), total
    
    async def get_by_id(self, game_id: int) -> Optional[Game]:
        """Get game by ID with relationships."""
        result = await self.db.execute(
            select(Game)
            .options(
                joinedload(Game.home_team),
                joinedload(Game.away_team)
            )
            .where(Game.id == game_id)
        )
        return result.scalar_one_or_none()
    
    async def get_box_score(self, game_id: int) -> dict:
        """Get game box score."""
        game = await self.get_by_id(game_id)
        if not game:
            return {}
        
        # Get player stats for this game
        query = (
            select(PlayerStats)
            .options(joinedload(PlayerStats.player))
            .where(PlayerStats.game_id == game_id)
            .order_by(PlayerStats.points.desc())
        )
        
        result = await self.db.execute(query)
        all_stats = list(result.scalars().all())
        
        # Separate by team
        home_stats = []
        away_stats = []
        
        for stat in all_stats:
            if stat.player and stat.player.team_id == game.home_team_id:
                home_stats.append(stat)
            elif stat.player and stat.player.team_id == game.away_team_id:
                away_stats.append(stat)
        
        return {
            'game': game,
            'home_team_stats': home_stats,
            'away_team_stats': away_stats
        }
    
    async def get_play_by_play(self, game_id: int) -> List[PlayByPlay]:
        """Get game play-by-play data."""
        query = (
            select(PlayByPlay)
            .where(PlayByPlay.game_id == game_id)
            .order_by(PlayByPlay.period, PlayByPlay.time_remaining.desc())
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_live_games(self) -> List[Game]:
        """Get currently live games."""
        query = (
            select(Game)
            .options(
                joinedload(Game.home_team),
                joinedload(Game.away_team)
            )
            .where(Game.status == 'in_progress')
            .order_by(Game.game_date)
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
