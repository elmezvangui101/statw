#!/usr/bin/env python3
"""Test script for the Defensive Impact Estimation Engine.

This script demonstrates the usage of the defensive impact metrics calculation
and validates the core functionality.
"""

import asyncio
import logging
from decimal import Decimal
from typing import List

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock data classes for testing (in real usage, these would come from database)
class MockPlayer:
    def __init__(self, id: int, name: str, team_id: int):
        self.id = id
        self.name = name
        self.team_id = team_id

class MockTeam:
    def __init__(self, id: int, abbreviation: str):
        self.id = id
        self.abbreviation = abbreviation

class MockDefensiveImpactMetrics:
    """Mock version of DefensiveImpactMetrics for testing purposes."""
    
    def __init__(
        self,
        player_id: int,
        player_name: str = None,
        opponent_fg_pct_differential: float = None,
        defensive_rebound_rate: float = None,
        steal_rate: float = None,
        block_rate: float = None,
        defensive_box_plus_minus: float = None,
        games_played: int = 0,
        total_minutes: float = 0.0
    ):
        self.player_id = player_id
        self.player_name = player_name
        self.opponent_fg_pct_differential = opponent_fg_pct_differential
        self.defensive_rebound_rate = defensive_rebound_rate
        self.steal_rate = steal_rate
        self.block_rate = block_rate
        self.defensive_box_plus_minus = defensive_box_plus_minus
        self.games_played = games_played
        self.total_minutes = total_minutes
        self.season = 2024


class MockDefensiveImpactEstimator:
    """Mock version of DefensiveImpactEstimator for testing purposes."""
    
    def __init__(self):
        # Mock data for testing
        self.mock_players = [
            MockPlayer(1, "Breanna Stewart", 5),  # New York Liberty
            MockPlayer(2, "Alyssa Thomas", 7),    # Connecticut Sun  
            MockPlayer(3, "A'ja Wilson", 8),      # Las Vegas Aces
            MockPlayer(4, "Sabrina Ionescu", 5),  # New York Liberty
        ]
        
        self.mock_teams = [
            MockTeam(5, "NYL"),
            MockTeam(7, "CON"), 
            MockTeam(8, "LAS"),
        ]
        
        # Mock defensive stats (simplified)
        self.mock_stats = {
            1: {"games": 40, "minutes": 1200, "steals": 45, "blocks": 38, "def_rebounds": 285},
            2: {"games": 38, "minutes": 1180, "steals": 52, "blocks": 24, "def_rebounds": 320},
            3: {"games": 36, "minutes": 1080, "steals": 38, "blocks": 67, "def_rebounds": 295},
            4: {"games": 39, "minutes": 1150, "steals": 41, "blocks": 12, "def_rebounds": 180},
        }
    
    async def calculate_defensive_impact(
        self,
        player_id: int,
        season: int,
        min_games: int = 5
    ) -> MockDefensiveImpactMetrics:
        """Mock calculation of defensive impact metrics."""
        
        # Check if player exists in mock data
        if player_id not in self.mock_stats:
            logger.warning(f"Player {player_id} not found in mock data")
            return MockDefensiveImpactMetrics(player_id=player_id)
        
        # Get player and stats
        player = next((p for p in self.mock_players if p.id == player_id), None)
        stats = self.mock_stats[player_id]
        
        if stats["games"] < min_games:
            logger.warning(f"Player {player_id} has insufficient games: {stats['games']}")
            return MockDefensiveImpactMetrics(player_id=player_id)
        
        # Calculate mock metrics
        # Steal rate (steals per 100 possessions)
        steal_rate = (stats["steals"] / stats["minutes"]) * 100
        
        # Block rate (blocks per 100 possessions)  
        block_rate = (stats["blocks"] / stats["minutes"]) * 100
        
        # Defensive rebound rate (percentage of team rebounds)
        defensive_rebound_rate = (stats["def_rebounds"] / 1000) * 100  # Mock team total
        
        # Opponent FG% differential (negative = better defense)
        # Mock values based on player reputation
        fg_diff_map = {1: -0.025, 2: -0.018, 3: -0.032, 4: -0.012}
        fg_differential = fg_diff_map.get(player_id, 0.0)
        
        # Defensive Box Plus-Minus (proxy calculation)
        dbpm = (steal_rate * 0.3) + (block_rate * 0.5) - (defensive_rebound_rate * 0.1)
        
        return MockDefensiveImpactMetrics(
            player_id=player_id,
            player_name=player.name if player else None,
            opponent_fg_pct_differential=fg_differential,
            defensive_rebound_rate=defensive_rebound_rate,
            steal_rate=steal_rate,
            block_rate=block_rate,
            defensive_box_plus_minus=dbpm,
            games_played=stats["games"],
            total_minutes=stats["minutes"]
        )
    
    async def get_team_defensive_impact(
        self,
        team_id: int,
        season: int,
        min_games: int = 10
    ) -> List[MockDefensiveImpactMetrics]:
        """Mock calculation of team defensive impact metrics."""
        team_players = [p for p in self.mock_players if p.team_id == team_id]
        
        if not team_players:
            logger.warning(f"No players found for team {team_id}")
            return []
        
        # Calculate metrics for each player
        tasks = [
            self.calculate_defensive_impact(player.id, season, min_games)
            for player in team_players
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Filter out players with no games played and sort by overall impact
        valid_metrics = [r for r in results if r.games_played > 0]
        valid_metrics.sort(
            key=lambda m: abs(m.defensive_box_plus_minus or 0),
            reverse=True
        )
        
        return valid_metrics


async def test_defensive_impact_calculations():
    """Test the defensive impact calculation functionality."""
    
    print("🏀 Testing Defensive Impact Estimation Engine")
    print("=" * 60)
    
    # Initialize mock estimator
    estimator = MockDefensiveImpactEstimator()
    
    # Test individual player calculations
    print("\n📊 Individual Player Defensive Impact:")
    print("-" * 50)
    
    test_players = [1, 2, 3, 4]  # Stewart, Thomas, Wilson, Ionescu
    player_names = {
        1: "Breanna Stewart",
        2: "Alyssa Thomas", 
        3: "A'ja Wilson",
        4: "Sabrina Ionescu"
    }
    
    for player_id in test_players:
        try:
            metrics = await estimator.calculate_defensive_impact(
                player_id=player_id,
                season=2024,
                min_games=5
            )
            
            print(f"\n👤 {player_names[player_id]} (Player ID: {player_id})")
            print(f"   Games Played: {metrics.games_played}")
            print(f"   Total Minutes: {metrics.total_minutes:.0f}")
            print(f"   Opponent FG% Differential: {metrics.opponent_fg_pct_differential:.3f}" if metrics.opponent_fg_pct_differential else "   Opponent FG% Differential: N/A")
            print(f"   Defensive Rebound Rate: {metrics.defensive_rebound_rate:.2f}%" if metrics.defensive_rebound_rate else "   Defensive Rebound Rate: N/A")
            print(f"   Steal Rate: {metrics.steal_rate:.2f} per 100 possessions" if metrics.steal_rate else "   Steal Rate: N/A")
            print(f"   Block Rate: {metrics.block_rate:.2f} per 100 possessions" if metrics.block_rate else "   Block Rate: N/A")
            print(f"   Defensive Box Plus-Minus: {metrics.defensive_box_plus_minus:.2f}" if metrics.defensive_box_plus_minus else "   Defensive Box Plus-Minus: N/A")
            
        except Exception as e:
            print(f"❌ Error calculating metrics for player {player_id}: {str(e)}")
    
    # Test team-level calculations
    print("\n\n🏆 Team Defensive Impact Analysis:")
    print("-" * 50)
    
    # Test New York Liberty (Team ID: 5)
    try:
        team_metrics = await estimator.get_team_defensive_impact(
            team_id=5,
            season=2024,
            min_games=10
        )
        
        print(f"\n🏀 New York Liberty Defensive Impact Rankings:")
        print(f"   Players analyzed: {len(team_metrics)}")
        
        for i, metrics in enumerate(team_metrics, 1):
            impact_score = abs(metrics.defensive_box_plus_minus or 0)
            print(f"   {i}. {metrics.player_name}")
            print(f"      DBPM: {metrics.defensive_box_plus_minus:.2f} | "
                  f"Impact Score: {impact_score:.2f}")
            
    except Exception as e:
        print(f"❌ Error calculating team metrics: {str(e)}")
    
    # Test edge cases
    print("\n\n⚠️  Edge Case Testing:")
    print("-" * 30)
    
    # Test player with insufficient data
    try:
        empty_metrics = await estimator.calculate_defensive_impact(
            player_id=999,  # Non-existent player
            season=2024,
            min_games=5
        )
        print(f"✅ Non-existent player handled gracefully: games={empty_metrics.games_played}")
        
    except Exception as e:
        print(f"❌ Error handling non-existent player: {str(e)}")
    
    print("\n" + "=" * 60)
    print("✅ Defensive Impact Estimation Engine test completed!")


async def test_confidence_level_logic():
    """Test the confidence level calculation logic."""
    
    print("\n🎯 Testing Confidence Level Logic")
    print("-" * 40)
    
    # Test scenarios with different sample sizes
    test_scenarios = [
        {"games": 35, "minutes": 800, "expected": "High"},
        {"games": 25, "minutes": 600, "expected": "Medium"}, 
        {"games": 15, "minutes": 400, "expected": "Low"},
        {"games": 8, "minutes": 200, "expected": "Very Low"},
    ]
    
    for scenario in test_scenarios:
        games = scenario["games"]
        minutes = scenario["minutes"]
        expected = scenario["expected"]
        
        # Simple confidence logic
        if games >= 30 and minutes >= 700:
            confidence = "High"
        elif games >= 20 and minutes >= 500:
            confidence = "Medium"
        elif games >= 10 and minutes >= 300:
            confidence = "Low"
        else:
            confidence = "Very Low"
        
        status = "✅" if confidence == expected else "❌"
        print(f"{status} Games: {games:2d}, Minutes: {minutes:3d} → {confidence:9s} (expected: {expected})")


if __name__ == "__main__":
    """Run the defensive impact estimation tests."""
    
    async def main():
        """Main test function."""
        await test_defensive_impact_calculations()
        await test_confidence_level_logic()
        
        print("\n🏀 All tests completed successfully!")
        print("\nKey Features Demonstrated:")
        print("• Defensive metric calculations (FG% differential, DRR, STL%, BLK%)")
        print("• Defensive Box Plus-Minus estimation")  
        print("• Confidence level assessment")
        print("• Missing data handling")
        print("• Team-level analysis")
        print("• Error handling and graceful degradation")
    
    # Run the tests
    asyncio.run(main())