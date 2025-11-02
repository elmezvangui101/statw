"""Stats service for leaderboards and statistics."""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from sqlalchemy.orm import joinedload

from app.models.database import PlayerStats, Player, Team


class StatsService:
    """Stats service for statistical operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_leaders(
        self,
        stat_type: str,
        season: int,
        limit: int = 10
    ) -> List[dict]:
        """Get stat leaders."""
        # Map stat type to column
        stat_column_map = {
            'points': PlayerStats.points,
            'rebounds': PlayerStats.rebounds,
            'assists': PlayerStats.assists,
            'steals': PlayerStats.steals,
            'blocks': PlayerStats.blocks,
            'field_goal_pct': PlayerStats.field_goals_made,
            'three_point_pct': PlayerStats.three_pointers_made,
        }
        
        stat_column = stat_column_map.get(stat_type, PlayerStats.points)
        
        # Build query
        query = (
            select(
                Player.id,
                Player.name,
                Team.abbreviation.label('team_abbreviation'),
                func.count(PlayerStats.id).label('games_played'),
                func.avg(stat_column).label('avg_value'),
                func.sum(stat_column).label('total_value'),
            )
            .join(Player, PlayerStats.player_id == Player.id)
            .outerjoin(Team, Player.team_id == Team.id)
            .where(PlayerStats.season == season)
            .group_by(Player.id, Player.name, Team.abbreviation)
            .having(func.count(PlayerStats.id) >= 5)  # Minimum 5 games played
            .order_by(desc(func.avg(stat_column)))
            .limit(limit)
        )
        
        result = await self.db.execute(query)
        rows = result.all()
        
        leaders = []
        for idx, row in enumerate(rows, start=1):
            leaders.append({
                'rank': idx,
                'player_id': row.id,
                'player_name': row.name,
                'team_abbreviation': row.team_abbreviation,
                'games_played': row.games_played,
                'value': float(row.avg_value) if row.avg_value else 0,
            })
        
        return leaders
    
    async def get_advanced_metrics_leaders(
        self,
        season: int,
        limit: int = 10
    ) -> List[dict]:
        """Get advanced metrics leaders."""
        query = (
            select(
                Player.id,
                Player.name,
                Team.abbreviation.label('team_abbreviation'),
                func.avg(PlayerStats.true_shooting_pct).label('avg_ts'),
                func.avg(PlayerStats.player_efficiency_rating).label('avg_per'),
                func.avg(PlayerStats.box_plus_minus).label('avg_bpm'),
                func.avg(PlayerStats.usage_rate).label('avg_usg'),
            )
            .join(Player, PlayerStats.player_id == Player.id)
            .outerjoin(Team, Player.team_id == Team.id)
            .where(PlayerStats.season == season)
            .group_by(Player.id, Player.name, Team.abbreviation)
            .having(func.count(PlayerStats.id) >= 5)
            .order_by(desc(func.avg(PlayerStats.player_efficiency_rating)))
            .limit(limit)
        )
        
        result = await self.db.execute(query)
        rows = result.all()
        
        leaders = []
        for idx, row in enumerate(rows, start=1):
            leaders.append({
                'rank': idx,
                'player_id': row.id,
                'player_name': row.name,
                'team_abbreviation': row.team_abbreviation,
                'true_shooting_pct': float(row.avg_ts) if row.avg_ts else None,
                'player_efficiency_rating': float(row.avg_per) if row.avg_per else None,
                'box_plus_minus': float(row.avg_bpm) if row.avg_bpm else None,
                'usage_rate': float(row.avg_usg) if row.avg_usg else None,
            })
        
        return leaders
    
    async def get_potential_assists_leaders(
        self,
        season: int,
        limit: int = 10
    ) -> List[dict]:
        """Get potential assists leaders."""
        query = (
            select(
                Player.id,
                Player.name,
                Team.abbreviation.label('team_abbreviation'),
                func.sum(PlayerStats.potential_assists).label('total_potential_assists'),
                func.sum(PlayerStats.hockey_assists).label('total_hockey_assists'),
                func.sum(PlayerStats.assists).label('total_assists'),
            )
            .join(Player, PlayerStats.player_id == Player.id)
            .outerjoin(Team, Player.team_id == Team.id)
            .where(PlayerStats.season == season)
            .group_by(Player.id, Player.name, Team.abbreviation)
            .having(func.count(PlayerStats.id) >= 5)
            .order_by(desc(func.sum(PlayerStats.potential_assists)))
            .limit(limit)
        )
        
        result = await self.db.execute(query)
        rows = result.all()
        
        leaders = []
        for idx, row in enumerate(rows, start=1):
            total_opportunities = (
                (row.total_potential_assists or 0) +
                (row.total_assists or 0)
            )
            
            leaders.append({
                'rank': idx,
                'player_id': row.id,
                'player_name': row.name,
                'team_abbreviation': row.team_abbreviation,
                'potential_assists': row.total_potential_assists or 0,
                'hockey_assists': row.total_hockey_assists or 0,
                'total_assists': row.total_assists or 0,
                'assist_opportunities': total_opportunities,
            })
        
        return leaders
    
    async def get_play_type_efficiency(
        self,
        season: int,
        play_type: str,
        limit: int = 10
    ) -> List[dict]:
        """Get play type efficiency leaders."""
        # This would require more complex logic with play-by-play data
        # Simplified version returning empty for now
        return []
