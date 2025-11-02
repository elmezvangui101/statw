"""Defensive Impact Estimation Engine.

This module provides advanced defensive impact metrics calculation using
available proxy data, with graceful handling of missing lineup data and
confidence level estimation for all estimates.
"""
from typing import Dict, List, Optional, Tuple, Any
from decimal import Decimal
from dataclasses import dataclass
from enum import Enum
import logging
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, text
from sqlalchemy.orm import joinedload

from app.models.database import (
    Player, PlayerStats, Team, Game, ShotChartData, 
    PlayByPlay
)

logger = logging.getLogger(__name__)


class ConfidenceLevel(Enum):
    """Confidence levels for estimates."""
    VERY_HIGH = "very_high"    # >95% confidence
    HIGH = "high"              # 85-95% confidence  
    MEDIUM = "medium"          # 70-85% confidence
    LOW = "low"                # 50-70% confidence
    VERY_LOW = "very_low"      # <50% confidence


@dataclass
class DefensiveImpactMetrics:
    """Defensive impact metrics with confidence levels."""
    # Core defensive metrics
    opponent_fg_pct_differential: Optional[float] = None
    defensive_rebound_rate: Optional[float] = None
    steal_rate: Optional[float] = None
    block_rate: Optional[float] = None
    defensive_box_plus_minus: Optional[float] = None
    
    # Confidence levels for each metric
    fg_diff_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    rebound_rate_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    steal_rate_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    block_rate_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    dbpm_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    
    # Sample size and data quality metrics
    games_played: int = 0
    total_minutes: float = 0.0
    defensive_possessions: int = 0
    
    # Metadata
    season: int = 0
    calculation_date: Optional[str] = None


class DefensiveImpactEstimator:
    """Advanced defensive impact estimation engine."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self._confidence_thresholds = {
            'very_high': 0.95,
            'high': 0.85,
            'medium': 0.70,
            'low': 0.50,
            'very_low': 0.0
        }
    
    async def calculate_defensive_impact(
        self,
        player_id: int,
        season: int,
        min_games: int = 5
    ) -> DefensiveImpactMetrics:
        """Calculate comprehensive defensive impact metrics for a player.
        
        Args:
            player_id: Player ID to analyze
            season: Season year (e.g., 2024)
            min_games: Minimum games threshold for reliable estimates
            
        Returns:
            DefensiveImpactMetrics object with all calculated metrics
        """
        try:
            # Get player basic info and ensure they have enough data
            player_data = await self._get_player_data_summary(player_id, season)
            if not player_data or player_data['games_played'] < min_games:
                logger.warning(
                    f"Player {player_id} has insufficient data: "
                    f"{player_data.get('games_played', 0) if player_data else 0} games"
                )
                return self._create_empty_metrics(season)
            
            # Calculate individual defensive metrics
            fg_diff_data = await self._calculate_opponent_fg_differential(
                player_id, season, player_data
            )
            rebound_data = await self._calculate_defensive_rebound_rate(
                player_id, season, player_data
            )
            steal_data = await self._calculate_steal_rate(
                player_id, season, player_data
            )
            block_data = await self._calculate_block_rate(
                player_id, season, player_data
            )
            dbpm_data = await self._calculate_defensive_box_plus_minus(
                player_id, season, player_data
            )
            
            # Aggregate confidence levels and create final metrics
            metrics = DefensiveImpactMetrics(
                opponent_fg_pct_differential=fg_diff_data.get('value'),
                defensive_rebound_rate=rebound_data.get('rate'),
                steal_rate=steal_data.get('rate'),
                block_rate=block_data.get('rate'),
                defensive_box_plus_minus=dbpm_data.get('dbpm'),
                
                fg_diff_confidence=fg_diff_data.get('confidence'),
                rebound_rate_confidence=rebound_data.get('confidence'),
                steal_rate_confidence=steal_data.get('confidence'),
                block_rate_confidence=block_data.get('confidence'),
                dbpm_confidence=dbpm_data.get('confidence'),
                
                games_played=player_data['games_played'],
                total_minutes=player_data['total_minutes'],
                defensive_possessions=player_data.get('defensive_possessions', 0),
                season=season
            )
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating defensive impact for player {player_id}: {str(e)}")
            return self._create_empty_metrics(season)
    
    async def get_team_defensive_impact(
        self,
        team_id: int,
        season: int,
        min_games: int = 10
    ) -> List[DefensiveImpactMetrics]:
        """Get defensive impact metrics for all players on a team.
        
        Args:
            team_id: Team ID
            season: Season year
            min_games: Minimum games threshold
            
        Returns:
            List of DefensiveImpactMetrics for team players
        """
        try:
            # Get all active players on the team for the season
            players_query = (
                select(Player.id, Player.name)
                .where(
                    and_(
                        Player.team_id == team_id,
                        Player.is_active == True
                    )
                )
            )
            
            players_result = await self.db.execute(players_query)
            team_players = players_result.all()
            
            if not team_players:
                logger.warning(f"No active players found for team {team_id}")
                return []
            
            # Calculate defensive impact for each player
            tasks = [
                self.calculate_defensive_impact(player.id, season, min_games)
                for player in team_players
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter out failed calculations and return only players with data
            valid_metrics = []
            for i, result in enumerate(results):
                if isinstance(result, DefensiveImpactMetrics):
                    result.player_id = team_players[i].id
                    result.player_name = team_players[i].name
                    if result.games_played > 0:
                        valid_metrics.append(result)
            
            # Sort by overall confidence and defensive impact
            valid_metrics.sort(
                key=lambda m: (
                    self._get_confidence_score(m.dbpm_confidence),
                    abs(m.defensive_box_plus_minus or 0)
                ),
                reverse=True
            )
            
            return valid_metrics
            
        except Exception as e:
            logger.error(f"Error calculating team defensive impact for team {team_id}: {str(e)}")
            return []
    
    async def _get_player_data_summary(
        self, 
        player_id: int, 
        season: int
    ) -> Optional[Dict[str, Any]]:
        """Get summary of player data for the season."""
        query = (
            select(
                func.count(PlayerStats.id).label('games_played'),
                func.sum(PlayerStats.minutes_played).label('total_minutes'),
                func.sum(PlayerStats.steals).label('total_steals'),
                func.sum(PlayerStats.blocks).label('total_blocks'),
                func.sum(PlayerStats.defensive_rebounds).label('total_def_rebounds'),
                func.sum(PlayerStats.rebounds).label('total_rebounds'),
                func.avg(PlayerStats.plus_minus).label('avg_plus_minus'),
                # Estimate defensive possessions (approximation)
                func.sum(PlayerStats.minutes_played * 100 / 48).label('estimated_possessions'),
            )
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season,
                    PlayerStats.minutes_played > 0
                )
            )
        )
        
        result = await self.db.execute(query)
        row = result.first()
        
        if not row or row.games_played == 0:
            return None
        
        return {
            'games_played': row.games_played,
            'total_minutes': float(row.total_minutes or 0),
            'total_steals': row.total_steals or 0,
            'total_blocks': row.total_blocks or 0,
            'total_def_rebounds': row.total_def_rebounds or 0,
            'total_rebounds': row.total_rebounds or 0,
            'avg_plus_minus': float(row.avg_plus_minus or 0),
            'defensive_possessions': int(row.estimated_possessions or 0)
        }
    
    async def _calculate_opponent_fg_differential(
        self,
        player_id: int,
        season: int,
        player_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate opponent field goal percentage differential."""
        try:
            # Get team defensive performance when player is on court
            team_stats_query = (
                select(
                    func.avg(PlayerStats.field_goals_made / 
                            func.nullif(PlayerStats.field_goals_attempted, 0)).label('team_fg_pct')
                )
                .join(Player, PlayerStats.player_id == Player.id)
                .where(
                    and_(
                        Player.team_id == (
                            select(Player.team_id)
                            .where(Player.id == player_id)
                            .scalar_subquery()
                        ),
                        PlayerStats.season == season,
                        PlayerStats.minutes_played > 0
                    )
                )
            )
            
            team_result = await self.db.execute(team_stats_query)
            team_fg_pct = team_result.first().team_fg_pct
            
            # Get league average FG% for the season (fallback to recent season)
            league_fg_pct = await self._get_league_fg_average(season)
            
            if not team_fg_pct or not league_fg_pct:
                return {
                    'value': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'Insufficient shot data'
                }
            
            # Calculate differential (negative value = better defense)
            differential = float(league_fg_pct) - float(team_fg_pct)
            
            # Calculate confidence based on sample size and data availability
            confidence = self._calculate_fg_diff_confidence(
                player_data, team_fg_pct, league_fg_pct
            )
            
            return {
                'value': differential,
                'confidence': confidence,
                'team_fg_pct': float(team_fg_pct),
                'league_fg_pct': float(league_fg_pct)
            }
            
        except Exception as e:
            logger.error(f"Error calculating FG differential for player {player_id}: {str(e)}")
            return {
                'value': None,
                'confidence': ConfidenceLevel.VERY_LOW,
                'reason': 'Calculation error'
            }
    
    async def _calculate_defensive_rebound_rate(
        self,
        player_id: int,
        season: int,
        player_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate defensive rebound rate."""
        try:
            if player_data['total_minutes'] < 50:  # Insufficient minutes
                return {
                    'rate': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'Insufficient minutes'
                }
            
            # Get team total defensive rebound opportunities
            team_rebounds_query = (
                select(
                    func.sum(PlayerStats.defensive_rebounds).label('team_def_rebounds'),
                    func.sum(PlayerStats.minutes_played * 100 / 48).label('team_possessions')
                )
                .join(Player, PlayerStats.player_id == Player.id)
                .where(
                    and_(
                        Player.team_id == (
                            select(Player.team_id)
                            .where(Player.id == player_id)
                            .scalar_subquery()
                        ),
                        PlayerStats.season == season,
                        PlayerStats.minutes_played > 0
                    )
                )
            )
            
            team_result = await self.db.execute(team_rebounds_query)
            team_data = team_result.first()
            
            if not team_data or team_data.team_possessions == 0:
                return {
                    'rate': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'No team data available'
                }
            
            # Calculate individual defensive rebound rate
            # Defensive Rebound Rate = Player DR / Team DR opportunities per minute
            player_dr_per_minute = (
                player_data['total_def_rebounds'] / player_data['total_minutes']
            )
            team_dr_per_minute = (
                team_data.team_def_rebounds / team_data.team_possessions
            )
            
            if team_dr_per_minute == 0:
                return {
                    'rate': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'No team defensive rebounds'
                }
            
            # Rate represents percentage of team defensive rebounds
            rate = (player_dr_per_minute / team_dr_per_minute) * 100
            
            # Calculate confidence based on sample size
            confidence = self._calculate_rebound_confidence(
                player_data['total_minutes'],
                player_data['total_def_rebounds']
            )
            
            return {
                'rate': rate,
                'confidence': confidence,
                'player_dr_per_min': player_dr_per_minute,
                'team_dr_per_min': team_dr_per_minute
            }
            
        except Exception as e:
            logger.error(f"Error calculating defensive rebound rate for player {player_id}: {str(e)}")
            return {
                'rate': None,
                'confidence': ConfidenceLevel.VERY_LOW,
                'reason': 'Calculation error'
            }
    
    async def _calculate_steal_rate(
        self,
        player_id: int,
        season: int,
        player_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate steal rate (steals per 100 possessions)."""
        try:
            if player_data['total_minutes'] < 50:
                return {
                    'rate': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'Insufficient minutes'
                }
            
            # Calculate steals per 100 possessions
            steals_per_minute = player_data['total_steals'] / player_data['total_minutes']
            steals_per_100 = steals_per_minute * 100
            
            # Calculate confidence based on steals and minutes
            confidence = self._calculate_steal_block_confidence(
                player_data['total_steals'],
                player_data['total_minutes']
            )
            
            return {
                'rate': steals_per_100,
                'confidence': confidence,
                'steals_per_minute': steals_per_minute
            }
            
        except Exception as e:
            logger.error(f"Error calculating steal rate for player {player_id}: {str(e)}")
            return {
                'rate': None,
                'confidence': ConfidenceLevel.VERY_LOW,
                'reason': 'Calculation error'
            }
    
    async def _calculate_block_rate(
        self,
        player_id: int,
        season: int,
        player_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate block rate (blocks per 100 possessions)."""
        try:
            if player_data['total_minutes'] < 50:
                return {
                    'rate': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'Insufficient minutes'
                }
            
            # Calculate blocks per 100 possessions
            blocks_per_minute = player_data['total_blocks'] / player_data['total_minutes']
            blocks_per_100 = blocks_per_minute * 100
            
            # Calculate confidence based on blocks and minutes
            confidence = self._calculate_steal_block_confidence(
                player_data['total_blocks'],
                player_data['total_minutes']
            )
            
            return {
                'rate': blocks_per_100,
                'confidence': confidence,
                'blocks_per_minute': blocks_per_minute
            }
            
        except Exception as e:
            logger.error(f"Error calculating block rate for player {player_id}: {str(e)}")
            return {
                'rate': None,
                'confidence': ConfidenceLevel.VERY_LOW,
                'reason': 'Calculation error'
            }
    
    async def _calculate_defensive_box_plus_minus(
        self,
        player_id: int,
        season: int,
        player_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate defensive box plus-minus (DBPM) using available proxy data."""
        try:
            # If we have direct DBPM data from PlayerStats, use that
            dbpm_query = (
                select(func.avg(PlayerStats.box_plus_minus))
                .where(
                    and_(
                        PlayerStats.player_id == player_id,
                        PlayerStats.season == season,
                        PlayerStats.box_plus_minus.isnot(None)
                    )
                )
            )
            
            dbpm_result = await self.db.execute(dbpm_query)
            direct_dbpm = dbpm_result.first()[0]
            
            if direct_dbpm is not None:
                # Use direct DBPM data with confidence based on games played
                confidence = self._calculate_dbpm_confidence(player_data['games_played'])
                return {
                    'dbpm': float(direct_dbpm),
                    'confidence': confidence,
                    'method': 'direct'
                }
            
            # Calculate proxy DBPM using available metrics
            if player_data['total_minutes'] < 100:
                return {
                    'dbpm': None,
                    'confidence': ConfidenceLevel.VERY_LOW,
                    'reason': 'Insufficient minutes for proxy calculation'
                }
            
            # Proxy DBPM calculation based on defensive components
            # Normalize each component and weight appropriately
            steal_component = (player_data['total_steals'] / player_data['total_minutes']) * 2.0
            block_component = (player_data['total_blocks'] / player_data['total_minutes']) * 1.5
            rebound_component = (player_data['total_def_rebounds'] / player_data['total_minutes']) * 0.5
            
            # Base on plus-minus with defensive adjustment
            base_pm = player_data['avg_plus_minus']
            defensive_adjustment = steal_component + block_component + rebound_component
            
            # Proxy DBPM (simplified calculation)
            proxy_dbpm = base_pm * 0.6 + defensive_adjustment
            
            confidence = self._calculate_proxy_dbpm_confidence(
                player_data['games_played'],
                player_data['total_minutes'],
                player_data['total_steals'],
                player_data['total_blocks']
            )
            
            return {
                'dbpm': proxy_dbpm,
                'confidence': confidence,
                'method': 'proxy',
                'components': {
                    'base_pm': base_pm,
                    'steal_component': steal_component,
                    'block_component': block_component,
                    'rebound_component': rebound_component
                }
            }
            
        except Exception as e:
            logger.error(f"Error calculating DBPM for player {player_id}: {str(e)}")
            return {
                'dbpm': None,
                'confidence': ConfidenceLevel.VERY_LOW,
                'reason': 'Calculation error'
            }
    
    async def _get_league_fg_average(self, season: int) -> Optional[float]:
        """Get league average field goal percentage for the season."""
        try:
            query = (
                select(
                    func.avg(
                        PlayerStats.field_goals_made / 
                        func.nullif(PlayerStats.field_goals_attempted, 0)
                    )
                )
                .where(
                    and_(
                        PlayerStats.season == season,
                        PlayerStats.field_goals_attempted > 0,
                        PlayerStats.minutes_played > 0
                    )
                )
            )
            
            result = await self.db.execute(query)
            return result.first()[0]
            
        except Exception as e:
            logger.error(f"Error getting league FG average for season {season}: {str(e)}")
            return None
    
    def _calculate_fg_diff_confidence(
        self,
        player_data: Dict[str, Any],
        team_fg_pct: float,
        league_fg_pct: float
    ) -> ConfidenceLevel:
        """Calculate confidence level for FG differential estimate."""
        games = player_data['games_played']
        minutes = player_data['total_minutes']
        
        # Base confidence on sample size
        if games >= 30 and minutes >= 600:
            return ConfidenceLevel.HIGH
        elif games >= 20 and minutes >= 400:
            return ConfidenceLevel.MEDIUM
        elif games >= 10 and minutes >= 200:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _calculate_rebound_confidence(
        self,
        minutes: float,
        total_rebounds: int
    ) -> ConfidenceLevel:
        """Calculate confidence level for defensive rebound rate."""
        if minutes >= 500 and total_rebounds >= 50:
            return ConfidenceLevel.HIGH
        elif minutes >= 300 and total_rebounds >= 30:
            return ConfidenceLevel.MEDIUM
        elif minutes >= 100 and total_rebounds >= 10:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _calculate_steal_block_confidence(
        self,
        count: int,
        minutes: float
    ) -> ConfidenceLevel:
        """Calculate confidence level for steal/block rates."""
        if minutes >= 500 and count >= 25:
            return ConfidenceLevel.HIGH
        elif minutes >= 300 and count >= 15:
            return ConfidenceLevel.MEDIUM
        elif minutes >= 100 and count >= 5:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _calculate_dbpm_confidence(self, games_played: int) -> ConfidenceLevel:
        """Calculate confidence level for direct DBPM."""
        if games_played >= 30:
            return ConfidenceLevel.HIGH
        elif games_played >= 20:
            return ConfidenceLevel.MEDIUM
        elif games_played >= 10:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _calculate_proxy_dbpm_confidence(
        self,
        games: int,
        minutes: float,
        steals: int,
        blocks: int
    ) -> ConfidenceLevel:
        """Calculate confidence level for proxy DBPM."""
        # More stringent requirements for proxy calculations
        if games >= 30 and minutes >= 600 and (steals + blocks) >= 40:
            return ConfidenceLevel.MEDIUM
        elif games >= 20 and minutes >= 400 and (steals + blocks) >= 25:
            return ConfidenceLevel.LOW
        elif games >= 10 and minutes >= 200 and (steals + blocks) >= 10:
            return ConfidenceLevel.VERY_LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _get_confidence_score(self, confidence: ConfidenceLevel) -> float:
        """Convert confidence level to numeric score for sorting."""
        scores = {
            ConfidenceLevel.VERY_HIGH: 5.0,
            ConfidenceLevel.HIGH: 4.0,
            ConfidenceLevel.MEDIUM: 3.0,
            ConfidenceLevel.LOW: 2.0,
            ConfidenceLevel.VERY_LOW: 1.0
        }
        return scores.get(confidence, 1.0)
    
    def _create_empty_metrics(self, season: int) -> DefensiveImpactMetrics:
        """Create empty metrics object with proper defaults."""
        return DefensiveImpactMetrics(season=season)


# Convenience functions for easy usage
async def calculate_player_defensive_impact(
    db: AsyncSession,
    player_id: int,
    season: int,
    min_games: int = 5
) -> DefensiveImpactMetrics:
    """Convenience function to calculate defensive impact for a player."""
    estimator = DefensiveImpactEstimator(db)
    return await estimator.calculate_defensive_impact(player_id, season, min_games)


async def get_team_defensive_impact(
    db: AsyncSession,
    team_id: int,
    season: int,
    min_games: int = 10
) -> List[DefensiveImpactMetrics]:
    """Convenience function to get team defensive impact metrics."""
    estimator = DefensiveImpactEstimator(db)
    return await estimator.get_team_defensive_impact(team_id, season, min_games)


# Export main classes and functions
__all__ = [
    'DefensiveImpactEstimator',
    'DefensiveImpactMetrics',
    'ConfidenceLevel',
    'calculate_player_defensive_impact',
    'get_team_defensive_impact'
]