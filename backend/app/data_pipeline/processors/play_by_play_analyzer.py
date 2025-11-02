"""
Advanced Play-by-Play Analyzer for Basketball Data

This module provides comprehensive analysis of play-by-play data to extract
advanced basketball metrics including potential assists, hockey assists,
play type categorization, and efficiency metrics.

Author: Basketball Analytics Team
Created: 2025-10-31
"""

import re
import logging
import time
from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
from collections import defaultdict, deque
import json
import hashlib


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PlayType(Enum):
    """Enumeration of basketball play types."""
    TRANSITION = "transition"
    PICK_AND_ROLL = "pick_and_roll"
    POST_UP = "post_up"
    ISOLATION = "isolation"
    CATCH_AND_SHOOT = "catch_and_shoot"
    DRIVE_AND_KICK = "drive_and_kick"
    UNKNOWN = "unknown"


class ShotType(Enum):
    """Enumeration of shot types for analysis."""
    MID_RANGE = "mid_range"
    THREE_POINTER = "three_pointer"
    LAYUP = "layup"
    DUNK = "dunk"
    FREE_THROW = "free_throw"
    POST_UP_SHOT = "post_up_shot"
    PNR_SHOT = "pnr_shot"
    UNKNOWN = "unknown"


@dataclass
class PlayEvent:
    """Represents a single play event in the game."""
    event_id: str
    game_id: str
    period: int
    time_remaining: str
    time_seconds: float
    team: str
    player: Optional[str]
    event_type: str
    description: str
    x_coord: Optional[float] = None
    y_coord: Optional[float] = None
    shot_clock: Optional[float] = None
    confidence_score: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PotentialAssist:
    """Represents a potential assist opportunity."""
    passer_id: str
    receiver_id: str
    shot_clock_on_pass: float
    time_to_shot: float
    pass_accuracy: float
    defensive_pressure: float
    shot_difficulty: float
    assist_potential: float
    event_sequence: List[str]


@dataclass
class HockeyAssist:
    """Represents a hockey assist (secondary assist)."""
    primary_passer_id: str
    final_assist_id: str
    scorer_id: str
    time_window: float
    pass_chain: List[str]
    confidence: float


@dataclass
class PlayTypeAnalysis:
    """Results of play type categorization."""
    play_type: PlayType
    confidence: float
    key_indicators: List[str]
    participants: List[str]
    efficiency: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AssistMetrics:
    """Advanced assist metrics calculation results."""
    total_assists: int
    potential_assists: int
    assist_to_potential_ratio: float
    average_pass_accuracy: float
    assist_quality_score: float
    hockey_assists: int
    secondary_assist_rate: float
    player_breakdown: Dict[str, Dict[str, float]]


class PlayByPlayAnalyzer:
    """
    Advanced analyzer for basketball play-by-play data.
    
    Features:
    - Parse and analyze detailed play-by-play data
    - Identify potential assists and hockey assists
    - Categorize play types with context
    - Calculate advanced assist metrics
    - Generate play type efficiency metrics
    - Support for real-time processing
    - Natural language processing for descriptions
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the analyzer with configuration."""
        self.config = config or self._default_config()
        self.pass_patterns = self._initialize_pass_patterns()
        self.shot_indicators = self._initialize_shot_indicators()
        self.play_type_patterns = self._initialize_play_type_patterns()
        
    def _default_config(self) -> Dict[str, Any]:
        """Get default configuration parameters."""
        return {
            'potential_assist_window': 5.0,  # seconds
            'hockey_assist_window': 8.0,     # seconds
            'transition_shot_clock_threshold': 8.0,  # seconds
            'min_confidence_threshold': 0.6,
            'processing_batch_size': 100,
            'enable_real_time': True,
            'cache_results': True
        }
    
    def _initialize_pass_patterns(self) -> Dict[str, re.Pattern]:
        """Initialize regex patterns for pass detection."""
        return {
            'pass': re.compile(r'\b(passed|assist|feed|dished|found)\b', re.IGNORECASE),
            'shot': re.compile(r'\b(missed|made|attempted|shot|layup|dunk|three)\b', re.IGNORECASE),
            'screen': re.compile(r'\b(screen|pick|screened|set screen)\b', re.IGNORECASE),
            'drive': re.compile(r'\b(drove|drive|driving|penetration)\b', re.IGNORECASE),
            'isolation': re.compile(r'\b(isolation|iso|clear out|one-on-one)\b', re.IGNORECASE),
            'post': re.compile(r'\b(post|low post|backed down|paint)\b', re.IGNORECASE)
        }
    
    def _initialize_shot_indicators(self) -> Dict[str, re.Pattern]:
        """Initialize patterns for shot type detection."""
        return {
            'three_pointer': re.compile(r'\b(three|three-pointer|three point)\b', re.IGNORECASE),
            'mid_range': re.compile(r'\b(mid-range|mid range|baseline|wings?)\b', re.IGNORECASE),
            'layup': re.compile(r'\b(layup|lay-in|lay in)\b', re.IGNORECASE),
            'dunk': re.compile(r'\b(dunk|slam|jam)\b', re.IGNORECASE),
            'free_throw': re.compile(r'\b(free throw|ft)\b', re.IGNORECASE)
        }
    
    def _initialize_play_type_patterns(self) -> Dict[PlayType, Dict[str, re.Pattern]]:
        """Initialize patterns for play type categorization."""
        return {
            PlayType.TRANSITION: {
                'primary': re.compile(r'\b(fast break|fastbreak|run out|transition)\b', re.IGNORECASE),
                'secondary': re.compile(r'\b(beat the press|court|cross court)\b', re.IGNORECASE)
            },
            PlayType.PICK_AND_ROLL: {
                'primary': re.compile(r'\b(pick|pnr|screen|rolled to|roll man)\b', re.IGNORECASE),
                'secondary': re.compile(r'\b(handler|ball handler|ball-handler)\b', re.IGNORECASE)
            },
            PlayType.POST_UP: {
                'primary': re.compile(r'\b(post|backed down|paint|low post)\b', re.IGNORECASE),
                'secondary': re.compile(r'\b(isolation|iso|one-on-one)\b', re.IGNORECASE)
            },
            PlayType.ISOLATION: {
                'primary': re.compile(r'\b(isolation|iso|clear out|one-on-one)\b', re.IGNORECASE),
                'secondary': re.compile(r'\b(isolation play|iso situation)\b', re.IGNORECASE)
            },
            PlayType.CATCH_AND_SHOOT: {
                'primary': re.compile(r'\b(catch|caught|drive and kick|kicked to)\b', re.IGNORECASE),
                'secondary': re.compile(r'\b(shot|quick|splash|knocked down)\b', re.IGNORECASE)
            },
            PlayType.DRIVE_AND_KICK: {
                'primary': re.compile(r'\b(drove|drive|driving|penetration)\b', re.IGNORECASE),
                'secondary': re.compile(r'\b(kicked|kick|found|passed to)\b', re.IGNORECASE)
            }
        }
    
    def parse_potential_assists(self, pbp_entries: List[PlayEvent]) -> List[PotentialAssist]:
        """
        Identify potential assist opportunities by analyzing pass and shot sequences.
        
        Args:
            pbp_entries: List of play-by-play events
            
        Returns:
            List of PotentialAssist objects representing assist opportunities
        """
        start_time = time.time()
        potential_assists = []
        
        try:
            # Group events by game and period for efficient processing
            game_periods = self._group_by_period(pbp_entries)
            
            for (game_id, period), events in game_periods.items():
                logger.info(f"Processing potential assists for {game_id} period {period}")
                
                # Find pass-shot sequences
                pass_shot_sequences = self._find_pass_shot_sequences(events)
                
                for sequence in pass_shot_sequences:
                    assist = self._analyze_pass_shot_sequence(sequence)
                    if assist and assist.assist_potential >= self.config['min_confidence_threshold']:
                        potential_assists.append(assist)
            
            processing_time = time.time() - start_time
            logger.info(f"Parsed {len(potential_assists)} potential assists in {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Error parsing potential assists: {str(e)}")
            raise
        
        return potential_assists
    
    def _group_by_period(self, pbp_entries: List[PlayEvent]) -> Dict[Tuple[str, int], List[PlayEvent]]:
        """Group play-by-play entries by game and period."""
        groups = defaultdict(list)
        for event in pbp_entries:
            groups[(event.game_id, event.period)].append(event)
        
        # Sort events within each group by time
        for key in groups:
            groups[key].sort(key=lambda x: x.time_seconds)
        
        return dict(groups)
    
    def _find_pass_shot_sequences(self, events: List[PlayEvent]) -> List[List[PlayEvent]]:
        """Find sequences where a pass is followed by a shot within the time window."""
        sequences = []
        pass_shot_window = self.config['potential_assist_window']
        
        for i, event in enumerate(events):
            if self._is_pass_event(event):
                # Look for shot events within the time window
                time_cutoff = event.time_seconds + pass_shot_window
                
                for j in range(i + 1, len(events)):
                    shot_event = events[j]
                    
                    if shot_event.time_seconds > time_cutoff:
                        break
                    
                    if self._is_shot_event(shot_event):
                        # Check if it's the same team and different player
                        if (event.team == shot_event.team and 
                            event.player != shot_event.player):
                            sequence = events[i:j + 1]
                            sequences.append(sequence)
                            break
        
        return sequences
    
    def _is_pass_event(self, event: PlayEvent) -> bool:
        """Check if an event represents a pass."""
        return bool(self.pass_patterns['pass'].search(event.description))
    
    def _is_shot_event(self, event: PlayEvent) -> bool:
        """Check if an event represents a shot."""
        return bool(self.pass_patterns['shot'].search(event.description))
    
    def _analyze_pass_shot_sequence(self, sequence: List[PlayEvent]) -> Optional[PotentialAssist]:
        """Analyze a pass-shot sequence to determine assist potential."""
        if len(sequence) < 2:
            return None
        
        pass_event = sequence[0]
        shot_event = sequence[-1]
        
        # Calculate timing metrics
        time_to_shot = shot_event.time_seconds - pass_event.time_seconds
        pass_accuracy = self._calculate_pass_accuracy(pass_event, shot_event)
        defensive_pressure = self._assess_defensive_pressure(sequence)
        shot_difficulty = self._assess_shot_difficulty(shot_event)
        
        # Calculate assist potential using weighted factors
        assist_potential = (
            pass_accuracy * 0.3 +
            (1.0 - defensive_pressure) * 0.25 +
            shot_difficulty * 0.25 +
            (1.0 - min(time_to_shot / 5.0, 1.0)) * 0.2
        )
        
        return PotentialAssist(
            passer_id=pass_event.player or "unknown",
            receiver_id=shot_event.player or "unknown",
            shot_clock_on_pass=pass_event.shot_clock or 24.0,
            time_to_shot=time_to_shot,
            pass_accuracy=pass_accuracy,
            defensive_pressure=defensive_pressure,
            shot_difficulty=shot_difficulty,
            assist_potential=assist_potential,
            event_sequence=[e.event_id for e in sequence]
        )
    
    def _calculate_pass_accuracy(self, pass_event: PlayEvent, shot_event: PlayEvent) -> float:
        """Calculate the accuracy/quality of a pass."""
        # Base accuracy on distance and timing
        accuracy = 0.8  # Default accuracy
        
        # Adjust for shot clock pressure
        if pass_event.shot_clock and pass_event.shot_clock < 8:
            accuracy -= 0.1
        
        # Adjust for coordinates (if available)
        if pass_event.x_coord and pass_event.y_coord and shot_event.x_coord and shot_event.y_coord:
            distance = np.sqrt(
                (pass_event.x_coord - shot_event.x_coord) ** 2 +
                (pass_event.y_coord - shot_event.y_coord) ** 2
            )
            # Longer passes are more difficult
            accuracy = max(0.5, 0.8 - distance * 0.01)
        
        return accuracy
    
    def _assess_defensive_pressure(self, sequence: List[PlayEvent]) -> float:
        """Assess the defensive pressure during a play sequence."""
        pressure = 0.3  # Default low pressure
        
        # Look for defensive indicators in descriptions
        defensive_terms = ['contested', 'tight', 'pressure', 'double', 'help defense', 'switch']
        description = ' '.join([event.description.lower() for event in sequence])
        
        for term in defensive_terms:
            if term in description:
                pressure += 0.1
        
        return min(pressure, 1.0)
    
    def _assess_shot_difficulty(self, shot_event: PlayEvent) -> float:
        """Assess the difficulty of a shot attempt."""
        difficulty = 0.5  # Default difficulty
        
        # Analyze shot type
        shot_type = self._determine_shot_type(shot_event.description)
        
        difficulty_map = {
            ShotType.LAYUP: 0.2,
            ShotType.DUNK: 0.1,
            ShotType.MID_RANGE: 0.6,
            ShotType.THREE_POINTER: 0.7,
            ShotType.POST_UP_SHOT: 0.5,
            ShotType.PNR_SHOT: 0.4,
            ShotType.UNKNOWN: 0.5
        }
        
        difficulty = difficulty_map.get(shot_type, 0.5)
        
        # Adjust for context
        if 'contested' in shot_event.description.lower():
            difficulty += 0.2
        
        if 'wide open' in shot_event.description.lower():
            difficulty -= 0.2
        
        return min(difficulty, 1.0)
    
    def _determine_shot_type(self, description: str) -> ShotType:
        """Determine the type of shot from the description."""
        desc_lower = description.lower()
        
        for shot_type, pattern in self.shot_indicators.items():
            if pattern.search(desc_lower):
                try:
                    return ShotType(shot_type)
                except ValueError:
                    continue
        
        return ShotType.UNKNOWN
    
    def calculate_hockey_assists(self, potential_assists_data: List[PotentialAssist]) -> List[HockeyAssist]:
        """
        Calculate hockey assists (secondary assists) by identifying pass sequences.
        
        Args:
            potential_assists_data: List of potential assist data
            
        Returns:
            List of HockeyAssist objects representing secondary assists
        """
        start_time = time.time()
        hockey_assists = []
        
        try:
            # Group by game for sequence analysis
            game_sequences = defaultdict(list)
            for assist in potential_assists_data:
                game_id = assist.event_sequence[0].split('_')[0]  # Extract game_id from event_id
                game_sequences[game_id].append(assist)
            
            for game_id, assists in game_sequences.items():
                hockey_assists.extend(self._find_hockey_assist_sequences(game_id, assists))
            
            processing_time = time.time() - start_time
            logger.info(f"Calculated {len(hockey_assists)} hockey assists in {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Error calculating hockey assists: {str(e)}")
            raise
        
        return hockey_assists
    
    def _find_hockey_assist_sequences(self, game_id: str, assists: List[PotentialAssist]) -> List[HockeyAssist]:
        """Find hockey assist sequences within a game."""
        hockey_assists = []
        hockey_window = self.config['hockey_assist_window']
        
        # Sort assists by time
        assists.sort(key=lambda x: x.time_to_shot)
        
        for i, primary_assist in enumerate(assists):
            # Look for subsequent assists within the time window
            for j in range(i + 1, len(assists)):
                secondary_assist = assists[j]
                
                # Check if within time window
                time_diff = secondary_assist.time_to_shot - primary_assist.time_to_shot
                if time_diff > hockey_window:
                    break
                
                # Check for chain: A -> B -> C pattern
                if (primary_assist.receiver_id == secondary_assist.passer_id and
                    primary_assist.passer_id != secondary_assist.receiver_id):
                    
                    hockey_assist = HockeyAssist(
                        primary_passer_id=primary_assist.passer_id,
                        final_assist_id=secondary_assist.passer_id,
                        scorer_id=secondary_assist.receiver_id,
                        time_window=time_diff,
                        pass_chain=[
                            primary_assist.passer_id,
                            primary_assist.receiver_id,
                            secondary_assist.receiver_id
                        ],
                        confidence=min(primary_assist.assist_potential, secondary_assist.assist_potential)
                    )
                    
                    hockey_assists.append(hockey_assist)
        
        return hockey_assists
    
    def categorize_play_types(self, pbp_entries: List[PlayEvent]) -> List[PlayTypeAnalysis]:
        """
        Classify play types using context and natural language processing.
        
        Args:
            pbp_entries: List of play-by-play events
            
        Returns:
            List of PlayTypeAnalysis objects with categorized play types
        """
        start_time = time.time()
        analyses = []
        
        try:
            # Group events for sequential analysis
            game_periods = self._group_by_period(pbp_entries)
            
            for (game_id, period), events in game_periods.items():
                logger.info(f"Categorizing play types for {game_id} period {period}")
                
                # Analyze sequences of events
                sequences = self._create_event_sequences(events)
                for sequence in sequences:
                    analysis = self._categorize_play_sequence(sequence)
                    if analysis and analysis.confidence >= self.config['min_confidence_threshold']:
                        analyses.append(analysis)
            
            processing_time = time.time() - start_time
            logger.info(f"Categorized {len(analyses)} plays in {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Error categorizing play types: {str(e)}")
            raise
        
        return analyses
    
    def _create_event_sequences(self, events: List[PlayEvent], window_size: int = 5) -> List[List[PlayEvent]]:
        """Create sequences of events for contextual analysis."""
        sequences = []
        
        for i in range(len(events)):
            sequence = events[i:i + window_size]
            sequences.append(sequence)
        
        return sequences
    
    def _categorize_play_sequence(self, sequence: List[PlayEvent]) -> Optional[PlayTypeAnalysis]:
        """Categorize a sequence of events into a play type."""
        if not sequence:
            return None
        
        combined_description = ' '.join([event.description.lower() for event in sequence])
        players = [event.player for event in sequence if event.player]
        participants = list(set(players))
        
        # Score each play type based on pattern matches
        type_scores = {}
        
        for play_type, patterns in self.play_type_patterns.items():
            score = 0.0
            indicators = []
            
            # Primary pattern match
            if patterns['primary'].search(combined_description):
                score += 0.6
                indicators.append('primary_match')
            
            # Secondary pattern match
            if patterns['secondary'].search(combined_description):
                score += 0.3
                indicators.append('secondary_match')
            
            # Contextual scoring
            score += self._score_contextual_factors(combined_description, play_type)
            
            type_scores[play_type] = (score, indicators)
        
        if not type_scores:
            return PlayTypeAnalysis(
                play_type=PlayType.UNKNOWN,
                confidence=0.0,
                key_indicators=[],
                participants=participants,
                efficiency=0.0
            )
        
        # Find the best match
        best_type = max(type_scores.keys(), key=lambda t: type_scores[t][0])
        best_score, indicators = type_scores[best_type]
        
        # Calculate efficiency if we have a shot event
        efficiency = self._calculate_play_efficiency(sequence)
        
        return PlayTypeAnalysis(
            play_type=best_type,
            confidence=min(best_score, 1.0),
            key_indicators=indicators,
            participants=participants,
            efficiency=efficiency,
            metadata={'sequence_length': len(sequence)}
        )
    
    def _score_contextual_factors(self, description: str, play_type: PlayType) -> float:
        """Score contextual factors for play type classification."""
        score = 0.0
        
        # Shot clock indicators for transition
        if play_type == PlayType.TRANSITION:
            if any(term in description for term in ['beat', 'press', 'run', 'fast']):
                score += 0.2
        
        # Pick and roll specific indicators
        if play_type == PlayType.PICK_AND_ROLL:
            if any(term in description for term in ['screen', 'roll', 'pop', 'handler']):
                score += 0.2
        
        # Isolation indicators
        if play_type == PlayType.ISOLATION:
            if any(term in description for term in ['clear out', 'space', 'room']):
                score += 0.2
        
        return score
    
    def _calculate_play_efficiency(self, sequence: List[PlayEvent]) -> float:
        """Calculate the efficiency of a play sequence."""
        # Look for scoring events
        scoring_events = [event for event in sequence if 'made' in event.description.lower()]
        
        if not scoring_events:
            return 0.0  # No scoring
        
        # Base efficiency on made shots
        efficiency = len(scoring_events) * 1.0
        
        # Adjust for shot type difficulty
        for event in scoring_events:
            shot_type = self._determine_shot_type(event.description)
            if shot_type == ShotType.THREE_POINTER:
                efficiency += 0.5  # Three-pointers worth more
        
        return efficiency
    
    def calculate_advanced_assist_metrics(self, pbp_data: Dict[str, Any]) -> AssistMetrics:
        """
        Calculate comprehensive assist metrics including quality and efficiency.
        
        Args:
            pbp_data: Dictionary containing play-by-play data and derived metrics
            
        Returns:
            AssistMetrics object with comprehensive assist analysis
        """
        start_time = time.time()
        
        try:
            # Extract data components
            potential_assists = pbp_data.get('potential_assists', [])
            hockey_assists = pbp_data.get('hockey_assists', [])
            play_events = pbp_data.get('play_events', [])
            
            # Calculate basic metrics
            total_assists = self._count_actual_assists(play_events)
            potential_assists_count = len(potential_assists)
            
            # Calculate ratios and rates
            assist_to_potential_ratio = (
                total_assists / max(potential_assists_count, 1)
            )
            
            # Calculate average pass accuracy
            avg_pass_accuracy = np.mean([pa.pass_accuracy for pa in potential_assists]) if potential_assists else 0.0
            
            # Calculate assist quality score
            assist_quality_score = self._calculate_assist_quality(potential_assists)
            
            # Hockey assist metrics
            hockey_assists_count = len(hockey_assists)
            secondary_assist_rate = hockey_assists_count / max(total_assists, 1)
            
            # Player breakdown
            player_breakdown = self._create_player_assist_breakdown(
                play_events, potential_assists, hockey_assists
            )
            
            metrics = AssistMetrics(
                total_assists=total_assists,
                potential_assists=potential_assists_count,
                assist_to_potential_ratio=assist_to_potential_ratio,
                average_pass_accuracy=avg_pass_accuracy,
                assist_quality_score=assist_quality_score,
                hockey_assists=hockey_assists_count,
                secondary_assist_rate=secondary_assist_rate,
                player_breakdown=player_breakdown
            )
            
            processing_time = time.time() - start_time
            logger.info(f"Calculated advanced assist metrics in {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Error calculating advanced assist metrics: {str(e)}")
            raise
        
        return metrics
    
    def _count_actual_assists(self, play_events: List[PlayEvent]) -> int:
        """Count actual assists from play-by-play events."""
        assist_pattern = re.compile(r'\b(assist|ast)\b', re.IGNORECASE)
        return sum(1 for event in play_events if assist_pattern.search(event.description))
    
    def _calculate_assist_quality(self, potential_assists: List[PotentialAssist]) -> float:
        """Calculate overall assist quality based on multiple factors."""
        if not potential_assists:
            return 0.0
        
        quality_scores = []
        for assist in potential_assists:
            # Quality based on pass accuracy, shot difficulty, and assist potential
            quality = (
                assist.pass_accuracy * 0.3 +
                assist.shot_difficulty * 0.3 +
                assist.assist_potential * 0.4
            )
            quality_scores.append(quality)
        
        return np.mean(quality_scores)
    
    def _create_player_assist_breakdown(
        self, 
        play_events: List[PlayEvent],
        potential_assists: List[PotentialAssist],
        hockey_assists: List[HockeyAssist]
    ) -> Dict[str, Dict[str, float]]:
        """Create detailed assist breakdown by player."""
        breakdown = defaultdict(lambda: {
            'assists': 0,
            'potential_assists': 0,
            'hockey_assists': 0,
            'pass_accuracy': 0.0,
            'quality_score': 0.0
        })
        
        # Count actual assists
        for event in play_events:
            if 'assist' in event.description.lower() and event.player:
                breakdown[event.player]['assists'] += 1
        
        # Count potential assists
        for assist in potential_assists:
            if assist.passer_id:
                breakdown[assist.passer_id]['potential_assists'] += 1
                breakdown[assist.passer_id]['quality_score'] += assist.assist_potential
        
        # Count hockey assists
        for hockey in hockey_assists:
            if hockey.primary_passer_id:
                breakdown[hockey.primary_passer_id]['hockey_assists'] += 1
        
        # Calculate averages
        for player in breakdown:
            if breakdown[player]['potential_assists'] > 0:
                breakdown[player]['quality_score'] /= breakdown[player]['potential_assists']
        
        return dict(breakdown)
    
    def generate_play_type_efficiency(self, pbp_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate efficiency metrics broken down by play type.
        
        Args:
            pbp_analysis: Dictionary containing play type analysis results
            
        Returns:
            Dictionary with play type efficiency metrics
        """
        start_time = time.time()
        
        try:
            play_type_analyses = pbp_analysis.get('play_type_analyses', [])
            
            # Group by play type
            type_groups = defaultdict(list)
            for analysis in play_type_analyses:
                type_groups[analysis.play_type].append(analysis)
            
            efficiency_metrics = {}
            
            for play_type, analyses in type_groups.items():
                if not analyses:
                    continue
                
                # Calculate efficiency metrics
                total_plays = len(analyses)
                total_efficiency = sum(analysis.efficiency for analysis in analyses)
                avg_efficiency = total_efficiency / total_plays
                
                # Calculate success rate (efficiency > 0)
                successful_plays = sum(1 for analysis in analyses if analysis.efficiency > 0)
                success_rate = successful_plays / total_plays
                
                # Calculate confidence metrics
                avg_confidence = np.mean([analysis.confidence for analysis in analyses])
                confidence_std = np.std([analysis.confidence for analysis in analyses])
                
                # Analyze participant patterns
                participant_stats = self._analyze_participant_patterns(analyses)
                
                efficiency_metrics[play_type.value] = {
                    'total_plays': total_plays,
                    'average_efficiency': avg_efficiency,
                    'success_rate': success_rate,
                    'average_confidence': avg_confidence,
                    'confidence_std': confidence_std,
                    'participant_patterns': participant_stats,
                    'efficiency_distribution': self._calculate_efficiency_distribution(analyses)
                }
            
            processing_time = time.time() - start_time
            logger.info(f"Generated play type efficiency metrics in {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Error generating play type efficiency: {str(e)}")
            raise
        
        return efficiency_metrics
    
    def _analyze_participant_patterns(self, analyses: List[PlayTypeAnalysis]) -> Dict[str, Any]:
        """Analyze participant patterns in play type analyses."""
        participant_frequency = defaultdict(int)
        participant_efficiency = defaultdict(list)
        
        for analysis in analyses:
            for participant in analysis.participants:
                participant_frequency[participant] += 1
                participant_efficiency[participant].append(analysis.efficiency)
        
        # Calculate participant effectiveness
        participant_effectiveness = {}
        for participant, efficiencies in participant_efficiency.items():
            participant_effectiveness[participant] = {
                'frequency': participant_frequency[participant],
                'avg_efficiency': np.mean(efficiencies),
                'efficiency_std': np.std(efficiencies)
            }
        
        return {
            'participant_effectiveness': participant_effectiveness,
            'most_efficient_players': sorted(
                participant_effectiveness.items(),
                key=lambda x: x[1]['avg_efficiency'],
                reverse=True
            )[:5]
        }
    
    def _calculate_efficiency_distribution(self, analyses: List[PlayTypeAnalysis]) -> Dict[str, float]:
        """Calculate the distribution of efficiency scores."""
        if not analyses:
            return {}
        
        efficiencies = [analysis.efficiency for analysis in analyses]
        
        return {
            'min': min(efficiencies),
            'max': max(efficiencies),
            'q25': np.percentile(efficiencies, 25),
            'q50': np.percentile(efficiencies, 50),
            'q75': np.percentile(efficiencies, 75),
            'mean': np.mean(efficiencies),
            'std': np.std(efficiencies)
        }
    
    def process_real_time_events(self, event_stream: List[PlayEvent]) -> Dict[str, Any]:
        """
        Process events in real-time for live game analysis.
        
        Args:
            event_stream: Stream of play-by-play events
            
        Returns:
            Dictionary with real-time analysis results
        """
        start_time = time.time()
        
        try:
            # Process in batches for efficiency
            batch_size = self.config['processing_batch_size']
            results = {
                'potential_assists': [],
                'hockey_assists': [],
                'play_type_categorizations': [],
                'summary_metrics': {}
            }
            
            # Process in batches
            for i in range(0, len(event_stream), batch_size):
                batch = event_stream[i:i + batch_size]
                
                # Analyze this batch
                potential_assists = self.parse_potential_assists(batch)
                play_types = self.categorize_play_types(batch)
                
                results['potential_assists'].extend(potential_assists)
                results['play_type_categorizations'].extend(play_types)
                
                # Log progress
                logger.info(f"Processed batch {i//batch_size + 1}/{(len(event_stream)-1)//batch_size + 1}")
            
            # Calculate hockey assists from accumulated potential assists
            if results['potential_assists']:
                results['hockey_assists'] = self.calculate_hockey_assists(results['potential_assists'])
            
            # Generate summary metrics
            results['summary_metrics'] = {
                'total_events': len(event_stream),
                'potential_assists_found': len(results['potential_assists']),
                'hockey_assists_found': len(results['hockey_assists']),
                'play_types_categorized': len(results['play_type_categorizations']),
                'processing_time': time.time() - start_time
            }
            
        except Exception as e:
            logger.error(f"Error in real-time processing: {str(e)}")
            raise
        
        return results
    
    def export_analysis_results(self, analysis_data: Dict[str, Any], output_path: str) -> bool:
        """
        Export analysis results to file for storage or sharing.
        
        Args:
            analysis_data: Dictionary containing analysis results
            output_path: Path to save the results
            
        Returns:
            Boolean indicating success of export operation
        """
        try:
            # Convert dataclass objects to dictionaries for JSON serialization
            serializable_data = self._make_serializable(analysis_data)
            
            # Add metadata
            export_metadata = {
                'export_timestamp': time.time(),
                'analyzer_version': '1.0.0',
                'config_used': self.config
            }
            
            final_output = {
                'metadata': export_metadata,
                'data': serializable_data
            }
            
            with open(output_path, 'w') as f:
                json.dump(final_output, f, indent=2, default=str)
            
            logger.info(f"Analysis results exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting analysis results: {str(e)}")
            return False
    
    def _make_serializable(self, obj: Any) -> Any:
        """Convert objects to JSON-serializable format."""
        if isinstance(obj, dict):
            return {key: self._make_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif hasattr(obj, '__dict__'):
            # Handle dataclass objects
            return {
                'type': obj.__class__.__name__,
                'data': self._make_serializable(obj.__dict__)
            }
        else:
            return obj
    
    def get_confidence_metrics(self, analysis_results: Dict[str, Any]) -> Dict[str, float]:
        """
        Get overall confidence metrics for the analysis.
        
        Args:
            analysis_results: Results from analysis operations
            
        Returns:
            Dictionary with confidence metrics
        """
        confidence_metrics = {
            'overall_confidence': 0.0,
            'data_quality_score': 0.0,
            'processing_confidence': 0.0,
            'pattern_match_confidence': 0.0
        }
        
        try:
            # Analyze confidence scores in results
            confidence_scores = []
            
            if 'potential_assists' in analysis_results:
                for assist in analysis_results['potential_assists']:
                    confidence_scores.append(getattr(assist, 'assist_potential', 0.0))
            
            if 'play_type_categorizations' in analysis_results:
                for analysis in analysis_results['play_type_categorizations']:
                    confidence_scores.append(getattr(analysis, 'confidence', 0.0))
            
            if confidence_scores:
                confidence_metrics['overall_confidence'] = np.mean(confidence_scores)
                confidence_metrics['pattern_match_confidence'] = np.std(confidence_scores)
            
            # Calculate data quality score
            if 'summary_metrics' in analysis_results:
                total_events = analysis_results['summary_metrics'].get('total_events', 0)
                if total_events > 0:
                    confidence_metrics['data_quality_score'] = min(total_events / 1000.0, 1.0)
            
            # Calculate processing confidence
            confidence_metrics['processing_confidence'] = 0.95  # High confidence in processing
            
        except Exception as e:
            logger.error(f"Error calculating confidence metrics: {str(e)}")
            confidence_metrics['error'] = str(e)
        
        return confidence_metrics


# Utility functions for data processing
def create_play_event_from_dict(event_dict: Dict[str, Any]) -> PlayEvent:
    """Create a PlayEvent object from a dictionary."""
    return PlayEvent(
        event_id=event_dict['event_id'],
        game_id=event_dict['game_id'],
        period=event_dict['period'],
        time_remaining=event_dict['time_remaining'],
        time_seconds=event_dict['time_seconds'],
        team=event_dict['team'],
        player=event_dict.get('player'),
        event_type=event_dict['event_type'],
        description=event_dict['description'],
        x_coord=event_dict.get('x_coord'),
        y_coord=event_dict.get('y_coord'),
        shot_clock=event_dict.get('shot_clock'),
        confidence_score=event_dict.get('confidence_score', 1.0),
        metadata=event_dict.get('metadata', {})
    )


def validate_event_data(events: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
    """
    Validate play-by-play event data before processing.
    
    Args:
        events: List of event dictionaries
        
    Returns:
        Tuple of (is_valid, error_messages)
    """
    errors = []
    required_fields = ['event_id', 'game_id', 'period', 'time_remaining', 
                      'time_seconds', 'team', 'event_type', 'description']
    
    for i, event in enumerate(events):
        for field in required_fields:
            if field not in event:
                errors.append(f"Event {i}: Missing required field '{field}'")
        
        # Validate time format
        try:
            float(event.get('time_seconds', '0'))
        except (ValueError, TypeError):
            errors.append(f"Event {i}: Invalid time_seconds format")
        
        # Validate coordinates if present
        if 'x_coord' in event and event['x_coord'] is not None:
            try:
                float(event['x_coord'])
            except (ValueError, TypeError):
                errors.append(f"Event {i}: Invalid x_coord format")
        
        if 'y_coord' in event and event['y_coord'] is not None:
            try:
                float(event['y_coord'])
            except (ValueError, TypeError):
                errors.append(f"Event {i}: Invalid y_coord format")
    
    return len(errors) == 0, errors


if __name__ == "__main__":
    # Example usage and testing
    logger.info("Play-by-Play Analyzer initialized")
    
    # Sample configuration
    config = {
        'potential_assist_window': 5.0,
        'hockey_assist_window': 8.0,
        'transition_shot_clock_threshold': 8.0,
        'min_confidence_threshold': 0.6,
        'processing_batch_size': 100,
        'enable_real_time': True,
        'cache_results': True
    }
    
    # Initialize analyzer
    analyzer = PlayByPlayAnalyzer(config=config)
    logger.info("Analyzer ready for use")
