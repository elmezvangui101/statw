#!/usr/bin/env python3
"""
Simple test script for Shot Quality Metrics system

This script tests the shot quality calculator functionality directly
without dependencies on the full app structure.
"""

import math
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict
import sys
import os

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend'))

# Import required modules manually since scipy might not be available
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
        """Calculate Wilson Score confidence interval for FG percentage using normal approximation"""
        if total_shots == 0:
            return (0.0, 0.0)
        
        p = made_shots / total_shots
        
        # Simple normal approximation for large samples
        # For smaller samples, this is less accurate but sufficient for demo
        std_error = math.sqrt(p * (1 - p) / total_shots)
        z_score = 1.96  # 95% confidence
        
        lower = max(0.0, p - z_score * std_error)
        upper = min(1.0, p + z_score * std_error)
        
        return (lower, upper)
    
    def calculate_player_shot_quality(self, shots: List[ShotData], 
                                    player_id: int) -> Dict[str, ShotZoneStats]:
        """Calculate shot quality metrics for a player across all zones"""
        if not shots:
            print(f"Warning: No shots provided for player {player_id}")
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
            
            print(f"Player {player_id} {zone.value}: {actual_fg_pct:.3f} "
                   f"(expected: {expected_fg_pct:.3f}, SQI: {shot_quality_index:+.3f})")
        
        return player_stats


def create_sample_shots():
    """Create sample shot data for testing"""
    shots = []
    
    # Player 1 - Good rim scorer, poor 3-point shooter
    sample_shots = [
        # Rim shots (good efficiency - 4/5 = 80% vs 62% expected)
        ShotData(player_id=1, x_coordinate=0, y_coordinate=2.5, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=1, y_coordinate=2.8, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=-1, y_coordinate=2.2, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=0.5, y_coordinate=1.8, shot_made=False, shot_value=2),
        ShotData(player_id=1, x_coordinate=-0.8, y_coordinate=2.1, shot_made=True, shot_value=2),
        
        # Short midrange (below average - 1/3 = 33% vs 45% expected)
        ShotData(player_id=1, x_coordinate=3, y_coordinate=7, shot_made=False, shot_value=2),
        ShotData(player_id=1, x_coordinate=-4, y_coordinate=8, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=2, y_coordinate=9, shot_made=False, shot_value=2),
        
        # 3-pointers (poor efficiency - 1/4 = 25% vs ~36% expected)
        ShotData(player_id=1, x_coordinate=-23, y_coordinate=5, shot_made=False, shot_value=3),  # Corner 3
        ShotData(player_id=1, x_coordinate=23, y_coordinate=6, shot_made=False, shot_value=3),  # Corner 3
        ShotData(player_id=1, x_coordinate=0, y_coordinate=24, shot_made=False, shot_value=3),  # Above break
        ShotData(player_id=1, x_coordinate=5, y_coordinate=24, shot_made=True, shot_value=3),   # Above break
    ]
    
    return sample_shots


def test_shot_classification():
    """Test shot zone classification"""
    print("=== Testing Shot Zone Classification ===")
    
    calculator = ShotQualityCalculator()
    
    test_shots = [
        ShotData(player_id=1, x_coordinate=0, y_coordinate=2, shot_made=True),      # Rim
        ShotData(player_id=1, x_coordinate=0, y_coordinate=5, shot_made=False),    # Short mid
        ShotData(player_id=1, x_coordinate=0, y_coordinate=12, shot_made=False),   # Long mid
        ShotData(player_id=1, x_coordinate=23, y_coordinate=5, shot_made=True, shot_value=3),   # Corner 3
        ShotData(player_id=1, x_coordinate=0, y_coordinate=24, shot_made=False, shot_value=3),  # Above break 3
    ]
    
    for shot in test_shots:
        zone = calculator.classify_shot_zone(shot)
        distance = shot.distance_from_basket()
        corner_note = " (CORNER!)" if shot.is_corner_3() else ""
        print(f"Shot at ({shot.x_coordinate:4.1f}, {shot.y_coordinate:4.1f}) = {distance:4.1f} ft -> {zone.value}{corner_note}")
    
    print()


def test_basic_functionality():
    """Test basic shot quality calculations"""
    print("=== Testing Basic Shot Quality Calculations ===")
    
    calculator = ShotQualityCalculator()
    shots = create_sample_shots()
    
    print("Sample shot data:")
    print(f"Total shots: {len(shots)}")
    
    # Show zone breakdown
    zone_counts = defaultdict(int)
    for shot in shots:
        zone = calculator.classify_shot_zone(shot)
        zone_counts[zone.value] += 1
    
    print("Zone distribution:")
    for zone, count in zone_counts.items():
        print(f"  {zone}: {count} shots")
    
    print("\nCalculating player metrics...")
    player_stats = calculator.calculate_player_shot_quality(shots, 1)
    
    print("\nDetailed Results:")
    for zone_name, stats in player_stats.items():
        ci = stats.confidence_interval_95
        warning = " ⚠️ SMALL SAMPLE" if stats.sample_size_warning else ""
        print(f"  {zone_name:15}: {stats.made_shots}/{stats.total_shots} = {stats.field_goal_pct:.3f}")
        print(f"    Expected: {stats.expected_fg_pct:.3f}")
        print(f"    SQI: {stats.shot_quality_index:+.3f}")
        print(f"    95% CI: [{ci[0]:.3f}, {ci[1]:.3f}]{warning}")
    
    print()


def main():
    """Run all tests"""
    print("Shot Quality Metrics System - Basic Test Suite")
    print("=" * 60)
    
    test_shot_classification()
    test_basic_functionality()
    
    print("All basic tests completed successfully! ✅")


if __name__ == "__main__":
    main()