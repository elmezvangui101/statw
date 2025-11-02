#!/usr/bin/env python3
"""Quick test to verify the fix for fast break layup."""

import re

# Test the specific problematic case
description = "fast break layup"

# Transition patterns (updated)
transition_patterns = [
    r"fast break\s+(layup|layins|dunk|shot|score)",
    r"transition\s+(offense|score|layup|shot|dunk)",
]

# Post-up patterns (current)
post_up_patterns = [
    r"post up",
    r"layup(?!\s+for)",  # This matches "layup"
]

print(f"Testing: '{description}'")
print()

# Check transition patterns
print("Transition patterns:")
for pattern in transition_patterns:
    match = re.search(pattern, description.lower())
    if match:
        print(f"  ✓ Match: {pattern}")
    else:
        print(f"  ✗ No match: {pattern}")

print()

# Check post-up patterns
print("Post-up patterns:")
for pattern in post_up_patterns:
    match = re.search(pattern, description.lower())
    if match:
        print(f"  ✓ Match: {pattern}")
    else:
        print(f"  ✗ No match: {pattern}")

print()

# Test the combined logic
transition_match = any(re.search(p, description.lower()) for p in transition_patterns)
post_up_match = any(re.search(p, description.lower()) for p in post_up_patterns)

print(f"Transition matches: {transition_match}")
print(f"Post-up matches: {post_up_match}")
print()
print("With priority logic (check transition first):")
if transition_match:
    print("Result: transition (WINS)")
elif post_up_match:
    print("Result: post_up")
else:
    print("Result: no match")