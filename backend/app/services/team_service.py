"""Team service for team-related operations."""
from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import joinedload

from app.models.database import Team, Player, Game, PlayerStats


class TeamService:
    """Team service for team operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_all(self, is_active: Optional[bool] = None) -> List[Team]:
        """Get all teams."""
        query = select(Team).order_by(Team.name)
        
        if is_active is not None:
            query = query.where(Team.is_active == is_active)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_by_id(self, team_id: int) -> Optional[Team]:
        """Get team by ID."""
        result = await self.db.execute(
            select(Team).where(Team.id == team_id)
        )
        return result.scalar_one_or_none()
    
    async def get_roster(
        self,
        team_id: int,
        season: Optional[int] = None
    ) -> Tuple[Optional[Team], List[dict]]:
        """Get team roster with player stats."""
        team = await self.get_by_id(team_id)
        if not team:
            return None, []
        
        # Get active players
        query = (
            select(Player)
            .where(
                and_(
                    Player.team_id == team_id,
                    Player.is_active == True
                )
            )
            .order_by(Player.jersey_number, Player.name)
        )
        
        result = await self.db.execute(query)
        players = list(result.scalars().all())
        
        # Enrich with season stats if provided
        roster = []
        for player in players:
            player_data = {
                'player': player,
                'season_stats': {}
            }
            
            if season:
                stats_query = (
                    select(
                        func.avg(PlayerStats.points).label('avg_points'),
                        func.avg(PlayerStats.rebounds).label('avg_rebounds'),
                        func.avg(PlayerStats.assists).label('avg_assists'),
                    )
                    .where(
                        and_(
                            PlayerStats.player_id == player.id,
                            PlayerStats.season == season
                        )
                    )
                )
                
                stats_result = await self.db.execute(stats_query)
                stats_row = stats_result.one_or_none()
                
                if stats_row:
                    player_data['season_stats'] = {
                        'avg_points': float(stats_row.avg_points) if stats_row.avg_points else 0,
                        'avg_rebounds': float(stats_row.avg_rebounds) if stats_row.avg_rebounds else 0,
                        'avg_assists': float(stats_row.avg_assists) if stats_row.avg_assists else 0,
                    }
            
            roster.append(player_data)
        
        return team, roster
    
    async def get_team_stats(
        self,
        team_id: int,
        season: int
    ) -> dict:
        """Get team aggregate statistics."""
        # Get games played
        games_query = (
            select(func.count(Game.id))
            .where(
                and_(
                    or_(
                        Game.home_team_id == team_id,
                        Game.away_team_id == team_id
                    ),
                    Game.season == season,
                    Game.status == 'completed'
                )
            )
        )
        
        games_result = await self.db.execute(games_query)
        games_played = games_result.scalar() or 0
        
        # Get wins
        wins_query = (
            select(func.count(Game.id))
            .where(
                and_(
                    or_(
                        and_(
                            Game.home_team_id == team_id,
                            Game.home_score > Game.away_score
                        ),
                        and_(
                            Game.away_team_id == team_id,
                            Game.away_score > Game.home_score
                        )
                    ),
                    Game.season == season,
                    Game.status == 'completed'
                )
            )
        )
        
        wins_result = await self.db.execute(wins_query)
        wins = wins_result.scalar() or 0
        
        # Get team offensive stats (sum of all player stats in team games)
        team_stats_query = (
            select(
                func.sum(PlayerStats.points).label('total_points'),
                func.sum(PlayerStats.field_goals_made).label('total_fgm'),
                func.sum(PlayerStats.field_goals_attempted).label('total_fga'),
                func.sum(PlayerStats.three_pointers_made).label('total_3pm'),
                func.sum(PlayerStats.three_pointers_attempted).label('total_3pa'),
                func.sum(PlayerStats.free_throws_made).label('total_ftm'),
                func.sum(PlayerStats.free_throws_attempted).label('total_fta'),
                func.sum(PlayerStats.assists).label('total_assists'),
                func.sum(PlayerStats.rebounds).label('total_rebounds'),
                func.sum(PlayerStats.steals).label('total_steals'),
                func.sum(PlayerStats.blocks).label('total_blocks'),
            )
            .join(Player, PlayerStats.player_id == Player.id)
            .where(
                and_(
                    Player.team_id == team_id,
                    PlayerStats.season == season
                )
            )
        )
        
        team_stats_result = await self.db.execute(team_stats_query)
        team_stats = team_stats_result.one_or_none()
        
        if not team_stats or not games_played:
            return {
                'team_id': team_id,
                'season': season,
                'games_played': 0,
                'wins': 0,
                'losses': 0,
                'win_pct': 0.0,
            }
        
        losses = games_played - wins
        
        return {
            'team_id': team_id,
            'season': season,
            'games_played': games_played,
            'wins': wins,
            'losses': losses,
            'win_pct': float(wins / games_played) if games_played > 0 else 0.0,
            'points_per_game': float(team_stats.total_points / games_played) if team_stats.total_points else 0,
            'field_goal_pct': float(team_stats.total_fgm / team_stats.total_fga) if team_stats.total_fga else 0,
            'three_point_pct': float(team_stats.total_3pm / team_stats.total_3pa) if team_stats.total_3pa else 0,
            'free_throw_pct': float(team_stats.total_ftm / team_stats.total_fta) if team_stats.total_fta else 0,
            'assists_per_game': float(team_stats.total_assists / games_played) if team_stats.total_assists else 0,
            'rebounds_per_game': float(team_stats.total_rebounds / games_played) if team_stats.total_rebounds else 0,
            'steals_per_game': float(team_stats.total_steals / games_played) if team_stats.total_steals else 0,
            'blocks_per_game': float(team_stats.total_blocks / games_played) if team_stats.total_blocks else 0,
        }
