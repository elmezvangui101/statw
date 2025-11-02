"""Player service for player-related operations."""
from typing import List, Optional, Tuple
from decimal import Decimal
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import joinedload

from app.models.database import Player, PlayerStats, Team, Game, ShotChartData
from app.schemas.player import PlayerFilters
from app.core.config import settings


class PlayerService:
    """Player service for player operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_list(
        self,
        filters: PlayerFilters,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[Player], int]:
        """
        Get paginated list of players with filters.
        
        Returns:
            Tuple of (players, total_count)
        """
        query = select(Player).options(joinedload(Player.team))
        
        # Apply filters
        if filters.team_id:
            query = query.where(Player.team_id == filters.team_id)
        
        if filters.position:
            query = query.where(Player.position == filters.position)
        
        if filters.is_active is not None:
            query = query.where(Player.is_active == filters.is_active)
        
        if filters.is_rookie is not None:
            query = query.where(Player.is_rookie == filters.is_rookie)
        
        if filters.search:
            query = query.where(
                Player.name.ilike(f"%{filters.search}%")
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        query = query.offset((page - 1) * page_size).limit(page_size)
        query = query.order_by(Player.name)
        
        result = await self.db.execute(query)
        players = result.scalars().all()
        
        return list(players), total
    
    async def get_by_id(self, player_id: int) -> Optional[Player]:
        """Get player by ID with team relationship."""
        result = await self.db.execute(
            select(Player)
            .options(joinedload(Player.team))
            .where(Player.id == player_id)
        )
        return result.scalar_one_or_none()
    
    async def get_season_stats(
        self,
        player_id: int,
        season: Optional[int] = None
    ) -> dict:
        """Get player season stats aggregate."""
        query = select(
            func.count(PlayerStats.id).label('games_played'),
            func.sum(PlayerStats.minutes_played).label('total_minutes'),
            func.sum(PlayerStats.points).label('total_points'),
            func.sum(PlayerStats.rebounds).label('total_rebounds'),
            func.sum(PlayerStats.assists).label('total_assists'),
            func.sum(PlayerStats.steals).label('total_steals'),
            func.sum(PlayerStats.blocks).label('total_blocks'),
            func.sum(PlayerStats.turnovers).label('total_turnovers'),
            func.sum(PlayerStats.field_goals_made).label('total_fgm'),
            func.sum(PlayerStats.field_goals_attempted).label('total_fga'),
            func.sum(PlayerStats.three_pointers_made).label('total_3pm'),
            func.sum(PlayerStats.three_pointers_attempted).label('total_3pa'),
            func.sum(PlayerStats.free_throws_made).label('total_ftm'),
            func.sum(PlayerStats.free_throws_attempted).label('total_fta'),
        ).where(PlayerStats.player_id == player_id)
        
        if season:
            query = query.where(PlayerStats.season == season)
        
        result = await self.db.execute(query)
        row = result.one_or_none()
        
        if not row or row.games_played == 0:
            return {}
        
        return {
            'games_played': row.games_played,
            'minutes_per_game': float(row.total_minutes / row.games_played) if row.total_minutes else 0,
            'points_per_game': float(row.total_points / row.games_played),
            'rebounds_per_game': float(row.total_rebounds / row.games_played),
            'assists_per_game': float(row.total_assists / row.games_played),
            'steals_per_game': float(row.total_steals / row.games_played),
            'blocks_per_game': float(row.total_blocks / row.games_played),
            'turnovers_per_game': float(row.total_turnovers / row.games_played),
            'fg_pct': float(row.total_fgm / row.total_fga) if row.total_fga > 0 else 0,
            'three_pt_pct': float(row.total_3pm / row.total_3pa) if row.total_3pa > 0 else 0,
            'ft_pct': float(row.total_ftm / row.total_fta) if row.total_fta > 0 else 0,
        }
    
    async def get_game_log(
        self,
        player_id: int,
        season: Optional[int] = None,
        limit: int = 20
    ) -> List[PlayerStats]:
        """Get player game log."""
        query = (
            select(PlayerStats)
            .options(joinedload(PlayerStats.game))
            .where(PlayerStats.player_id == player_id)
            .order_by(desc(PlayerStats.game_date))
            .limit(limit)
        )
        
        if season:
            query = query.where(PlayerStats.season == season)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_shot_chart(
        self,
        player_id: int,
        season: Optional[int] = None,
        zone: Optional[str] = None,
        game_id: Optional[int] = None
    ) -> List[ShotChartData]:
        """Get player shot chart data."""
        query = select(ShotChartData).where(
            ShotChartData.player_id == player_id
        )
        
        if season:
            query = query.where(ShotChartData.season == season)
        
        if zone:
            query = query.where(ShotChartData.shot_zone == zone)
        
        if game_id:
            query = query.where(ShotChartData.game_id == game_id)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_trends(
        self,
        player_id: int,
        games: int = 10
    ) -> List[PlayerStats]:
        """Get player recent trends."""
        query = (
            select(PlayerStats)
            .options(joinedload(PlayerStats.game))
            .where(PlayerStats.player_id == player_id)
            .order_by(desc(PlayerStats.game_date))
            .limit(games)
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_splits(
        self,
        player_id: int,
        season: int
    ) -> dict:
        """Get player splits (home/away, by opponent, by month)."""
        # Home stats
        home_query = (
            select(
                func.count(PlayerStats.id).label('games'),
                func.avg(PlayerStats.points).label('avg_points'),
                func.avg(PlayerStats.rebounds).label('avg_rebounds'),
                func.avg(PlayerStats.assists).label('avg_assists'),
            )
            .join(Game, PlayerStats.game_id == Game.id)
            .join(Player, PlayerStats.player_id == Player.id)
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season,
                    Game.home_team_id == Player.team_id
                )
            )
        )
        
        # Away stats
        away_query = (
            select(
                func.count(PlayerStats.id).label('games'),
                func.avg(PlayerStats.points).label('avg_points'),
                func.avg(PlayerStats.rebounds).label('avg_rebounds'),
                func.avg(PlayerStats.assists).label('avg_assists'),
            )
            .join(Game, PlayerStats.game_id == Game.id)
            .join(Player, PlayerStats.player_id == Player.id)
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season,
                    Game.away_team_id == Player.team_id
                )
            )
        )
        
        home_result = await self.db.execute(home_query)
        away_result = await self.db.execute(away_query)
        
        home_row = home_result.one_or_none()
        away_row = away_result.one_or_none()
        
        return {
            'home': {
                'games': home_row.games if home_row else 0,
                'avg_points': float(home_row.avg_points) if home_row and home_row.avg_points else 0,
                'avg_rebounds': float(home_row.avg_rebounds) if home_row and home_row.avg_rebounds else 0,
                'avg_assists': float(home_row.avg_assists) if home_row and home_row.avg_assists else 0,
            },
            'away': {
                'games': away_row.games if away_row else 0,
                'avg_points': float(away_row.avg_points) if away_row and away_row.avg_points else 0,
                'avg_rebounds': float(away_row.avg_rebounds) if away_row and away_row.avg_rebounds else 0,
                'avg_assists': float(away_row.avg_assists) if away_row and away_row.avg_assists else 0,
            }
        }
    
    async def compare_players(
        self,
        player_ids: List[int],
        season: int
    ) -> dict:
        """Compare multiple players."""
        players_data = []
        
        for player_id in player_ids:
            player = await self.get_by_id(player_id)
            if not player:
                continue
            
            stats = await self.get_season_stats(player_id, season)
            
            players_data.append({
                'player': player,
                'stats': stats
            })
        
        return {
            'season': season,
            'players': players_data
        }
