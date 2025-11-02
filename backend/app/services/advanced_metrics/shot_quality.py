"""
Shot Quality Metrics System

This module provides advanced shot quality metrics using shot chart x/y coordinates.
Calculates Expected FG% by zone (historical league average), Actual FG% by player,
and Shot Quality Index (Actual - Expected). Includes confidence intervals and 
sample size warnings.

Author: StatW Analytics Team
Date: 2025-10-31
"""

import math
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict
import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


class ShotZone(Enum):
    """Shot zones based on distance and location from basket"""
    RIM = "rim"                    # 0-3 feet
    SHORT_MIDRANGE = "short_mid"   # 3-10 feet
    LONG_MIDRANGE = "long_mid"     # 10-16 feet
    CORNER_3 = "corner_3"          # 3-point shots in corners
    ABOVE_BREAK_3 = "above_break_3" # 3-point shots not in corners


@dataclass
class ShotData:
    """Individual shot data record"""
    player_id: int
    game_id: Optional[int] = None
    season: int = 2025
    x_coordinate: float = 0.0      # X position on court (feet, -25 to 25)
    y_coordinate: float = 0.0      # Y position on court (feet, 0 to 47)
    shot_made: bool = False        # Whether shot was made
    shot_value: int = 2            # Points attempted (2 or 3)
    quarter: Optional[int] = None
    time_remaining: Optional[str] = None
    
    def distance_from_basket(self) -> float:
        """Calculate distance from basket in feet"""
        return math.sqrt(self.x_coordinate**2 + self.y_coordinate**2)
    
    def is_corner_3(self) -> bool:
        """Check if shot is a corner 3-pointer"""
        if self.shot_value != 3:
            return False
        
        # Corner 3s are typically at the sidelines within ~23.75 feet
        abs_x = abs(self.x_coordinate)
        y_distance = self.y_coordinate
        
        # Left/right corners (typically y < 7 feet from baseline, x > 22 feet)
        return (abs_x > 22.0 and y_distance < 7.0)


@dataclass
class ShotZoneStats:
    """Shot zone statistics with confidence intervals"""
    zone: ShotZone
    total_shots: int
    made_shots: int
    field_goal_pct: float
    expected_fg_pct: float
    shot_quality_index: float
    confidence_interval_95: Tuple[float, float]
    sample_size_warning: bool
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API response"""
        return {
            'zone': self.zone.value,
            'total_shots': self.total_shots,
            'made_shots': self.made_shots,
            'actual_fg_pct': self.field_goal_pct,
            'expected_fg_pct': self.expected_fg_pct,
            'shot_quality_index': self.shot_quality_index,
            'confidence_interval_95': self.confidence_interval_95,
            'sample_size_warning': self.sample_size_warning
        }


class ShotQualityCalculator:
    """Calculate shot quality metrics by zone"""
    
    def __init__(self):
        """Initialize with historical league averages by zone"""
        # Historical WNBA league averages by zone (these would typically come from database)
        self.league_averages = {
            ShotZone.RIM: 0.620,                    # ~62% at rim
            ShotZone.SHORT_MIDRANGE: 0.450,         # ~45% short midrange
            ShotZone.LONG_MIDRANGE: 0.380,          # ~38% long midrange  
            ShotZone.CORNER_3: 0.380,               # ~38% corner 3s
            ShotZone.ABOVE_BREAK_3: 0.340           # ~34% above break 3s
        }
        
        # Sample size thresholds for statistical reliability
        self.min_sample_sizes = {
            ShotZone.RIM: 50,                       # Minimum 50 rim attempts
            ShotZone.SHORT_MIDRANGE: 40,            # Minimum 40 short mid attempts
            ShotZone.LONG_MIDRANGE: 30,             # Minimum 30 long mid attempts
            ShotZone.CORNER_3: 25,                  # Minimum 25 corner 3s
            ShotZone.ABOVE_BREAK_3: 35              # Minimum 35 above break 3s
        }
    
    def classify_shot_zone(self, shot: ShotData) -> ShotZone:
        """Classify shot into appropriate zone based on coordinates"""
        distance = shot.distance_from_basket()
        
        # Determine if it's a 3-point attempt
        is_three_pointer = shot.shot_value == 3
        
        if distance <= 3.0:
            return ShotZone.RIM
        elif distance <= 10.0:
            return ShotZone.SHORT_MIDRANGE
        elif distance <= 16.0:
            return ShotZone.LONG_MIDRANGE
        elif is_three_pointer and shot.is_corner_3():
            return ShotZone.CORNER_3
        elif is_three_pointer:
            return ShotZone.ABOVE_BREAK_3
        else:
            # Default to long midrange for shots > 16 ft that aren't 3s
            return ShotZone.LONG_MIDRANGE
    
    def calculate_confidence_interval(self, made_shots: int, total_shots: int, 
                                    confidence_level: float = 0.95) -> Tuple[float, float]:
        """Calculate Wilson Score confidence interval for FG percentage"""
        if total_shots == 0:
            return (0.0, 0.0)
        
        p = made_shots / total_shots
        z = stats.norm.ppf((1 + confidence_level) / 2)
        
        # Wilson Score interval
        denominator = 1 + z**2 / total_shots
        centre = (p + z**2 / (2 * total_shots)) / denominator
        half_width = z * math.sqrt((p * (1 - p) + z**2 / (4 * total_shots)) / total_shots) / denominator
        
        lower = max(0.0, centre - half_width)
        upper = min(1.0, centre + half_width)
        
        return (lower, upper)
    
    def calculate_player_shot_quality(self, shots: List[ShotData], 
                                    player_id: int) -> Dict[str, ShotZoneStats]:
        """Calculate shot quality metrics for a player across all zones"""
        if not shots:
            logger.warning(f"No shots provided for player {player_id}")
            return {}
        
        # Group shots by zone
        shots_by_zone = defaultdict(list)
        
        for shot in shots:
            zone = self.classify_shot_zone(shot)
            shots_by_zone[zone].append(shot)
        
        player_stats = {}
        
        for zone, zone_shots in shots_by_zone.items():
            total_shots = len(zone_shots)
            made_shots = sum(1 for shot in zone_shots if shot.shot_made)
            
            # Calculate actual FG%
            actual_fg_pct = made_shots / total_shots if total_shots > 0 else 0.0
            
            # Get expected FG% for zone
            expected_fg_pct = self.league_averages.get(zone, 0.5)
            
            # Calculate Shot Quality Index
            shot_quality_index = actual_fg_pct - expected_fg_pct
            
            # Calculate confidence interval
            ci_lower, ci_upper = self.calculate_confidence_interval(made_shots, total_shots)
            
            # Check sample size warning
            min_sample = self.min_sample_sizes.get(zone, 30)
            sample_size_warning = total_shots < min_sample
            
            # Create stats object
            zone_stats = ShotZoneStats(
                zone=zone,
                total_shots=total_shots,
                made_shots=made_shots,
                field_goal_pct=actual_fg_pct,
                expected_fg_pct=expected_fg_pct,
                shot_quality_index=shot_quality_index,
                confidence_interval_95=(ci_lower, ci_upper),
                sample_size_warning=sample_size_warning
            )
            
            player_stats[zone.value] = zone_stats
            
            logger.info(f"Player {player_id} {zone.value}: {actual_fg_pct:.3f} "
                       f"(expected: {expected_fg_pct:.3f}, SQI: {shot_quality_index:.3f})")
        
        return player_stats
    
    def calculate_league_averages_by_season(self, all_shots: List[ShotData], 
                                          season: int) -> Dict[str, float]:
        """Calculate actual league averages for a season by zone"""
        shots_by_zone = defaultdict(list)
        
        # Filter shots for the specified season
        season_shots = [shot for shot in all_shots if shot.season == season]
        
        for shot in season_shots:
            zone = self.classify_shot_zone(shot)
            shots_by_zone[zone].append(shot)
        
        league_averages = {}
        
        for zone, zone_shots in shots_by_zone.items():
            if len(zone_shots) > 0:
                made_shots = sum(1 for shot in zone_shots if shot.shot_made)
                total_shots = len(zone_shots)
                fg_pct = made_shots / total_shots
                league_averages[zone.value] = fg_pct
        
        return league_averages
    
    def compare_players(self, player1_shots: List[ShotData], player2_shots: List[ShotData],
                       player1_id: int, player2_id: int) -> Dict[str, Dict]:
        """Compare shot quality between two players"""
        player1_stats = self.calculate_player_shot_quality(player1_shots, player1_id)
        player2_stats = self.calculate_player_shot_quality(player2_shots, player2_id)
        
        comparison = {}
        
        # Compare common zones
        common_zones = set(player1_stats.keys()) & set(player2_stats.keys())
        
        for zone in common_zones:
            p1_stat = player1_stats[zone]
            p2_stat = player2_stats[zone]
            
            comparison[zone] = {
                'player1': {
                    'id': player1_id,
                    'actual_fg_pct': p1_stat.field_goal_pct,
                    'expected_fg_pct': p1_stat.expected_fg_pct,
                    'shot_quality_index': p1_stat.shot_quality_index,
                    'sample_size': p1_stat.total_shots
                },
                'player2': {
                    'id': player2_id,
                    'actual_fg_pct': p2_stat.field_goal_pct,
                    'expected_fg_pct': p2_stat.expected_fg_pct,
                    'shot_quality_index': p2_stat.shot_quality_index,
                    'sample_size': p2_stat.total_shots
                },
                'difference': {
                    'fg_pct_diff': p1_stat.field_goal_pct - p2_stat.field_goal_pct,
                    'sqi_diff': p1_stat.shot_quality_index - p2_stat.shot_quality_index
                }
            }
        
        return comparison
    
    def generate_shot_quality_report(self, shots: List[ShotData], 
                                   player_id: int) -> Dict:
        """Generate comprehensive shot quality report for a player"""
        zone_stats = self.calculate_player_shot_quality(shots, player_id)
        
        if not zone_stats:
            return {
                'player_id': player_id,
                'error': 'No shot data available',
                'total_shots': 0
            }
        
        # Calculate overall metrics
        total_shots = sum(stat.total_shots for stat in zone_stats.values())
        total_made = sum(stat.made_shots for stat in zone_stats.values())
        overall_fg_pct = total_made / total_shots if total_shots > 0 else 0.0
        
        # Calculate volume-weighted expected FG%
        volume_weighted_expected = 0.0
        for stat in zone_stats.values():
            weight = stat.total_shots / total_shots
            volume_weighted_expected += stat.expected_fg_pct * weight
        
        overall_sqi = overall_fg_pct - volume_weighted_expected
        
        # Identify best and worst zones
        best_zone = max(zone_stats.values(), key=lambda x: x.shot_quality_index)
        worst_zone = min(zone_stats.values(), key=lambda x: x.shot_quality_index)
        
        # Generate insights
        insights = []
        
        if best_zone.shot_quality_index > 0.05:
            insights.append(f"Elite efficiency in {best_zone.zone.value} (+{best_zone.shot_quality_index:.1%})")
        
        if worst_zone.shot_quality_index < -0.05:
            insights.append(f"Below average in {worst_zone.zone.value} ({worst_zone.shot_quality_index:.1%})")
        
        sample_warnings = [stat.zone.value for stat in zone_stats.values() 
                          if stat.sample_size_warning]
        
        if sample_warnings:
            insights.append(f"Small sample sizes in: {', '.join(sample_warnings)}")
        
        return {
            'player_id': player_id,
            'total_shots': total_shots,
            'overall_metrics': {
                'actual_fg_pct': overall_fg_pct,
                'expected_fg_pct': volume_weighted_expected,
                'shot_quality_index': overall_sqi
            },
            'zone_breakdown': {zone: stat.to_dict() for zone, stat in zone_stats.items()},
            'best_zone': {
                'zone': best_zone.zone.value,
                'sqi': best_zone.shot_quality_index,
                'fg_pct': best_zone.field_goal_pct
            },
            'worst_zone': {
                'zone': worst_zone.zone.value,
                'sqi': worst_zone.shot_quality_index,
                'fg_pct': worst_zone.field_goal_pct
            },
            'insights': insights,
            'sample_size_warnings': sample_warnings
        }


# Utility functions for data processing
def process_play_by_play_shots(play_by_play_data: List[Dict]) -> List[ShotData]:
    """Convert play-by-play data to ShotData objects"""
    shots = []
    
    for event in play_by_play_data:
        # Extract shot attempt events
        if event.get('event_type') in ['field_goal_attempt', 'shot']:
            try:
                shot = ShotData(
                    player_id=event['player_id'],
                    game_id=event.get('game_id'),
                    season=event.get('season', 2025),
                    x_coordinate=event.get('x_coordinate', 0.0),
                    y_coordinate=event.get('y_coordinate', 0.0),
                    shot_made=event.get('result') == 'made',
                    shot_value=event.get('points', 2),
                    quarter=event.get('quarter'),
                    time_remaining=event.get('time_remaining')
                )
                shots.append(shot)
            except (KeyError, ValueError) as e:
                logger.warning(f"Error processing play-by-play event: {e}")
                continue
    
    return shots


def calculate_team_shot_quality(team_shots: List[ShotData], team_id: int) -> Dict:
    """Calculate team-wide shot quality metrics"""
    calculator = ShotQualityCalculator()
    
    # Group shots by player
    shots_by_player = defaultdict(list)
    for shot in team_shots:
        shots_by_player[shot.player_id].append(shot)
    
    team_stats = {}
    for player_id, player_shots in shots_by_player.items():
        player_stats = calculator.calculate_player_shot_quality(player_shots, player_id)
        team_stats[player_id] = player_stats
    
    return {
        'team_id': team_id,
        'player_shot_quality': team_stats,
        'total_team_shots': len(team_shots)
    }


# Example usage and testing
if __name__ == "__main__":
    # Example shot data
    sample_shots = [
        ShotData(player_id=1, x_coordinate=0, y_coordinate=2, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=5, y_coordinate=8, shot_made=False, shot_value=2),
        ShotData(player_id=1, x_coordinate=-23, y_coordinate=5, shot_made=True, shot_value=3),
        ShotData(player_id=1, x_coordinate=0, y_coordinate=24, shot_made=False, shot_value=3),
    ]
    
    calculator = ShotQualityCalculator()
    report = calculator.generate_shot_quality_report(sample_shots, 1)
    
    print("Shot Quality Report:")
    print(f"Player ID: {report['player_id']}")
    print(f"Overall SQI: {report['overall_metrics']['shot_quality_index']:.3f}")
    print("Zone Breakdown:", report['zone_breakdown'])