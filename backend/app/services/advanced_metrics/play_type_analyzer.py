"""Play Type Efficiency Analyzer for advanced basketball analytics."""
import re
import statistics
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from enum import Enum
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import joinedload

from app.models.database import PlayByPlay, Player, Team, PlayerStats, Game


class PlayType(Enum):
    """Basketball play types for analysis."""
    TRANSITION = "transition"
    PICK_AND_ROLL = "pick_and_roll"
    ISOLATION = "isolation"
    POST_UP = "post_up"
    SPOT_UP = "spot_up"
    CUT = "cut"


class PlayTypePattern:
    """Text pattern matching for play types."""
    
    @staticmethod
    def get_transition_patterns() -> List[str]:
        """Patterns for transition plays (<8 sec possessions)."""
        return [
            r"fast break\s+(layup|layins|dunk|shot|score)",
            r"transition\s+(offense|score|layup|shot|dunk)",
            r"fastbreak",
            r"breakaway",
            r"outlet.*fast",
            r"steal.*fast",
            r"rebound.*fast",
            r"steal.*break",
            r"fast.*breakaway",
            r"quick\s+(score|layup|shot)",
            r"immediate\s+(score|layup)",
            r"run\s+(fast|quick)",
        ]
    
    @staticmethod
    def get_pick_and_roll_patterns() -> List[str]:
        """Patterns for pick and roll plays."""
        return [
            r"pick and roll",
            r"pick-and-roll",
            r"screen",
            r"screens",
            r"roll",
            r"rolls",
            r"pop",
            r"pops",
            r"pick",
            r"picks",
            r"screen.*roll",
            r"hedge",
            r"blitz",
            r"ice",
            r"show",
        ]
    
    @staticmethod
    def get_isolation_patterns() -> List[str]:
        """Patterns for isolation plays (>3 sec dribble)."""
        return [
            r"isolation",
            r"iso",
            r"one-on-one",
            r"one on one",
            r"fancy",
            r"crossover",
            r"hesitation",
            r"behind back",
            r"spin move",
            r"step back",
            r"pull up",
            r"size up",
            r"drive.*isolation",
            r"create",
            r"creates",
            r"creates shot",
            r"creates opportunity",
        ]
    
    @staticmethod
    def get_post_up_patterns() -> List[str]:
        """Patterns for post-up plays (<5 ft shots)."""
        return [
            r"post up",
            r"post-up",
            r"back down",
            r"back-to-basket",
            r"in the paint",
            r"low post",
            r"near basket",
            r"close shot",
            r"layup(?!\s+for)",  # Exclude "layup for" which might be a cut
            r"dunk(?!\s+for)(?!\s+cut)",  # Exclude "dunk for" or "dunk cut"
            r"hook shot",
            r"turnaround",
            r"fadeaway",
            r"baseline(?!\s+cut)",
            r"elbow",
            r"in the lane",
            r"around rim",
            r"at rim",
        ]
    
    @staticmethod
    def get_spot_up_patterns() -> List[str]:
        """Patterns for spot-up plays (catch-and-shoot 3PT)."""
        return [
            r"spot up",
            r"spot-up",
            r"catch.*shoot",
            r"catch and shoot",
            r"wide open",
            r"3-pointer",
            r"3 point",
            r"three point",
            r"three-pointer",
            r"corner 3",
            r"wing 3",
            r"top 3",
            r"kick out.*3",
            r"pass.*3",
            r"dribble.*3",
            r"set.*shot",
        ]
    
    @staticmethod
    def get_cut_patterns() -> List[str]:
        """Patterns for cut plays (movement receives pass)."""
        return [
            r"cut",
            r"cuts",
            r"cuts to",
            r"cuts through",
            r"backdoor",
            r"back-door",
            r"l-cut",
            r"v-cut",
            r"flare cut",
            r"curl",
            r"relocate",
            r"relocates",
            r"move.*receive",
            r"movement.*receive",
            r"drives.*lane",
            r"drives.*paint",
        ]
    
    @classmethod
    def get_patterns_for_type(cls, play_type: PlayType) -> List[str]:
        """Get patterns for specific play type."""
        method_name = f"get_{play_type.value}_patterns"
        return getattr(cls, method_name)()
    
    @classmethod
    def match_play_type(cls, description: str, play_type: PlayType) -> bool:
        """Check if description matches play type patterns."""
        if not description:
            return False
        
        description_lower = description.lower()
        patterns = cls.get_patterns_for_type(play_type)
        
        for pattern in patterns:
            if re.search(pattern, description_lower):
                return True
        
        return False


class PlayTypeAnalyzer:
    """Analyzes play type efficiency and frequency."""
    
    def __init__(self, db: AsyncSession):
        """Initialize analyzer with database session."""
        self.db = db
        self.pattern_matcher = PlayTypePattern()
    
    async def analyze_player_play_types(
        self,
        player_id: int,
        season: int,
        min_possessions: int = 50
    ) -> Dict:
        """Analyze player's play type performance."""
        
        # Get player's possessions for the season
        possessions_query = (
            select(
                PlayByPlay.id,
                PlayByPlay.description,
                PlayByPlay.play_data,
                PlayByPlay.time_remaining,
                Game.home_score,
                Game.away_score,
                PlayByPlay.home_score.label('pbp_home_score'),
                PlayByPlay.away_score.label('pbp_away_score'),
            )
            .join(Game, PlayByPlay.game_id == Game.id)
            .where(
                and_(
                    PlayByPlay.player_id == player_id,
                    Game.season == season,
                    PlayByPlay.description.isnot(None),
                )
            )
            .order_by(Game.id, PlayByPlay.id)
        )
        
        result = await self.db.execute(possessions_query)
        possessions = result.all()
        
        if len(possessions) < min_possessions:
            return {}
        
        # Categorize possessions by play type
        play_type_data = {}
        for play_type in PlayType:
            play_type_data[play_type.value] = {
                'possessions': 0,
                'points': 0,
                'successful_plays': []
            }
        
        # Categorize each possession
        for possession in possessions:
            play_type = self._categorize_possession(possession)
            if play_type:
                play_data = play_type_data[play_type.value]
                play_data['possessions'] += 1
                
                # Calculate points from play
                points = self._calculate_possession_points(possession)
                if points > 0:
                    play_data['points'] += points
                    play_data['successful_plays'].append({
                        'possession_id': possession.id,
                        'description': possession.description,
                        'points': points,
                        'time': possession.time_remaining
                    })
        
        # Calculate efficiency metrics
        total_possessions = len(possessions)
        results = {}
        
        for play_type, data in play_type_data.items():
            if data['possessions'] > 0:
                frequency = (data['possessions'] / total_possessions) * 100
                efficiency = data['points'] / data['possessions']
                
                results[play_type] = {
                    'frequency_percent': round(frequency, 2),
                    'possessions': data['possessions'],
                    'points_per_possession': round(efficiency, 3),
                    'total_points': data['points'],
                    'successful_plays_count': len(data['successful_plays']),
                    'play_types': {
                        'frequency': 'high' if frequency > 15 else 'medium' if frequency > 8 else 'low',
                        'efficiency': 'elite' if efficiency > 1.2 else 'good' if efficiency > 1.0 else 'average' if efficiency > 0.8 else 'poor'
                    }
                }
        
        return results
    
    async def analyze_team_play_types(
        self,
        team_id: int,
        season: int,
        opponent_id: Optional[int] = None,
        min_possessions: int = 100
    ) -> Dict:
        """Analyze team's play type performance."""
        
        # Build query for team's possessions
        query_conditions = [
            PlayByPlay.team_id == team_id,
            Game.season == season,
            PlayByPlay.description.isnot(None)
        ]
        
        if opponent_id:
            query_conditions.extend([
                or_(
                    Game.home_team_id == opponent_id,
                    Game.away_team_id == opponent_id
                )
            ])
        
        possessions_query = (
            select(
                PlayByPlay.id,
                PlayByPlay.description,
                PlayByPlay.play_data,
                PlayByPlay.time_remaining,
                PlayByPlay.home_score,
                PlayByPlay.away_score,
            )
            .join(Game, PlayByPlay.game_id == Game.id)
            .where(and_(*query_conditions))
            .order_by(Game.id, PlayByPlay.id)
        )
        
        result = await self.db.execute(possessions_query)
        possessions = result.all()
        
        if len(possessions) < min_possessions:
            return {}
        
        # Analyze play types (same logic as player analysis)
        return await self._analyze_possessions_by_play_type(possessions)
    
    async def get_play_type_percentiles(
        self,
        play_type: str,
        season: int,
        position: Optional[str] = None
    ) -> Dict:
        """Get percentile rankings for play type performance."""
        
        # Get all players with sufficient possessions for the play type
        query = (
            select(
                Player.id,
                Player.name,
                Player.position,
                Team.abbreviation.label('team_abbreviation'),
            )
            .join(PlayerStats, Player.id == PlayerStats.player_id)
            .join(Team, Player.team_id == Team.id)
            .where(
                and_(
                    PlayerStats.season == season,
                    Player.is_active == True
                )
            )
            .group_by(Player.id, Player.name, Player.position, Team.abbreviation)
            .having(func.count(PlayerStats.id) >= 10)  # Min 10 games
        )
        
        if position:
            query = query.where(Player.position == position)
        
        result = await self.db.execute(query)
        players = result.all()
        
        # Analyze each player for the specific play type
        player_performance = []
        
        for player in players:
            play_type_data = await self.analyze_player_play_types(
                player.id,
                season,
                min_possessions=20
            )
            
            if play_type in play_type_data:
                performance = play_type_data[play_type]
                player_performance.append({
                    'player_id': player.id,
                    'player_name': player.name,
                    'position': player.position,
                    'team': player.team_abbreviation,
                    'frequency_percent': performance['frequency_percent'],
                    'efficiency': performance['points_per_possession'],
                    'possessions': performance['possessions']
                })
        
        if not player_performance:
            return {}
        
        # Calculate percentiles
        frequencies = [p['frequency_percent'] for p in player_performance]
        efficiencies = [p['efficiency'] for p in player_performance]
        
        # Calculate percentile rankings
        for player in player_performance:
            frequency_percentile = self._calculate_percentile(
                player['frequency_percent'],
                frequencies
            )
            efficiency_percentile = self._calculate_percentile(
                player['efficiency'],
                efficiencies
            )
            
            player.update({
                'frequency_percentile': round(frequency_percentile, 1),
                'efficiency_percentile': round(efficiency_percentile, 1),
                'overall_percentile': round((frequency_percentile + efficiency_percentile) / 2, 1)
            })
        
        # Sort by overall percentile
        player_performance.sort(key=lambda x: x['overall_percentile'], reverse=True)
        
        return {
            'play_type': play_type,
            'position': position,
            'season': season,
            'total_players': len(player_performance),
            'percentiles': {
                '90th': self._get_percentile_value(player_performance, 90),
                '75th': self._get_percentile_value(player_performance, 75),
                '50th': self._get_percentile_value(player_performance, 50),
                '25th': self._get_percentile_value(player_performance, 25),
                '10th': self._get_percentile_value(player_performance, 10),
            },
            'leaderboard': player_performance[:20]  # Top 20 players
        }
    
    async def get_matchup_analysis(
        self,
        player_id: int,
        opponent_team_id: int,
        season: int
    ) -> Dict:
        """Analyze player's performance against specific defensive schemes."""
        
        # Get player's possessions against specific opponent
        possessions_query = (
            select(PlayByPlay)
            .join(Game, PlayByPlay.game_id == Game.id)
            .where(
                and_(
                    PlayByPlay.player_id == player_id,
                    Game.season == season,
                    or_(
                        Game.home_team_id == opponent_team_id,
                        Game.away_team_id == opponent_team_id
                    ),
                    PlayByPlay.description.isnot(None)
                )
            )
        )
        
        result = await self.db.execute(possessions_query)
        possessions = result.scalars().all()
        
        if not possessions:
            return {}
        
        # Analyze possessions
        analysis = await self._analyze_possessions_by_play_type(possessions)
        
        # Get season averages for comparison
        season_analysis = await self.analyze_player_play_types(player_id, season)
        
        # Calculate differential
        comparison = {}
        for play_type in analysis:
            if play_type in season_analysis:
                freq_diff = (
                    analysis[play_type]['frequency_percent'] - 
                    season_analysis[play_type]['frequency_percent']
                )
                eff_diff = (
                    analysis[play_type]['points_per_possession'] - 
                    season_analysis[play_type]['points_per_possession']
                )
                
                comparison[play_type] = {
                    'frequency_vs_season': round(freq_diff, 2),
                    'efficiency_vs_season': round(eff_diff, 3),
                    'usage_change': 'increased' if freq_diff > 2 else 'decreased' if freq_diff < -2 else 'stable',
                    'efficiency_change': 'improved' if eff_diff > 0.1 else 'declined' if eff_diff < -0.1 else 'consistent'
                }
        
        return {
            'opponent_team_id': opponent_team_id,
            'total_possessions': len(possessions),
            'play_type_breakdown': analysis,
            'season_comparison': comparison
        }
    
    def _categorize_possession(self, possession) -> Optional[PlayType]:
        """Categorize a possession into a play type."""
        description = possession.description or ""
        
        # Order matters: more specific patterns first
        # Check in order of specificity
        if self.pattern_matcher.match_play_type(description, PlayType.CUT):
            return PlayType.CUT
        elif self.pattern_matcher.match_play_type(description, PlayType.SPOT_UP):
            return PlayType.SPOT_UP
        elif self.pattern_matcher.match_play_type(description, PlayType.PICK_AND_ROLL):
            return PlayType.PICK_AND_ROLL
        elif self.pattern_matcher.match_play_type(description, PlayType.ISOLATION):
            return PlayType.ISOLATION
        elif self.pattern_matcher.match_play_type(description, PlayType.POST_UP):
            return PlayType.POST_UP
        elif self.pattern_matcher.match_play_type(description, PlayType.TRANSITION):
            return PlayType.TRANSITION
        
        return None
    
    def _calculate_possession_points(self, possession) -> int:
        """Calculate points scored on a possession."""
        # Extract points from play_data or calculate from score differentials
        play_data = possession.play_data or {}
        
        # Try to get points from play_data first
        if 'points' in play_data:
            return play_data['points']
        
        # Fall back to score calculation
        if hasattr(possession, 'pbp_home_score') and hasattr(possession, 'pbp_away_score'):
            # This would require more sophisticated logic to determine scoring
            # For now, return 0 (missed shot) or 1-3 (made shot based on description)
            description = (possession.description or "").lower()
            
            if any(word in description for word in ['miss', 'block', 'steal']):
                return 0
            elif any(word in description for word in ['3', 'three']):
                return 3
            elif any(word in description for word in ['free throw', 'ft']):
                return 1
            else:
                return 2  # Assume 2-point field goal
        
        return 0
    
    async def _analyze_possessions_by_play_type(self, possessions: List) -> Dict:
        """Analyze list of possessions by play type."""
        play_type_data = {}
        
        # Initialize play type data
        for play_type in PlayType:
            play_type_data[play_type.value] = {
                'possessions': 0,
                'points': 0,
                'successful_plays': []
            }
        
        total_possessions = len(possessions)
        
        # Categorize possessions
        for possession in possessions:
            play_type = self._categorize_possession(possession)
            if play_type:
                play_data = play_type_data[play_type.value]
                play_data['possessions'] += 1
                
                points = self._calculate_possession_points(possession)
                if points > 0:
                    play_data['points'] += points
                    play_data['successful_plays'].append({
                        'description': possession.description,
                        'points': points
                    })
        
        # Calculate metrics
        results = {}
        for play_type, data in play_type_data.items():
            if data['possessions'] > 0:
                frequency = (data['possessions'] / total_possessions) * 100
                efficiency = data['points'] / data['possessions']
                
                results[play_type] = {
                    'frequency_percent': round(frequency, 2),
                    'possessions': data['possessions'],
                    'points_per_possession': round(efficiency, 3),
                    'total_points': data['points'],
                    'success_rate': round(len(data['successful_plays']) / data['possessions'] * 100, 2)
                }
        
        return results
    
    def _calculate_percentile(self, value: float, data: List[float]) -> float:
        """Calculate percentile ranking for a value in a dataset."""
        if not data:
            return 0.0
        
        sorted_data = sorted(data)
        below_count = sum(1 for x in sorted_data if x < value)
        equal_count = sum(1 for x in sorted_data if x == value)
        
        return ((below_count + 0.5 * equal_count) / len(sorted_data)) * 100
    
    def _get_percentile_value(self, data: List[Dict], percentile: float) -> Dict:
        """Get value at specified percentile."""
        if not data:
            return {}
        
        # Sort by efficiency for this calculation
        sorted_data = sorted(data, key=lambda x: x['efficiency'])
        index = int((percentile / 100) * len(sorted_data))
        
        if index >= len(sorted_data):
            index = len(sorted_data) - 1
        
        return {
            'frequency': round(sorted_data[index]['frequency_percent'], 2),
            'efficiency': round(sorted_data[index]['efficiency'], 3)
        }