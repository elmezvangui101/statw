#!/usr/bin/env python3
"""Direct test of play type pattern matching without app dependencies."""

import re
from enum import Enum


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
    def get_transition_patterns() -> list:
        """Patterns for transition plays (<8 sec possessions)."""
        return [
            r"fast break",
            r"transition",
            r"fastbreak",
            r"breakaway",
            r"quick",
            r"immediate",
            r"run",
            r"outlet",
            r"steal.*fast",
            r"rebound.*fast",
            r"steal.*break",
        ]
    
    @staticmethod
    def get_pick_and_roll_patterns() -> list:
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
    def get_isolation_patterns() -> list:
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
    def get_post_up_patterns() -> list:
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
            r"layup",
            r"dunk",
            r"hook shot",
            r"turnaround",
            r"fadeaway",
            r"baseline",
            r"elbow",
            r"in the lane",
        ]
    
    @staticmethod
    def get_spot_up_patterns() -> list:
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
    def get_cut_patterns() -> list:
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
    def get_patterns_for_type(cls, play_type: PlayType) -> list:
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


def test_pattern_matching():
    """Test the pattern matching functionality."""
    test_cases = [
        ("fast break layup", PlayType.TRANSITION),
        ("pick and roll with center", PlayType.PICK_AND_ROLL),
        ("isolation play in the half court", PlayType.ISOLATION),
        ("catch and shoot 3-pointer", PlayType.SPOT_UP),
        ("post up near the baseline", PlayType.POST_UP),
        ("cut to the basket", PlayType.CUT),
        ("inbounds pass", None),
        ("Screen and roll to the basket", PlayType.PICK_AND_ROLL),
        ("wide open corner 3", PlayType.SPOT_UP),
        ("backdoor cut for the dunk", PlayType.CUT),
        ("", None),
        (None, None),
    ]
    
    print("Testing Play Type Pattern Matching:")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for description, expected_type in test_cases:
        matched_types = []
        for play_type in PlayType:
            if PlayTypePattern.match_play_type(description, play_type):
                matched_types.append(play_type.value)
        
        result = ', '.join(matched_types) if matched_types else 'No match'
        expected = expected_type.value if expected_type else 'No match'
        status = '✓' if result == expected else '✗'
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} Test: '{description}'")
        print(f"   Expected: {expected}")
        print(f"   Got:      {result}")
        print()
    
    print(f"Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed!")
    else:
        print(f"❌ {failed} tests failed")
    
    return failed == 0


if __name__ == "__main__":
    test_pattern_matching()