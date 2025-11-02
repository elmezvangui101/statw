"""
Example usage of Play Type Efficiency Analyzer

This script demonstrates how to use the PlayTypeAnalyzer to analyze basketball play types.
"""

import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.advanced_metrics.play_type_analyzer import (
    PlayTypeAnalyzer,
    PlayType,
    PlayTypePattern
)


async def example_usage():
    """Example of how to use the PlayTypeAnalyzer."""
    
    # Note: This would require a real database connection and data
    # async with get_async_session() as db:
    #     analyzer = PlayTypeAnalyzer(db)
    #     
    #     # Analyze player play types
    #     player_analysis = await analyzer.analyze_player_play_types(
    #         player_id=12345,
    #         season=2024,
    #         min_possessions=50
    #     )
    #     
    #     print("Player Play Type Analysis:")
    #     for play_type, data in player_analysis.items():
    #         print(f"{play_type}:")
    #         print(f"  Frequency: {data['frequency_percent']}%")
    #         print(f"  Efficiency: {data['points_per_possession']} PPP")
    #         print(f"  Possessions: {data['possessions']}")
    #         print()
    #     
    #     # Get percentile rankings
    #     percentiles = await analyzer.get_play_type_percentiles(
    #         play_type="pick_and_roll",
    #         season=2024,
    #         position="PG"
    #     )
    #     
    #     print("Percentile Rankings:")
    #     print(f"90th percentile efficiency: {percentiles['percentiles']['90th']['efficiency']}")
    #     print()
    #     
    #     # Matchup analysis
    #     matchup = await analyzer.get_matchup_analysis(
    #         player_id=12345,
    #         opponent_team_id=67890,
    #         season=2024
    #     )
    #     
    #     print("Matchup Analysis:")
    #     for play_type, data in matchup['play_type_breakdown'].items():
    #         print(f"{play_type}: {data['frequency_percent']}% frequency")
    
    print("Play Type Analyzer Example")
    print("=========================")
    
    # Demonstrate pattern matching
    test_descriptions = [
        "Player drives to the basket for a layup",
        "Screen and roll to the basket",
        "Isolation play in the half court",
        "Catch and shoot 3-pointer",
        "Fast break layup",
        "Cut to the basket for a pass",
        "Post up near the baseline"
    ]
    
    print("Pattern Matching Examples:")
    print("-" * 40)
    
    for description in test_descriptions:
        matched_types = []
        for play_type in PlayType:
            if PlayTypePattern.match_play_type(description, play_type):
                matched_types.append(play_type.value)
        
        result = ", ".join(matched_types) if matched_types else "No match"
        print(f"'{description}' -> {result}")
    
    print()
    print("Play Type Definitions:")
    print("-" * 40)
    
    play_type_definitions = {
        "transition": "Possessions under 8 seconds, often fast breaks",
        "pick_and_roll": "Plays involving screens and rolls/pops",
        "isolation": "One-on-one situations with extended dribbling (>3 sec)",
        "post_up": "Close-range shots (<5 ft), back-to-basket situations",
        "spot_up": "Catch-and-shoot 3-point attempts",
        "cut": "Movement plays that receive passes"
    }
    
    for play_type, definition in play_type_definitions.items():
        print(f"{play_type.replace('_', ' ').title()}: {definition}")


if __name__ == "__main__":
    asyncio.run(example_usage())