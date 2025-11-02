"""Fantasy and betting service."""
from typing import List, Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from sqlalchemy.orm import joinedload

from app.models.database import Player, PlayerStats, Team, Game


class FantasyService:
    """Fantasy and betting service."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def calculate_fantasy_points(self, stats: PlayerStats) -> float:
        """
        Calculate fantasy points using standard scoring.
        
        Standard scoring:
        - Points: 1 pt
        - Rebounds: 1.2 pts
        - Assists: 1.5 pts
        - Steals: 3 pts
        - Blocks: 3 pts
        - Turnovers: -1 pt
        """
        return (
            stats.points +
            (stats.rebounds * 1.2) +
            (stats.assists * 1.5) +
            (stats.steals * 3) +
            (stats.blocks * 3) -
            stats.turnovers
        )
    
    async def get_fantasy_rankings(
        self,
        season: int,
        limit: int = 50
    ) -> List[Dict]:
        """Get fantasy rankings."""
        query = (
            select(
                Player.id,
                Player.name,
                Player.position,
                Team.abbreviation.label('team_abbreviation'),
                func.count(PlayerStats.id).label('games_played'),
                func.avg(
                    PlayerStats.points +
                    (PlayerStats.rebounds * 1.2) +
                    (PlayerStats.assists * 1.5) +
                    (PlayerStats.steals * 3) +
                    (PlayerStats.blocks * 3) -
                    PlayerStats.turnovers
                ).label('avg_fantasy_points'),
                func.sum(
                    PlayerStats.points +
                    (PlayerStats.rebounds * 1.2) +
                    (PlayerStats.assists * 1.5) +
                    (PlayerStats.steals * 3) +
                    (PlayerStats.blocks * 3) -
                    PlayerStats.turnovers
                ).label('total_fantasy_points'),
            )
            .join(Player, PlayerStats.player_id == Player.id)
            .outerjoin(Team, Player.team_id == Team.id)
            .where(PlayerStats.season == season)
            .group_by(Player.id, Player.name, Player.position, Team.abbreviation)
            .having(func.count(PlayerStats.id) >= 5)
            .order_by(desc('avg_fantasy_points'))
            .limit(limit)
        )
        
        result = await self.db.execute(query)
        rows = result.all()
        
        rankings = []
        for idx, row in enumerate(rows, start=1):
            rankings.append({
                'rank': idx,
                'player_id': row.id,
                'player_name': row.name,
                'position': row.position,
                'team_abbreviation': row.team_abbreviation,
                'games_played': row.games_played,
                'fantasy_points_per_game': float(row.avg_fantasy_points) if row.avg_fantasy_points else 0,
                'total_fantasy_points': float(row.total_fantasy_points) if row.total_fantasy_points else 0,
            })
        
        return rankings
    
    async def get_player_projections(
        self,
        player_id: int,
        season: int
    ) -> Dict:
        """Get player rest-of-season projections."""
        # Get recent performance (last 10 games)
        recent_query = (
            select(
                func.avg(PlayerStats.points).label('avg_points'),
                func.avg(PlayerStats.rebounds).label('avg_rebounds'),
                func.avg(PlayerStats.assists).label('avg_assists'),
                func.avg(PlayerStats.steals).label('avg_steals'),
                func.avg(PlayerStats.blocks).label('avg_blocks'),
            )
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season
                )
            )
            .order_by(desc(PlayerStats.game_date))
            .limit(10)
        )
        
        result = await self.db.execute(recent_query)
        row = result.one_or_none()
        
        if not row:
            return {}
        
        # Simple projection based on recent averages
        # In production, this would use more sophisticated models
        projections = []
        
        if row.avg_points:
            projections.append({
                'stat_type': 'points',
                'projected_value': float(row.avg_points),
                'confidence': 'medium'
            })
        
        if row.avg_rebounds:
            projections.append({
                'stat_type': 'rebounds',
                'projected_value': float(row.avg_rebounds),
                'confidence': 'medium'
            })
        
        if row.avg_assists:
            projections.append({
                'stat_type': 'assists',
                'projected_value': float(row.avg_assists),
                'confidence': 'medium'
            })
        
        return {
            'player_id': player_id,
            'season': season,
            'projections': projections
        }
    
    async def analyze_trade(
        self,
        team_a_player_ids: List[int],
        team_b_player_ids: List[int],
        season: int
    ) -> Dict:
        """Analyze fantasy trade."""
        async def get_player_value(player_ids: List[int]) -> float:
            """Calculate total fantasy value for list of players."""
            query = (
                select(
                    func.avg(
                        PlayerStats.points +
                        (PlayerStats.rebounds * 1.2) +
                        (PlayerStats.assists * 1.5) +
                        (PlayerStats.steals * 3) +
                        (PlayerStats.blocks * 3) -
                        PlayerStats.turnovers
                    ).label('avg_fantasy_points')
                )
                .where(
                    and_(
                        PlayerStats.player_id.in_(player_ids),
                        PlayerStats.season == season
                    )
                )
                .group_by(PlayerStats.player_id)
            )
            
            result = await self.db.execute(query)
            rows = result.all()
            
            return sum(float(row.avg_fantasy_points or 0) for row in rows)
        
        team_a_value = await get_player_value(team_a_player_ids)
        team_b_value = await get_player_value(team_b_player_ids)
        
        difference = abs(team_a_value - team_b_value)
        
        if difference < 2:
            winner = "even"
        elif team_a_value > team_b_value:
            winner = "team_a"
        else:
            winner = "team_b"
        
        return {
            'team_a_value': team_a_value,
            'team_b_value': team_b_value,
            'difference': difference,
            'winner': winner
        }
    
    async def get_prop_performance(
        self,
        player_id: int,
        season: int,
        stat_type: str,
        line: float
    ) -> Dict:
        """Get prop betting performance."""
        # Get all games for this season
        query = (
            select(PlayerStats)
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season
                )
            )
        )
        
        result = await self.db.execute(query)
        stats = list(result.scalars().all())
        
        if not stats:
            return {}
        
        # Count over/under
        stat_map = {
            'points': lambda s: s.points,
            'rebounds': lambda s: s.rebounds,
            'assists': lambda s: s.assists,
        }
        
        stat_getter = stat_map.get(stat_type)
        if not stat_getter:
            return {}
        
        over_count = sum(1 for s in stats if stat_getter(s) > line)
        under_count = len(stats) - over_count
        
        total_value = sum(stat_getter(s) for s in stats)
        avg_value = total_value / len(stats) if stats else 0
        
        # Determine recent trend (last 5 games)
        recent_stats = sorted(stats, key=lambda s: s.game_date, reverse=True)[:5]
        recent_over = sum(1 for s in recent_stats if stat_getter(s) > line)
        
        if recent_over >= 4:
            trend = "over"
        elif recent_over <= 1:
            trend = "under"
        else:
            trend = "neutral"
        
        return {
            'stat_type': stat_type,
            'line': line,
            'over_count': over_count,
            'under_count': under_count,
            'over_percentage': (over_count / len(stats) * 100) if stats else 0,
            'avg_value': avg_value,
            'recent_trend': trend
        }
