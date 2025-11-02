"""Unit tests for Play Type Analyzer."""
import pytest
from app.services.advanced_metrics.play_type_analyzer import (
    PlayTypePattern,
    PlayType
)


class TestPlayTypePattern:
    """Test cases for play type pattern matching."""
    
    def test_transition_patterns(self):
        """Test transition play type matching."""
        transition_phrases = [
            "fast break",
            "transition offense",
            "breakaway layup",
            "quick outlet pass",
            "steal and fast break"
        ]
        
        for phrase in transition_phrases:
            assert PlayTypePattern.match_play_type(phrase, PlayType.TRANSITION)
    
    def test_pick_and_roll_patterns(self):
        """Test pick and roll play type matching."""
        pick_roll_phrases = [
            "pick and roll",
            "screen and roll",
            "hedge on screen",
            "roll to basket",
            "pop after screen"
        ]
        
        for phrase in pick_roll_phrases:
            assert PlayTypePattern.match_play_type(phrase, PlayType.PICK_AND_ROLL)
    
    def test_isolation_patterns(self):
        """Test isolation play type matching."""
        isolation_phrases = [
            "isolation play",
            "one-on-one",
            "crossover dribble",
            "step back jumper",
            "create own shot"
        ]
        
        for phrase in isolation_phrases:
            assert PlayTypePattern.match_play_type(phrase, PlayType.ISOLATION)
    
    def test_post_up_patterns(self):
        """Test post-up play type matching."""
        post_up_phrases = [
            "post up",
            "back down defender",
            "hook shot",
            "layup in paint",
            "turnaround jumper"
        ]
        
        for phrase in post_up_phrases:
            assert PlayTypePattern.match_play_type(phrase, PlayType.POST_UP)
    
    def test_spot_up_patterns(self):
        """Test spot-up play type matching."""
        spot_up_phrases = [
            "catch and shoot",
            "spot up 3-pointer",
            "wide open 3",
            "corner 3",
            "kick out pass for 3"
        ]
        
        for phrase in spot_up_phrases:
            assert PlayTypePattern.match_play_type(phrase, PlayType.SPOT_UP)
    
    def test_cut_patterns(self):
        """Test cut play type matching."""
        cut_phrases = [
            "cut to basket",
            "backdoor cut",
            "curl cut",
            "v-cut to get open",
            "relocate to corner"
        ]
        
        for phrase in cut_phrases:
            assert PlayTypePattern.match_play_type(phrase, PlayType.CUT)
    
    def test_no_match_phrases(self):
        """Test phrases that should not match any play type."""
        no_match_phrases = [
            "inbounds pass",
            "jump ball",
            "team timeout",
            "foul on the play",
            "violation"
        ]
        
        for phrase in no_match_phrases:
            for play_type in PlayType:
                assert not PlayTypePattern.match_play_type(phrase, play_type)
    
    def test_edge_cases(self):
        """Test edge cases in pattern matching."""
        # Empty string
        assert not PlayTypePattern.match_play_type("", PlayType.TRANSITION)
        
        # None
        assert not PlayTypePattern.match_play_type(None, PlayType.TRANSITION)
        
        # Case insensitive
        assert PlayTypePattern.match_play_type("FAST BREAK", PlayType.TRANSITION)
        assert PlayTypePattern.match_play_type("Fast Break", PlayType.TRANSITION)
        
        # Partial matches
        assert PlayTypePattern.match_play_type(
            "Player executes a pick and roll with center", 
            PlayType.PICK_AND_ROLL
        )


if __name__ == "__main__":
    pytest.main([__file__])