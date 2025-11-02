"""Standalone test for Hockey Assists Tracking System.

This test validates the core algorithm without requiring the full backend setup.
"""
import asyncio
import sys
from typing import List
from dataclasses import dataclass
from enum import Enum


class PlayType(Enum):
    """Play types for hockey assist tracking."""
    PASS = "pass"
    SHOT = "shot"
    MADE_SHOT = "made_shot"
    MISSED_SHOT = "missed_shot"
    TURNOVER = "turnover"
    REBOUND = "rebound"


class SequenceStatus(Enum):
    """Status of hockey assist sequence."""
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass
class PassEvent:
    """Represents a pass event in a sequence."""
    player_id: int
    timestamp: float
    period: int
    from_x: float
    from_y: float
    to_x: float
    to_y: float
    play_id: int


@dataclass
class ShotEvent:
    """Represents a shot event."""
    player_id: int
    timestamp: float
    period: int
    x_coord: float
    y_coord: float
    shot_made: bool
    shot_type: str
    play_id: int


@dataclass
class HockeyAssistSequence:
    """Represents a complete hockey assist sequence (A→B→C)."""
    player_a_id: int  # First passer (gets hockey assist)
    player_b_id: int  # Second passer (gets potential assist)
    player_c_id: int  # Shooter
    game_id: int
    period: int
    timestamp: float
    shot_made: bool
    sequence_duration: float
    pass_events: List[PassEvent]
    shot_event: ShotEvent
    total_offensive_creation_value: float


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


class HockeyAssistsTrackerStandalone:
    """Standalone version of Hockey Assists Tracker for testing."""
    
    def __init__(self):
        self.sequence_timeout = 15.0  # seconds - max time for sequence completion
        self.max_sequence_distance = 50.0  # feet - max distance between pass locations
    
    def parse_timestamp(self, time_remaining: str, period: int) -> float:
        """Parse game time to seconds elapsed in game."""
        if not time_remaining:
            return float(period * 600)  # Default to end of period
        
        try:
            # Parse MM:SS format
            minutes, seconds = map(int, time_remaining.split(":"))
            time_elapsed = (period - 1) * 600 + (600 - (minutes * 60 + seconds))
            return float(time_elapsed)
        except:
            return float(period * 600)
    
    def calculate_distance(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """Calculate Euclidean distance between two points."""
        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    
    def is_spatially_continuous(self, sequence: dict, new_pass: PassEvent) -> bool:
        """Check if pass maintains spatial continuity."""
        if not sequence["passes"]:
            return True
        
        last_pass = sequence["passes"][-1]
        distance = self.calculate_distance(
            last_pass.to_x, last_pass.to_y,
            new_pass.from_x, new_pass.from_y
        )
        
        return distance <= self.max_sequence_distance
    
    def calculate_offensive_creation_value(
        self, 
        passes: List[PassEvent], 
        shot: ShotEvent
    ) -> float:
        """Calculate total offensive creation value for the sequence."""
        base_value = 1.0  # Base value for sequence completion
        
        # Factor in shot quality
        if shot.shot_made:
            if shot.shot_type == "three_point":
                base_value *= 2.5
            elif shot.shot_type == "field_goal":
                base_value *= 1.5
            else:
                base_value *= 1.0
        
        # Factor in sequence efficiency
        if len(passes) == 2:
            base_value *= 1.2  # Bonus for optimal 2-pass sequences
        
        # Factor in time efficiency
        sequence_time = shot.timestamp - passes[0].timestamp
        if sequence_time < 8.0:  # Fast break bonus
            base_value *= 1.3
        
        return round(base_value, 3)
    
    async def detect_hockey_assist_sequences(
        self, 
        plays: List[MockPlayByPlay]
    ) -> List[HockeyAssistSequence]:
        """Detect hockey assist sequences from play-by-play data."""
        sequences = []
        active_sequences = {}  # Store sequences in progress
        
        for play in plays:
            play_data = play.play_data or {}
            
            # Skip plays without valid player data
            if not play.player_id:
                continue
            
            current_timestamp = self.parse_timestamp(play.time_remaining, play.period)
            
            # Process different play types
            if play.play_type == "pass":
                await self._process_pass_event(
                    play, current_timestamp, active_sequences, sequences
                )
            elif play.play_type in ["shot", "made_shot", "missed_shot"]:
                await self._process_shot_event(
                    play, current_timestamp, active_sequences, sequences
                )
            elif play.play_type in ["turnover", "foul"]:
                await self._process_sequence_breaker(play, active_sequences)
        
        # Complete any remaining sequences (treat as failures)
        for seq_key in list(active_sequences.keys()):
            seq = active_sequences.pop(seq_key)
            if seq and seq["pass_count"] >= 2:
                sequences.append(self._create_incomplete_sequence(seq))
        
        return sequences
    
    async def _process_pass_event(
        self,
        play: MockPlayByPlay,
        timestamp: float,
        active_sequences: dict,
        completed_sequences: List[HockeyAssistSequence]
    ):
        """Process a pass event and update sequences."""
        play_data = play.play_data or {}
        
        # Extract pass details
        from_coords = play_data.get("from_coordinates", {})
        to_coords = play_data.get("to_coordinates", {})
        
        if not to_coords.get("player_id"):
            return
        
        pass_event = PassEvent(
            player_id=play_data.get("from_player_id", play.player_id),
            timestamp=timestamp,
            period=play.period,
            from_x=from_coords.get("x", 0),
            from_y=from_coords.get("y", 0),
            to_x=to_coords.get("x", 0),
            to_y=to_coords.get("y", 0),
            play_id=play.id
        )
        
        to_player_id = to_coords["player_id"]
        
        # Check if this pass completes a sequence
        sequence_key = f"{play.player_id}_{play.period}"
        
        if sequence_key in active_sequences:
            seq = active_sequences[sequence_key]
            
            # Validate sequence continuation
            if self._is_valid_sequence_continuation(seq, pass_event):
                seq["passes"].append(pass_event)
                seq["pass_count"] += 1
                seq["last_timestamp"] = timestamp
                
                # If we have 2 passes, wait for shot
                if seq["pass_count"] == 2:
                    seq["status"] = "awaiting_shot"
            else:
                # Invalid continuation, remove sequence
                active_sequences.pop(sequence_key, None)
        else:
            # Start new sequence with this pass
            active_sequences[sequence_key] = {
                "first_pass": pass_event,
                "passes": [pass_event],
                "pass_count": 1,
                "first_timestamp": timestamp,
                "last_timestamp": timestamp,
                "period": play.period,
                "game_id": play.game_id,
                "status": "in_progress"
            }
    
    async def _process_shot_event(
        self,
        play: MockPlayByPlay,
        timestamp: float,
        active_sequences: dict,
        completed_sequences: List[HockeyAssistSequence]
    ):
        """Process a shot event and complete sequences."""
        play_data = play.play_data or {}
        
        # Check all active sequences to see if this shot completes them
        expired_sequences = []
        
        for seq_key, seq in active_sequences.items():
            # Check if sequence has timed out
            if timestamp - seq["last_timestamp"] > self.sequence_timeout:
                expired_sequences.append(seq_key)
                continue
            
            # Check if shot player matches expected sequence
            if (seq["pass_count"] >= 2 and 
                play.player_id == seq["passes"][1].player_id):  # Second pass recipient
                
                # Complete the sequence
                shot_event = ShotEvent(
                    player_id=play.player_id,
                    timestamp=timestamp,
                    period=play.period,
                    x_coord=play_data.get("x_coord", 0),
                    y_coord=play_data.get("y_coord", 0),
                    shot_made=play.play_type == "made_shot",
                    shot_type=play_data.get("shot_type", "unknown"),
                    play_id=play.id
                )
                
                hockey_assist_seq = HockeyAssistSequence(
                    player_a_id=seq["first_pass"].player_id,
                    player_b_id=seq["passes"][1].player_id,
                    player_c_id=play.player_id,
                    game_id=play.game_id,
                    period=play.period,
                    timestamp=timestamp,
                    shot_made=shot_event.shot_made,
                    sequence_duration=timestamp - seq["first_timestamp"],
                    pass_events=seq["passes"],
                    shot_event=shot_event,
                    total_offensive_creation_value=self.calculate_offensive_creation_value(
                        seq["passes"], shot_event
                    )
                )
                
                completed_sequences.append(hockey_assist_seq)
                expired_sequences.append(seq_key)
        
        # Remove expired sequences
        for seq_key in expired_sequences:
            active_sequences.pop(seq_key, None)
    
    async def _process_sequence_breaker(self, play: MockPlayByPlay, active_sequences: dict):
        """Process events that break sequences (turnovers, fouls)."""
        # Remove sequences that involve the player involved in the breaking event
        player_id = play.player_id
        
        expired_sequences = []
        for seq_key, seq in active_sequences.items():
            if any(pass_.player_id == player_id for pass_ in seq["passes"]):
                expired_sequences.append(seq_key)
        
        for seq_key in expired_sequences:
            active_sequences.pop(seq_key, None)
    
    def _is_valid_sequence_continuation(self, sequence: dict, new_pass: PassEvent) -> bool:
        """Check if new pass continues a valid sequence."""
        # Check timing
        time_diff = new_pass.timestamp - sequence["last_timestamp"]
        if time_diff > self.sequence_timeout:
            return False
        
        # Check spatial continuity
        if not self.is_spatially_continuous(sequence, new_pass):
            return False
        
        # Check for excessive complexity (too many passes)
        if sequence["pass_count"] >= 2:
            return False
        
        return True
    
    def _create_incomplete_sequence(self, seq_data: dict) -> HockeyAssistSequence:
        """Create sequence object for incomplete sequences."""
        return HockeyAssistSequence(
            player_a_id=seq_data["first_pass"].player_id,
            player_b_id=seq_data["passes"][1].player_id if len(seq_data["passes"]) > 1 else None,
            player_c_id=None,
            game_id=seq_data["game_id"],
            period=seq_data["period"],
            timestamp=seq_data["last_timestamp"],
            shot_made=False,
            sequence_duration=seq_data["last_timestamp"] - seq_data["first_timestamp"],
            pass_events=seq_data["passes"],
            shot_event=None,
            total_offensive_creation_value=0.0
        )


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
    
    tracker = HockeyAssistsTrackerStandalone()
    
    # Test sequence detection
    sequences = await tracker.detect_hockey_assist_sequences(mock_plays)
    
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
        return False
    
    return True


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
    
    tracker = HockeyAssistsTrackerStandalone()
    
    # Test made three-point shot (should have high value)
    value_made = tracker.calculate_offensive_creation_value(passes, made_shot)
    print(f"Made three-point sequence value: {value_made}")
    
    # Test missed two-point shot (should have lower value)
    value_missed = tracker.calculate_offensive_creation_value(passes, missed_shot)
    print(f"Missed two-point sequence value: {value_missed}")
    
    # Made shot should have higher value
    assert value_made > value_missed, "Made shot should have higher value than missed"
    assert value_made >= 2.5, "Three-point made shot should have at least 2.5x base value"
    
    print("✓ Offensive creation calculation passed!")
    return True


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
    
    tracker = HockeyAssistsTrackerStandalone()
    sequences = await tracker.detect_hockey_assist_sequences(mock_plays)
    
    # Should not detect sequence due to timeout
    print(f"Detected {len(sequences)} sequences (should be 0 due to timeout)")
    
    return len(sequences) == 0


async def test_complex_sequence():
    """Test more complex multi-player sequences."""
    print("\nTesting Complex Multi-Player Sequence...")
    
    # Create sequence: Player 1 → Player 2 → Player 4 → Player 3 (shot)
    # This tests that we properly detect the final 2 passes that lead to the shot
    mock_plays = [
        # First pass: Player 1 to Player 2
        MockPlayByPlay(
            id=1, game_id=123, period=1, time_remaining="11:30",
            play_type="pass", player_id=1,
            play_data={
                "from_player_id": 1,
                "from_coordinates": {"x": 0, "y": 25},
                "to_player_id": 2,
                "to_coordinates": {"x": 8, "y": 22}
            }
        ),
        # Second pass: Player 2 to Player 4 (should create new sequence)
        MockPlayByPlay(
            id=2, game_id=123, period=1, time_remaining="11:20",
            play_type="pass", player_id=2,
            play_data={
                "from_player_id": 2,
                "from_coordinates": {"x": 8, "y": 22},
                "to_player_id": 4,
                "to_coordinates": {"x": 15, "y": 20}
            }
        ),
        # Third pass: Player 4 to Player 3 (should complete sequence)
        MockPlayByPlay(
            id=3, game_id=123, period=1, time_remaining="11:10",
            play_type="pass", player_id=4,
            play_data={
                "from_player_id": 4,
                "from_coordinates": {"x": 15, "y": 20},
                "to_player_id": 3,
                "to_coordinates": {"x": 22, "y": 18}
            }
        ),
        # Made shot by Player 3
        MockPlayByPlay(
            id=4, game_id=123, period=1, time_remaining="11:00",
            play_type="made_shot", player_id=3,
            play_data={
                "x_coord": 25,
                "y_coord": 25,
                "shot_type": "field_goal"
            }
        )
    ]
    
    tracker = HockeyAssightsTrackerStandalone()
    sequences = await tracker.detect_hockey_assist_sequences(mock_plays)
    
    print(f"Detected {len(sequences)} sequences from complex scenario")
    
    if sequences:
        seq = sequences[0]
        print(f"Complex sequence: Player {seq.player_a_id} → Player {seq.player_b_id} → Player {seq.player_c_id}")
        
        # Should detect the last 2-pass sequence: Player 4 → Player 3
        assert seq.player_a_id == 4, "Player A should be 4 (last passer)"
        assert seq.player_b_id == 3, "Player B should be 3 (shooter)"
        print("✓ Complex sequence detection passed!")
        return True
    else:
        print("❌ No complex sequences detected")
        return False


async def main():
    """Run all tests."""
    print("🏒 Hockey Assists Tracking System - Standalone Test Suite")
    print("=" * 60)
    
    tests = [
        ("Sequence Detection", test_sequence_detection),
        ("Offensive Creation Calculation", test_offensive_creation_calculation),
        ("Sequence Timeout", test_sequence_timeout),
        ("Complex Multi-Player Sequence", test_complex_sequence)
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
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! Hockey Assists Tracking System is working correctly.")
    else:
        print("⚠️  Some tests failed. Please review the implementation.")
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)