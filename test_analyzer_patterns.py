#!/usr/bin/env python3
"""Test the actual play type analyzer patterns by simulating the logic."""

import sys
import os
sys.path.append('/workspace/backend')

# Import our analyzer
from app.services.advanced_metrics.play_type_analyzer import PlayTypePattern, PlayType

def test_updated_patterns():
    """Test the updated pattern matching with prioritization."""
    
    # Test cases that should have clear winners
    test_cases = [
        {
            'description': 'fast break layup',
            'expected': 'transition',  # Should prioritize transition
            'reason': 'Fast break should take precedence over layup'
        },
        {
            'description': 'backdoor cut for the dunk',
            'expected': 'cut',  # Should prioritize cut over dunk
            'reason': 'Cut should take precedence over generic dunk'
        },
        {
            'description': 'pick and roll with center',
            'expected': 'pick_and_roll',
            'reason': 'Clear pick and roll action'
        },
        {
            'description': 'catch and shoot 3-pointer',
            'expected': 'spot_up',
            'reason': 'Clear spot-up situation'
        },
        {
            'description': 'isolation play in the half court',
            'expected': 'isolation',
            'reason': 'Clear isolation action'
        },
        {
            'description': 'post up near the baseline',
            'expected': 'post_up',
            'reason': 'Clear post-up situation'
        }
    ]
    
    print("Testing Play Type Analyzer with Prioritization:")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        description = test['description']
        expected = test['expected']
        
        # Simulate the categorization logic from the analyzer
        matched_types = []
        for play_type in PlayType:
            if PlayTypePattern.match_play_type(description, play_type):
                matched_types.append(play_type.value)
        
        # Apply prioritization logic (order matters - check from most to least specific)
        play_type_order = [
            PlayType.CUT,
            PlayType.SPOT_UP,
            PlayType.PICK_AND_ROLL,
            PlayType.ISOLATION,
            PlayType.POST_UP,
            PlayType.TRANSITION
        ]
        
        # Find the first match in priority order
        result = None
        for play_type in play_type_order:
            if play_type.value in matched_types:
                result = play_type.value
                break
        
        status = '✓' if result == expected else '✗'
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} Test: '{description}'")
        print(f"   Expected: {expected}")
        print(f"   Got:      {result}")
        print(f"   Reason:   {test['reason']}")
        print(f"   All matches: {matched_types}")
        print()
    
    print(f"Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed!")
    else:
        print(f"❌ {failed} tests failed")
    
    # Show pattern coverage
    print("\nPattern Coverage Analysis:")
    print("-" * 40)
    
    for play_type in PlayType:
        patterns = PlayTypePattern.get_patterns_for_type(play_type)
        print(f"{play_type.value}: {len(patterns)} patterns")
        for pattern in patterns[:3]:  # Show first 3 patterns
            print(f"  - {pattern}")
        if len(patterns) > 3:
            print(f"  ... and {len(patterns) - 3} more")
        print()
    
    return failed == 0


if __name__ == "__main__":
    test_updated_patterns()