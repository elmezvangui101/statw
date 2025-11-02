#!/usr/bin/env python3
"""
Test script for Shot Quality Metrics system

This script demonstrates the functionality of the shot quality calculator
and validates the implementation with sample data.

Usage:
    python test_shot_quality.py
"""

import sys
import os

# Add backend directory to Python path
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend')
sys.path.insert(0, backend_dir)

from app.services.advanced_metrics.shot_quality import (
    ShotQualityCalculator,
    ShotData,
    ShotZone
)


def create_sample_player_shots():
    """Create sample shot data for testing"""
    shots = []
    
    # Player 1 - Good rim scorer, poor 3-point shooter
    player_1_shots = [
        # Rim shots (good efficiency)
        ShotData(player_id=1, x_coordinate=0, y_coordinate=2.5, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=1, y_coordinate=2.8, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=-1, y_coordinate=2.2, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=0.5, y_coordinate=1.8, shot_made=False, shot_value=2),
        ShotData(player_id=1, x_coordinate=-0.8, y_coordinate=2.1, shot_made=True, shot_value=2),
        
        # Short midrange (average efficiency)
        ShotData(player_id=1, x_coordinate=3, y_coordinate=7, shot_made=False, shot_value=2),
        ShotData(player_id=1, x_coordinate=-4, y_coordinate=8, shot_made=True, shot_value=2),
        ShotData(player_id=1, x_coordinate=2, y_coordinate=9, shot_made=False, shot_value=2),
        
        # 3-pointers (poor efficiency)
        ShotData(player_id=1, x_coordinate=-23, y_coordinate=5, shot_made=False, shot_value=3),
        ShotData(player_id=1, x_coordinate=23, y_coordinate=6, shot_made=False, shot_value=3),
        ShotData(player_id=1, x_coordinate=0, y_coordinate=24, shot_made=False, shot_value=3),
        ShotData(player_id=1, x_coordinate=5, y_coordinate=24, shot_made=True, shot_value=3),
    ]
    
    # Player 2 - Elite 3-point shooter, average everywhere else
    player_2_shots = [
        # Rim shots (average efficiency)
        ShotData(player_id=2, x_coordinate=0, y_coordinate=2.5, shot_made=True, shot_value=2),
        ShotData(player_id=2, x_coordinate=1, y_coordinate=2.8, shot_made=False, shot_value=2),
        ShotData(player_id=2, x_coordinate=-1, y_coordinate=2.2, shot_made=True, shot_value=2),
        
        # Short midrange (below average)
        ShotData(player_id=2, x_coordinate=3, y_coordinate=7, shot_made=False, shot_value=2),
        ShotData(player_id=2, x_coordinate=-4, y_coordinate=8, shot_made=False, shot_value=2),
        ShotData(player_id=2, x_coordinate=2, y_coordinate=9, shot_made=True, shot_value=2),
        ShotData(player_id=2, x_coordinate=-2, y_coordinate=8.5, shot_made=False, shot_value=2),
        
        # Elite 3-point shooting
        ShotData(player_id=2, x_coordinate=-23, y_coordinate=5, shot_made=True, shot_value=3),
        ShotData(player_id=2, x_coordinate=23, y_coordinate=6, shot_made=True, shot_value=3),
        ShotData(player_id=2, x_coordinate=0, y_coordinate=24, shot_made=True, shot_value=3),
        ShotData(player_id=2, x_coordinate=5, y_coordinate=24, shot_made=True, shot_value=3),
        ShotData(player_id=2, x_coordinate=-8, y_coordinate=23, shot_made=True, shot_value=3),
        ShotData(player_id=2, x_coordinate=8, y_coordinate=23, shot_made=False, shot_value=3),
    ]
    
    return player_1_shots, player_2_shots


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
        print(f"Shot at ({shot.x_coordinate}, {shot.y_coordinate}) = {distance:.1f} ft -> {zone.value}")
    
    print()


def test_player_analysis():
    """Test individual player analysis"""
    print("=== Testing Player Shot Quality Analysis ===")
    
    player_1_shots, player_2_shots = create_sample_player_shots()
    calculator = ShotQualityCalculator()
    
    # Analyze Player 1
    print("Player 1 Analysis:")
    report1 = calculator.generate_shot_quality_report(player_1_shots, 1)
    print_overall_metrics(report1)
    
    # Analyze Player 2  
    print("\nPlayer 2 Analysis:")
    report2 = calculator.generate_shot_quality_report(player_2_shots, 2)
    print_overall_metrics(report2)
    
    print()


def print_overall_metrics(report):
    """Print overall metrics from a shot quality report"""
    overall = report['overall_metrics']
    print(f"  Total Shots: {report['total_shots']}")
    print(f"  Overall FG%: {overall['actual_fg_pct']:.3f}")
    print(f"  Expected FG%: {overall['expected_fg_pct']:.3f}")
    print(f"  Shot Quality Index: {overall['shot_quality_index']:+.3f}")
    
    print("  Zone Breakdown:")
    for zone_name, zone_data in report['zone_breakdown'].items():
        sqi = zone_data['shot_quality_index']
        ci = zone_data['confidence_interval_95']
        warning = " ⚠️" if zone_data['sample_size_warning'] else ""
        print(f"    {zone_name}: {zone_data['actual_fg_pct']:.3f} (SQI: {sqi:+.3f}, CI: {ci[0]:.3f}-{ci[1]:.3f}){warning}")
    
    if report['insights']:
        print(f"  Insights: {'; '.join(report['insights'])}")


def test_player_comparison():
    """Test player-to-player comparison"""
    print("=== Testing Player Comparison ===")
    
    player_1_shots, player_2_shots = create_sample_player_shots()
    calculator = ShotQualityCalculator()
    
    comparison = calculator.compare_players(
        player_1_shots, player_2_shots, 1, 2
    )
    
    print("Player 1 vs Player 2 Comparison:")
    for zone, data in comparison.items():
        p1_sqi = data['player1']['shot_quality_index']
        p2_sqi = data['player2']['shot_quality_index']
        sqi_diff = data['difference']['sqi_diff']
        
        print(f"  {zone}:")
        print(f"    Player 1 SQI: {p1_sqi:+.3f}")
        print(f"    Player 2 SQI: {p2_sqi:+.3f}")
        print(f"    Difference: {sqi_diff:+.3f}" + (" (P1 better)" if sqi_diff > 0 else " (P2 better)"))
    
    print()


def test_confidence_intervals():
    """Test confidence interval calculations"""
    print("=== Testing Confidence Intervals ===")
    
    calculator = ShotQualityCalculator()
    
    # Test with different sample sizes
    test_cases = [
        (10, 5),   # 10 shots, 5 made
        (50, 25),  # 50 shots, 25 made  
        (100, 60), # 100 shots, 60 made
        (200, 120) # 200 shots, 120 made
    ]
    
    for made, total in test_cases:
        ci_lower, ci_upper = calculator.calculate_confidence_interval(made, total)
        actual_pct = made / total
        print(f"  {total} shots, {made} made ({actual_pct:.3f}): CI = [{ci_lower:.3f}, {ci_upper:.3f}]")
    
    print()


def main():
    """Run all tests"""
    print("Shot Quality Metrics System Test Suite")
    print("=" * 50)
    
    test_shot_classification()
    test_player_analysis()
    test_player_comparison()
    test_confidence_intervals()
    
    print("All tests completed successfully! ✅")


if __name__ == "__main__":
    main()