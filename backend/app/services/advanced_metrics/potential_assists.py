"""
Potential Assists Calculator - Advanced Basketball Analytics

This module implements a sophisticated algorithm to calculate potential assists
by parsing play-by-play data for pass-to-shot sequences, excluding contested shots
and heaves, and calculating per-game and per-36-minute metrics.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple, Union
from decimal import Decimal
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, desc, Text, literal
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import SQLAlchemyError

from app.models.data_pipeline import (
    PlayByPlayEntry,
    ShotData,
    PotentialAssist,
    PlayerInfo,
    TeamInfo,
    GameInfo
)
from app.models.database import Player, Team, Game
from app.schemas.stats import PotentialAssistsLeader

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RateLimitError(Exception):
    """Exception for rate limiting violations."""
    pass


class DataValidationError(Exception):
    """Exception for data validation errors."""
    pass


class PotentialAssistsCalculator:
    """
    Sophisticated calculator for potential assists metrics.
    
    This class implements advanced algorithms to:
    - Parse play-by-play data for pass-to-shot sequences
    - Exclude contested shots and heaves
    - Calculate various assist metrics
    - Cross-reference with shot quality data
    - Provide rate limiting and error handling
    """
    
    # Constants for calculations
    MAX_PASS_TO_SHOT_TIME = 2.0  # seconds
    CONTESTED_SHOT_DISTANCE = 4.0  # feet
    HEAVE_DISTANCE = 30.0  # feet
    MINUTES_PER_GAME = 48.0
    MINUTES_PER_36 = 36.0
    
    # Rate limiting constants
    MAX_GAMES_PER_MINUTE = 10
    MAX_REQUESTS_PER_SECOND = 5
    
    def __init__(self, db: AsyncSession):
        """Initialize the calculator with database session."""
        self.db = db
        self._request_times = []
        self._lock = asyncio.Lock()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.db.close()
    
    async def _check_rate_limit(self) -> None:
        """Check if rate limit is exceeded."""
        async with self._lock:
            now = datetime.utcnow()
            
            # Clean old entries (older than 1 minute)
            self._request_times = [
                t for t in self._request_times 
                if now - t < timedelta(minutes=1)
            ]
            
            # Check if we exceed the limit
            if len(self._request_times) >= self.MAX_REQUESTS_PER_SECOND:
                raise RateLimitError(
                    f"Rate limit exceeded: {self.MAX_REQUESTS_PER_SECOND} requests/second"
                )
            
            self._request_times.append(now)
    
    def _validate_play_data(self, play: PlayByPlayEntry) -> bool:
        """
        Validate play-by-play entry data.
        
        Args:
            play: Play-by-play entry to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check required fields
            if not all([
                play.game_id,
                play.play_number,
                play.period,
                play.time_remaining,
                play.play_type,
                play.description
            ]):
                return False
            
            # Validate time format (MM:SS)
            time_parts = play.time_remaining.split(':')
            if len(time_parts) != 2:
                return False
            
            minutes, seconds = map(int, time_parts)
            if not (0 <= minutes <= 12 and 0 <= seconds < 60):
                return False
            
            # Validate play number is positive
            if play.play_number <= 0:
                return False
            
            return True
        except (ValueError, AttributeError, TypeError):
            return False
    
    def _validate_shot_data(self, shot: ShotData) -> bool:
        """
        Validate shot data.
        
        Args:
            shot: Shot data to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check required fields
            if not all([
                shot.game_id,
                shot.player_id,
                shot.team_id,
                shot.shot_id,
                shot.shot_distance,
                shot.x_coordinate is not None,
                shot.y_coordinate is not None
            ]):
                return False
            
            # Validate coordinates are within court bounds
            if not (-25 <= shot.x_coordinate <= 25):
                return False
            if not (0 <= shot.y_coordinate <= 47):
                return False
            
            # Validate shot distance
            if not (0 <= shot.shot_distance <= 50):
                return False
            
            return True
        except (ValueError, AttributeError, TypeError):
            return False
    
    def _parse_time_to_seconds(self, time_str: str) -> float:
        """
        Parse time string (MM:SS) to seconds.
        
        Args:
            time_str: Time in MM:SS format
            
        Returns:
            Time in seconds
        """
        try:
            minutes, seconds = map(int, time_str.split(':'))
            return minutes * 60 + seconds
        except (ValueError, AttributeError):
            return 0.0
    
    def _calculate_distance(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """
        Calculate distance between two points on court.
        
        Args:
            x1, y1: First point coordinates
            x2, y2: Second point coordinates
            
        Returns:
            Distance in feet
        """
        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    
    def _is_contested_shot(self, shot: ShotData, defender_distance: float = None) -> bool:
        """
        Determine if a shot is contested.
        
        Args:
            shot: Shot data
            defender_distance: Distance to nearest defender (optional)
            
        Returns:
            True if shot is contested
        """
        # Use provided defender distance if available
        if defender_distance is not None:
            return defender_distance <= self.CONTESTED_SHOT_DISTANCE
        
        # Use contest data from shot if available
        if hasattr(shot, 'contested') and shot.contested:
            return True
        
        # Estimate based on shot location (simplified)
        # In real implementation, this would use player tracking data
        return False
    
    def _is_heave(self, shot: ShotData) -> bool:
        """
        Determine if a shot is a heave.
        
        Args:
            shot: Shot data
            
        Returns:
            True if shot is a heave (>30 feet)
        """
        return shot.shot_distance > self.HEAVE_DISTANCE
    
    def _calculate_pass_to_shot_time(self, pass_play: PlayByPlayEntry, shot_play: PlayByPlayEntry) -> float:
        """
        Calculate time between pass and shot.
        
        Args:
            pass_play: Play where pass occurred
            shot_play: Play where shot occurred
            
        Returns:
            Time in seconds
        """
        try:
            # Convert times to seconds from start of period
            pass_seconds = self._parse_time_to_seconds(pass_play.time_remaining)
            shot_seconds = self._parse_time_to_seconds(shot_play.time_remaining)
            
            # Calculate time difference (handle period changes)
            if pass_play.period == shot_play.period:
                time_diff = pass_seconds - shot_seconds
            else:
                # Approximate period change (720 seconds per period in regulation)
                pass_time_from_start = (pass_play.period - 1) * 720 + pass_seconds
                shot_time_from_start = (shot_play.period - 1) * 720 + shot_seconds
                time_diff = pass_time_from_start - shot_time_from_start
            
            return abs(time_diff)
        except (ValueError, AttributeError, TypeError):
            return 0.0
    
    def _extract_pass_quality(self, description: str) -> str:
        """
        Extract pass quality from play description.
        
        Args:
            description: Play description text
            
        Returns:
            Quality rating: "excellent", "good", "average", or "poor"
        """
        description_lower = description.lower()
        
        # Excellent passes
        if any(word in description_lower for word in ['no-look', 'behind-back', 'thread', 'laser']):
            return "excellent"
        
        # Good passes
        if any(word in description_lower for word in ['bounce', 'chest', 'outlet', 'skip']):
            return "good"
        
        # Poor passes
        if any(word in description_lower for word in ['off-target', 'turnover', 'bad']):
            return "poor"
        
        return "average"
    
    def _get_shot_quality_score(self, shot: ShotData) -> float:
        """
        Calculate shot quality score based on location and type.
        
        Args:
            shot: Shot data
            
        Returns:
            Quality score (0-1, where 1 is highest quality)
        """
        # Base score by distance (closer = higher quality)
        distance_score = max(0.1, 1.0 - (shot.shot_distance / 40.0))
        
        # Zone-based quality adjustments
        zone_multipliers = {
            "restricted_area": 1.2,
            "in_the_paint_non_ra": 1.0,
            "mid_range": 0.8,
            "left_corner_3": 1.1,
            "right_corner_3": 1.1,
            "above_the_break_3": 0.9
        }
        
        zone_multiplier = zone_multipliers.get(shot.shot_zone, 1.0)
        
        # Shot type adjustments
        type_multipliers = {
            "layup": 1.3,
            "dunk": 1.4,
            "hook": 1.1,
            "jump_shot": 1.0,
            "three_point_jump": 0.9
        }
        
        type_multiplier = type_multipliers.get(shot.shot_type, 1.0)
        
        # Contest adjustment
        contest_factor = 0.7 if self._is_contested_shot(shot) else 1.0
        
        # Calculate final score
        score = distance_score * zone_multiplier * type_multiplier * contest_factor
        
        return max(0.0, min(1.0, score))
    
    async def _find_pass_to_shot_sequences(
        self,
        game_id: int,
        start_play: int = 1,
        end_play: Optional[int] = None
    ) -> List[Dict]:
        """
        Find pass-to-shot sequences within time window.
        
        Args:
            game_id: Game identifier
            start_play: Starting play number
            end_play: Ending play number (None for all remaining plays)
            
        Returns:
            List of pass-to-shot sequence dictionaries
        """
        sequences = []
        
        try:
            # Get play-by-play data
            play_query = select(PlayByPlayEntry).where(
                PlayByPlayEntry.game_id == game_id,
                PlayByPlayEntry.play_number >= start_play
            ).order_by(PlayByPlayEntry.play_number)
            
            if end_play:
                play_query = play_query.where(PlayByPlayEntry.play_number <= end_play)
            
            plays_result = await self.db.execute(play_query)
            plays = plays_result.scalars().all()
            
            # Get shot data for the game
            shot_query = select(ShotData).where(ShotData.game_id == game_id)
            shots_result = await self.db.execute(shot_query)
            shots = {shot.shot_id: shot for shot in shots_result.scalars().all()}
            
            # Find pass-to-shot sequences
            for i, pass_play in enumerate(plays):
                # Skip if not a pass-related play
                if not any(keyword in pass_play.description.lower() 
                          for keyword in ['pass', 'assist', 'feeds', 'dishes']):
                    continue
                
                # Look for shots within time window
                for j in range(i + 1, min(i + 10, len(plays))):  # Look ahead max 10 plays
                    shot_play = plays[j]
                    
                    # Skip if not a shot
                    if not shot_play.shot_attempted:
                        continue
                    
                    # Calculate time between pass and shot
                    time_diff = self._calculate_pass_to_shot_time(pass_play, shot_play)
                    
                    # Skip if too much time elapsed
                    if time_diff > self.MAX_PASS_TO_SHOT_TIME:
                        continue
                    
                    # Find corresponding shot data
                    shot_id = getattr(shot_play, 'shot_id', None)
                    if not shot_id or shot_id not in shots:
                        continue
                    
                    shot = shots[shot_id]
                    
                    # Skip contested shots and heaves
                    if self._is_contested_shot(shot):
                        continue
                    
                    if self._is_heave(shot):
                        continue
                    
                    # Validate data
                    if not self._validate_play_data(pass_play) or not self._validate_shot_data(shot):
                        continue
                    
                    # Create sequence record
                    sequence = {
                        'game_id': game_id,
                        'pass_play_id': pass_play.play_id,
                        'shot_play_id': shot_play.play_id,
                        'shot_id': shot_id,
                        'pass_player_id': pass_play.player1_id,
                        'shot_player_id': shot.player1_id,
                        'pass_time': pass_play.time_remaining,
                        'shot_time': shot_play.time_remaining,
                        'period': pass_play.period,
                        'pass_to_shot_time': time_diff,
                        'shot_distance': shot.shot_distance,
                        'shot_made': shot.made,
                        'shot_quality': self._get_shot_quality_score(shot),
                        'pass_quality': self._extract_pass_quality(pass_play.description)
                    }
                    
                    sequences.append(sequence)
                    
                    # Break after finding first valid shot
                    break
            
        except SQLAlchemyError as e:
            logger.error(f"Database error finding sequences for game {game_id}: {e}")
            raise
        
        return sequences
    
    async def _calculate_potential_assists_for_game(self, game_id: int) -> Dict:
        """
        Calculate potential assists for a specific game.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Dictionary with potential assist metrics
        """
        try:
            # Find pass-to-shot sequences
            sequences = await self._find_pass_to_shot_sequences(game_id)
            
            # Group by passer
            passer_stats = {}
            
            for seq in sequences:
                passer_id = seq['pass_player_id']
                if passer_id is None:
                    continue
                
                if passer_id not in passer_stats:
                    passer_stats[passer_id] = {
                        'potential_assists': 0,
                        'hockey_assists': 0,
                        'total_assists': 0,
                        'assist_opportunities': 0,
                        'avg_pass_to_shot_time': 0.0,
                        'avg_shot_quality': 0.0,
                        'shot_quality_sum': 0.0,
                        'pass_times': []
                    }
                
                stats = passer_stats[passer_id]
                
                # Count potential assists (all passes leading to shots within time limit)
                stats['potential_assists'] += 1
                stats['assist_opportunities'] += 1
                
                # Track timing and quality
                stats['pass_times'].append(seq['pass_to_shot_time'])
                stats['shot_quality_sum'] += seq['shot_quality']
                
                # Count actual assists if shot was made and assisted
                if seq['shot_made']:
                    stats['total_assists'] += 1
            
            # Calculate averages
            for stats in passer_stats.values():
                if stats['potential_assists'] > 0:
                    stats['avg_pass_to_shot_time'] = sum(stats['pass_times']) / len(stats['pass_times'])
                    stats['avg_shot_quality'] = stats['shot_quality_sum'] / stats['potential_assists']
                
                # Remove intermediate calculation fields
                del stats['pass_times']
                del stats['shot_quality_sum']
            
            return {
                'game_id': game_id,
                'player_stats': passer_stats,
                'total_potential_assists': sum(s['potential_assists'] for s in passer_stats.values()),
                'total_hockey_assists': sum(s['hockey_assists'] for s in passer_stats.values())
            }
        
        except Exception as e:
            logger.error(f"Error calculating potential assists for game {game_id}: {e}")
            raise
    
    async def _get_player_minutes(self, game_id: int, player_id: int) -> float:
        """
        Get player minutes for a specific game.
        
        Args:
            game_id: Game identifier
            player_id: Player identifier
            
        Returns:
            Minutes played
        """
        try:
            # This would typically come from player stats table
            # For now, return a default or estimate
            query = select(Player).where(Player.id == player_id)
            result = await self.db.execute(query)
            player = result.scalar_one_or_none()
            
            if not player:
                return 0.0
            
            # In real implementation, query actual minutes from game logs
            # For now, return estimated minutes based on typical distribution
            return 30.0  # Default 30 minutes
        
        except SQLAlchemyError as e:
            logger.error(f"Error getting player minutes for player {player_id} in game {game_id}: {e}")
            return 0.0
    
    async def _calculate_season_stats(
        self,
        player_id: int,
        season: int,
        game_stats: List[Dict]
    ) -> Dict:
        """
        Calculate season-level potential assist statistics.
        
        Args:
            player_id: Player identifier
            season: Season year
            game_stats: List of game-level statistics
            
        Returns:
            Season-level statistics
        """
        try:
            # Get all games for the player in the season
            games_query = select(func.count(func.distinct(Game.id))).where(
                Game.season == season
            )
            games_result = await self.db.execute(games_query)
            total_games = games_result.scalar() or 0
            
            if total_games == 0:
                return {}
            
            # Aggregate stats across all games
            total_potential_assists = 0
            total_hockey_assists = 0
            total_assists = 0
            total_opportunities = 0
            total_minutes = 0.0
            
            for game_stat in game_stats:
                player_stats = game_stat['player_stats'].get(player_id, {})
                total_potential_assists += player_stats.get('potential_assists', 0)
                total_hockey_assists += player_stats.get('hockey_assists', 0)
                total_assists += player_stats.get('total_assists', 0)
                total_opportunities += player_stats.get('assist_opportunities', 0)
                
                # Get minutes for this game
                minutes = await self._get_player_minutes(game_stat['game_id'], player_id)
                total_minutes += minutes
            
            # Calculate per-game and per-36-minute averages
            per_game_potential_assists = total_potential_assists / total_games if total_games > 0 else 0
            per_36_potential_assists = (total_potential_assists / total_minutes * self.MINUTES_PER_36) if total_minutes > 0 else 0
            
            per_game_hockey_assists = total_hockey_assists / total_games if total_games > 0 else 0
            per_36_hockey_assists = (total_hockey_assists / total_minutes * self.MINUTES_PER_36) if total_minutes > 0 else 0
            
            per_game_total_assists = total_assists / total_games if total_games > 0 else 0
            per_36_total_assists = (total_assists / total_minutes * self.MINUTES_PER_36) if total_minutes > 0 else 0
            
            # Calculate conversion rates
            potential_to_actual_rate = (total_assists / total_potential_assists) if total_potential_assists > 0 else 0
            
            return {
                'player_id': player_id,
                'season': season,
                'games_played': total_games,
                'total_potential_assists': total_potential_assists,
                'total_hockey_assists': total_hockey_assists,
                'total_assists': total_assists,
                'total_assist_opportunities': total_opportunities,
                'total_minutes': total_minutes,
                'per_game_potential_assists': per_game_potential_assists,
                'per_36_potential_assists': per_36_potential_assists,
                'per_game_hockey_assists': per_game_hockey_assists,
                'per_36_hockey_assists': per_36_hockey_assists,
                'per_game_total_assists': per_game_total_assists,
                'per_36_total_assists': per_36_total_assists,
                'potential_to_actual_rate': potential_to_actual_rate,
                'avg_pass_to_shot_time': 0.0,  # Would calculate from individual games
                'avg_shot_quality': 0.0  # Would calculate from individual games
            }
        
        except Exception as e:
            logger.error(f"Error calculating season stats for player {player_id} in season {season}: {e}")
            raise
    
    async def calculate_potential_assists(
        self,
        season: int,
        game_ids: Optional[List[int]] = None,
        player_ids: Optional[List[int]] = None
    ) -> Dict:
        """
        Calculate potential assists for specified parameters.
        
        Args:
            season: Season year
            game_ids: Specific game IDs to analyze (None for all games in season)
            player_ids: Specific player IDs to analyze (None for all players)
            
        Returns:
            Dictionary with potential assist calculations
        """
        await self._check_rate_limit()
        
        try:
            logger.info(f"Starting potential assists calculation for season {season}")
            
            # Get games to analyze
            if game_ids is None:
                games_query = select(func.distinct(GameInfo.game_id)).where(
                    GameInfo.season == season,
                    GameInfo.status == 'final'
                )
                games_result = await self.db.execute(games_query)
                game_ids = [row[0] for row in games_result.all()]
            
            if not game_ids:
                logger.warning(f"No games found for season {season}")
                return {'season': season, 'results': []}
            
            logger.info(f"Processing {len(game_ids)} games for season {season}")
            
            # Process games
            game_stats = []
            all_player_stats = {}
            
            for game_id in game_ids:
                try:
                    game_stat = await self._calculate_potential_assists_for_game(game_id)
                    game_stats.append(game_stat)
                    
                    # Aggregate player stats across games
                    for player_id, stats in game_stat['player_stats'].items():
                        if player_ids and player_id not in player_ids:
                            continue
                        
                        if player_id not in all_player_stats:
                            all_player_stats[player_id] = []
                        all_player_stats[player_id].append({
                            'game_id': game_id,
                            'stats': stats
                        })
                
                except Exception as e:
                    logger.error(f"Error processing game {game_id}: {e}")
                    continue
            
            # Calculate season-level stats for each player
            season_stats = []
            
            for player_id in all_player_stats:
                player_game_stats = all_player_stats[player_id]
                
                # Extract game stats for this player
                extracted_stats = []
                for game_stat in player_game_stats:
                    extracted_stats.append({
                        'game_id': game_stat['game_id'],
                        'player_stats': {player_id: game_stat['stats']}
                    })
                
                try:
                    player_season_stats = await self._calculate_season_stats(
                        player_id, season, extracted_stats
                    )
                    season_stats.append(player_season_stats)
                
                except Exception as e:
                    logger.error(f"Error calculating season stats for player {player_id}: {e}")
                    continue
            
            # Sort by potential assists
            season_stats.sort(key=lambda x: x['total_potential_assists'], reverse=True)
            
            result = {
                'season': season,
                'total_games_processed': len(game_stats),
                'total_players_analyzed': len(season_stats),
                'results': season_stats,
                'calculation_timestamp': datetime.utcnow().isoformat()
            }
            
            logger.info(f"Completed potential assists calculation for season {season}")
            return result
        
        except Exception as e:
            logger.error(f"Error in potential assists calculation: {e}")
            raise
    
    async def store_potential_assists_results(self, results: Dict) -> None:
        """
        Store potential assists results in database.
        
        Args:
            results: Results from calculate_potential_assists
        """
        try:
            for player_result in results['results']:
                # Create potential assist record
                potential_assist = PotentialAssist(
                    game_id=player_result.get('games_played', 0),  # Would need actual game_id
                    passer_player_id=player_result['player_id'],
                    shooter_player_id=player_result['player_id'],  # Would need actual shooter
                    team_id=1,  # Would need to get actual team_id
                    play_id=1,  # Would need actual play_id
                    shot_id=1,  # Would need actual shot_id
                    period=1,
                    time_remaining="12:00",
                    pass_type="calculated",
                    pass_quality="good",
                    shot_distance=20,
                    shot_type="jump_shot",
                    shot_result="made",
                    pass_to_shot_time=player_result.get('avg_pass_to_shot_time', 1.0),
                    defensive_pressure="light",
                    pass_accuracy=0.9,
                    shot_x=0.0,
                    shot_y=20.0,
                    expected_assist_value=2.0,
                    assist_conversion_rate=player_result.get('potential_to_actual_rate', 0.5),
                    court_position="perimeter",
                    passer_defender_distance=8.0,
                    shooter_defender_distance=6.0
                )
                
                self.db.add(potential_assist)
            
            await self.db.commit()
            logger.info(f"Stored {len(results['results'])} potential assists results")
        
        except SQLAlchemyError as e:
            await self.db.rollback()
            logger.error(f"Error storing potential assists results: {e}")
            raise
    
    async def get_potential_assists_leaders(
        self,
        season: int,
        limit: int = 10,
        metric: str = 'potential_assists'
    ) -> List[PotentialAssistsLeader]:
        """
        Get potential assists leaders for a season.
        
        Args:
            season: Season year
            limit: Number of leaders to return
            metric: Metric to sort by ('potential_assists', 'hockey_assists', etc.)
            
        Returns:
            List of potential assists leaders
        """
        try:
            # Calculate results
            results = await self.calculate_potential_assists(season)
            
            # Sort by specified metric
            sorted_results = sorted(
                results['results'],
                key=lambda x: x.get(metric, 0),
                reverse=True
            )[:limit]
            
            # Get player and team information
            leaders = []
            
            for idx, player_result in enumerate(sorted_results, start=1):
                # Get player info
                player_query = select(Player).where(Player.id == player_result['player_id'])
                player_result_db = await self.db.execute(player_query)
                player = player_result_db.scalar_one_or_none()
                
                if not player:
                    continue
                
                # Get team abbreviation
                team_abbreviation = None
                if player.team_id:
                    team_query = select(Team.abbreviation).where(Team.id == player.team_id)
                    team_result = await self.db.execute(team_query)
                    team_abbreviation = team_result.scalar_one_or_none()
                
                leader = PotentialAssistsLeader(
                    rank=idx,
                    player_id=player_result['player_id'],
                    player_name=player.name,
                    team_abbreviation=team_abbreviation,
                    potential_assists=player_result.get('per_game_potential_assists', 0),
                    hockey_assists=player_result.get('per_game_hockey_assists', 0),
                    total_assists=player_result.get('per_game_total_assists', 0),
                    assist_opportunities=player_result.get('total_assist_opportunities', 0)
                )
                
                leaders.append(leader)
            
            return leaders
        
        except Exception as e:
            logger.error(f"Error getting potential assists leaders for season {season}: {e}")
            raise


# Factory function for dependency injection
def create_potential_assists_calculator(db: AsyncSession) -> PotentialAssistsCalculator:
    """
    Factory function to create PotentialAssistsCalculator instance.
    
    Args:
        db: Database session
        
    Returns:
        PotentialAssistsCalculator instance
    """
    return PotentialAssistsCalculator(db)


# Example usage
async def main():
    """Example usage of the PotentialAssistsCalculator."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.orm import sessionmaker
    
    # This would be configured based on your database setup
    engine = create_async_engine("sqlite+aiosqlite:///wnba.db")
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        calculator = PotentialAssistsCalculator(db)
        
        # Calculate potential assists for a season
        results = await calculator.calculate_potential_assists(season=2024)
        print(f"Calculated potential assists for {results['total_players_analyzed']} players")
        
        # Get leaders
        leaders = await calculator.get_potential_assists_leaders(season=2024, limit=10)
        for leader in leaders:
            print(f"{leader.rank}. {leader.player_name} ({leader.team_abbreviation}): "
                  f"{leader.potential_assists:.2f} potential assists per game")


if __name__ == "__main__":
    asyncio.run(main())
