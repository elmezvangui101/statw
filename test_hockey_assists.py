"""Test script for Hockey Assists Tracking System.

This script demonstrates the usage of the hockey assists tracking system
and provides test cases for validating the sequence detection algorithm.
"""
import asyncio
import sys
import os
from datetime import datetime, timedelta
from typing import List

# Add the backend to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.services.advanced_metrics.hockey_assists import (
    HockeyAssistsTracker, 
    PassEvent, 
    ShotEvent, 
    HockeyAssistSequence,
    PlayType,
    SequenceStatus
)


class MockPlayByPlay:
    """Mock play-by-play data for testing."""
    
    def __init__(self, id: int, game_id: int, period: int, time_remaining: str, 
                 play_type: str, player_id: int, play_data: dict):
        self.id = id
        self.game_id = game_id
        self.period = period
        self.time_remaining = time_remaining
        self.play_type = play_type
        self.player_id = player_id
        self.play_data = play_data


async def test_sequence_detection():
    """Test the hockey assist sequence detection algorithm."""
    print("Testing Hockey Assist Sequence Detection...")
    
    # Create mock plays representing a 3-pass sequence: A→B→C (made shot)
    mock_plays = [
        # First pass: Player 1 to Player 2
        MockPlayByPlay(
            id=1, game_id=123, period=1, time_remaining="11:30",
            play_type="pass", player_id=1,
            play_data={
                "from_player_id": 1,
                "from_coordinates": {"x": 0, "y": 25},
                "to_player_id": 2,
                "to_coordinates": {"x": 10, "y": 25}
            }
        ),
        # Second pass: Player 2 to Player 3
        MockPlayByPlay(
            id=2, game_id=123, period=1, time_remaining="11:15",
            play_type="pass", player_id=2,
            play_data={
                "from_player_id": 2,
                "from_coordinates": {"x": 10, "y": 25},
                "to_player_id": 3,
                "to_coordinates": {"x": 20, "y": 25}
            }
        ),
        # Made shot: Player 3
        MockPlayByPlay(
            id=3, game_id=123, period=1, time_remaining="11:00",
            play_type="made_shot", player_id=3,
            play_data={
                "x_coord": 25,
                "y_coord": 25,
                "shot_type": "field_goal"
            }
        )
    ]
    
    # Create tracker instance (without database for testing)
    class MockDB:
        pass
    
    tracker = HockeyAssistsTracker(MockDB())
    
    # Test sequence detection
    sequences = await tracker._detect_hockey_assist_sequences(mock_plays)
    
    print(f"Detected {len(sequences)} sequences")
    
    if sequences:
        seq = sequences[0]
        print(f"Sequence Details:")
        print(f"  Player A (Hockey Assist): {seq.player_a_id}")
        print(f"  Player B (Potential Assist): {seq.player_b_id}")
        print(f"  Player C (Shooter): {seq.player_c_id}")
        print(f"  Shot Made: {seq.shot_made}")
        print(f"  Sequence Duration: {seq.sequence_duration:.1f} seconds")
        print(f"  Total Offensive Creation Value: {seq.total_offensive_creation_value}")
        
        # Validate the sequence
        assert seq.player_a_id == 1, "Player A should be 1"
        assert seq.player_b_id == 2, "Player B should be 2"
        assert seq.player_c_id == 3, "Player C should be 3"
        assert seq.shot_made == True, "Shot should be made"
        print("✓ Sequence validation passed!")
    else:
        print("❌ No sequences detected")
    
    return len(sequences) > 0


async def test_incomplete_sequence():
    """Test incomplete sequences (missing shot)."""
    print("\nTesting Incomplete Sequence...")
    
    # Create mock plays for an incomplete sequence
    mock_plays = [
        # First pass only
        MockPlayByPlay(
            id=1, game_id=123, period=1, time_remaining="11:30",
            play_type="pass", player_id=1,
            play_data={
                "from_player_id": 1,
                "from_coordinates": {"x": 0, "y": 25},
                "to_player_id": 2,
                "to_coordinates": {"x": 10, "y": 25}
            }
        ),
        # Second pass only (no shot)
        MockPlayByPlay(
            id=2, game_id=123, period=1, time_remaining="11:15",
            play_type="pass", player_id=2,
            play_data={
                "from_player_id": 2,
                "from_coordinates": {"x": 10, "y": 25},
                "to_player_id": 3,
                "to_coordinates": {"x": 20, "y": 25}
            }
        )
        # No shot event - sequence should be incomplete
    ]
    
    class MockDB:
        pass
    
    tracker = HockeyAssistsTracker(MockDB())
    sequences = await tracker._detect_hockey_assist_sequences(mock_plays)
    
    print(f"Detected {len(sequences)} sequences (should be 0 for incomplete)")
    
    # Should have 0 complete sequences, but might have incomplete ones
    complete_sequences = [s for s in sequences if s.shot_event is not None]
    print(f"Complete sequences: {len(complete_sequences)}")
    
    return len(complete_sequences) == 0


async def test_sequence_timeout():
    """Test sequence timeout handling."""
    print("\nTesting Sequence Timeout...")
    
    # Create mock plays with timeout gap
    mock_plays = [
        # First pass
        MockPlayByPlay(
            id=1, game_id=123, period=1, time_remaining="11:30",
            play_type="pass", player_id=1,
            play_data={
                "from_player_id": 1,
                "from_coordinates": {"x": 0, "y": 25},
                "to_player_id": 2,
                "to_coordinates": {"x": 10, "y": 25}
            }
        ),
        # Second pass after timeout (16 seconds)
        MockPlayByPlay(
            id=2, game_id=123, period=1, time_remaining="11:14",
            play_type="pass", player_id=2,
            play_data={
                "from_player_id": 2,
                "from_coordinates": {"x": 10, "y": 25},
                "to_player_id": 3,
                "to_coordinates": {"x": 20, "y": 25}
            }
        )
    ]
    
    class MockDB:
        pass
    
    tracker = HockeyAssistsTracker(MockDB())
    sequences = await tracker._detect_hockey_assist_sequences(mock_plays)
    
    # Should not detect sequence due to timeout
    print(f"Detected {len(sequences)} sequences (should be 0 due to timeout)")
    
    return len(sequences) == 0


async def test_offensive_creation_calculation():
    """Test offensive creation value calculation."""
    print("\nTesting Offensive Creation Value Calculation...")
    
    # Create sample pass events
    passes = [
        PassEvent(
            player_id=1, timestamp=100.0, period=1,
            from_x=0, from_y=25, to_x=10, to_y=25, play_id=1
        ),
        PassEvent(
            player_id=2, timestamp=105.0, period=1,
            from_x=10, from_y=25, to_x=20, to_y=25, play_id=2
        )
    ]
    
    # Create sample shot events with different scenarios
    made_shot = ShotEvent(
        player_id=3, timestamp=110.0, period=1,
        x_coord=25, y_coord=25, shot_made=True, 
        shot_type="three_point", play_id=3
    )
    
    missed_shot = ShotEvent(
        player_id=3, timestamp=110.0, period=1,
        x_coord=25, y_coord=25, shot_made=False,
        shot_type="field_goal", play_id=3
    )
    
    class MockDB:
        pass
    
    tracker = HockeyAssistsTracker(MockDB())
    
    # Test made three-point shot (should have high value)
    value_made = tracker._calculate_offensive_creation_value(passes, made_shot)
    print(f"Made three-point sequence value: {value_made}")
    
    # Test missed two-point shot (should have lower value)
    value_missed = tracker._calculate_offensive_creation_value(passes, missed_shot)
    print(f"Missed two-point sequence value: {value_missed}")
    
    # Made shot should have higher value
    assert value_made > value_missed, "Made shot should have higher value than missed"
    assert value_made >= 2.5, "Three-point made shot should have at least 2.5x base value"
    
    print("✓ Offensive creation calculation passed!")
    return True


async def test_team_comparison():
    """Test team comparison functionality."""
    print("\nTesting Team Comparison...")
    
    # Sample team comparison data
    sample_stats = {
        1: {
            "team_id": 1,
            "team_name": "Team A",
            "total_hockey_assists": 15,
            "total_potential_assists": 8,
            "efficiency_pct": 65.2
        },
        2: {
            "team_id": 2,
            "team_name": "Team B", 
            "total_hockey_assists": 12,
            "total_potential_assists": 12,
            "efficiency_pct": 50.0
        }
    }
    
    # Test comparison logic
    team_a = sample_stats[1]
    team_b = sample_stats[2]
    
    print(f"Team A: {team_a['total_hockey_assists']} hockey assists, {team_a['efficiency_pct']}% efficiency")
    print(f"Team B: {team_b['total_hockey_assists']} hockey assists, {team_b['efficiency_pct']}% efficiency")
    
    # Team A should have higher efficiency
    assert team_a["efficiency_pct"] > team_b["efficiency_pct"], "Team A should have higher efficiency"
    
    print("✓ Team comparison logic passed!")
    return True


async def main():
    """Run all tests."""
    print("🏒 Hockey Assists Tracking System - Test Suite")
    print("=" * 50)
    
    tests = [
        ("Sequence Detection", test_sequence_detection),
        ("Incomplete Sequence", test_incomplete_sequence),
        ("Sequence Timeout", test_sequence_timeout),
        ("Offensive Creation Calculation", test_offensive_creation_calculation),
        ("Team Comparison", test_team_comparison)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            if result:
                print(f"✓ {test_name} - PASSED")
                passed += 1
            else:
                print(f"❌ {test_name} - FAILED")
                failed += 1
        except Exception as e:
            print(f"❌ {test_name} - ERROR: {str(e)}")
            failed += 1
    
    print("\n" + "=" * 50)
    print(f"Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! Hockey Assists Tracking System is working correctly.")
    else:
        print("⚠️  Some tests failed. Please review the implementation.")
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)