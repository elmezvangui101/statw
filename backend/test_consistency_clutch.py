#!/usr/bin/env python3
"""
Test script for Consistency and Clutch Performance metrics.

This script demonstrates how to use the ConsistencyClutchMetrics class
to calculate player consistency scores and clutch performance metrics.
"""

import asyncio
import sys
import os
from sqlalchemy.ext.asyncio import AsyncSession

# Add the backend directory to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.advanced_metrics.consistency_clutch import ConsistencyClutchMetrics
from app.models.database import PlayerStats, Player, Team, Game, PlayByPlay
from app.core.database import Base, engine, AsyncSessionLocal


async def test_consistency_metrics():
    """Test consistency metrics calculation."""
    print("=" * 60)
    print("Testing Consistency Metrics")
    print("=" * 60)
    
    async with AsyncSessionLocal() as db:
        metrics_service = ConsistencyClutchMetrics(db)
        
        # Test with a sample player (you'd need to adjust player_id and season)
        # This is a demonstration - in practice you'd use real player IDs
        player_id = 1  # Example player ID
        season = 2023  # Example season
        
        try:
            result = await metrics_service.calculate_consistency_score(
                player_id=player_id,
                season=season,
                min_games=5  # Lower threshold for testing
            )
            
            print(f"Consistency Score for Player {player_id}, Season {season}:")
            print(f"Games Played: {result.get('games_played', 0)}")
            print(f"Status: {result.get('status', 'unknown')}")
            
            if result.get('status') == 'insufficient_data':
                print(f"Message: {result.get('message', 'No data available')}")
            elif result.get('status') == 'no_data':
                print("No data found for this player/season combination")
            else:
                print(f"Overall Consistency Score: {result.get('overall_consistency_score', 0)}")
                
                # Display consistency metrics for each stat
                consistency_metrics = result.get('consistency_metrics', {})
                for stat, data in consistency_metrics.items():
                    print(f"\n{stat.upper()} Consistency:")
                    print(f"  - Coefficient of Variation: {data.get('coefficient_of_variation', 0):.3f}")
                    print(f"  - Reliability Percentage: {data.get('reliability_percentage', 0):.1f}%")
                    print(f"  - Consistency Rating: {data.get('consistency_rating', 'N/A')}")
                    print(f"  - Mean: {data.get('mean', 0):.1f}")
                    print(f"  - Standard Deviation: {data.get('std_dev', 0):.1f}")
        
        except Exception as e:
            print(f"Error calculating consistency metrics: {e}")
            print("This is expected if no data exists for the test parameters")


async def test_clutch_performance():
    """Test clutch performance calculation."""
    print("\n" + "=" * 60)
    print("Testing Clutch Performance Metrics")
    print("=" * 60)
    
    async with AsyncSessionLocal() as db:
        metrics_service = ConsistencyClutchMetrics(db)
        
        # Test with a sample player
        player_id = 1  # Example player ID
        season = 2023  # Example season
        
        try:
            result = await metrics_service.calculate_clutch_performance(
                player_id=player_id,
                season=season,
                min_clutch_minutes=2.0  # Lower threshold for testing
            )
            
            print(f"Clutch Performance for Player {player_id}, Season {season}:")
            print(f"Games Played: {result.get('games_played', 0)}")
            print(f"Clutch Games Identified: {result.get('clutch_games_identified', 0)}")
            print(f"Total Clutch Minutes: {result.get('total_clutch_minutes', 0)}")
            
            status = result.get('status', 'unknown')
            print(f"Status: {status}")
            
            if status == 'insufficient_clutch_time':
                print(f"Message: {result.get('message', 'Insufficient clutch time')}")
            elif status == 'no_data':
                print("No games found for this player/season combination")
            else:
                clutch_performance = result.get('clutch_performance', {})
                clutch_rating = result.get('clutch_rating', {})
                
                print(f"\nClutch Performance Summary:")
                print(f"  - Field Goal %: {clutch_performance.get('field_goal_percentage', 0):.1f}%")
                print(f"  - True Shooting %: {clutch_performance.get('true_shooting_percentage', 0):.1f}%")
                print(f"  - Points per Clutch Minute: {clutch_performance.get('points_per_clutch_minute', 0):.2f}")
                print(f"  - Plus/Minus: {clutch_performance.get('plus_minus', 0)}")
                
                print(f"\nClutch Rating:")
                print(f"  - Overall Rating: {clutch_rating.get('rating', 'N/A')}")
                print(f"  - Score: {clutch_rating.get('score', 0)}/100")
                print(f"  - Grade: {clutch_rating.get('grade', 'N/A')}")
        
        except Exception as e:
            print(f"Error calculating clutch performance: {e}")
            print("This is expected if no data exists for the test parameters")


async def demonstrate_metrics_concepts():
    """Demonstrate the concepts behind the metrics."""
    print("\n" + "=" * 60)
    print("Metrics Concepts and Methodologies")
    print("=" * 60)
    
    print("""
CONSISTENCY SCORE:
- Measures player reliability using Coefficient of Variation (CV = SD/Mean)
- Identifies 'reliable' games within 20% of season average
- Analyzes key stats: Points, Rebounds, Assists, Minutes Played
- Provides trend analysis (first half vs second half of season)
- Rating scale: Excellent > Good > Average > Below Average > Poor

CLUTCH PERFORMANCE:
- Analyzes performance in last 5 minutes with score within 5 points
- Tracks clutch shooting percentages (FG%, 3P%, FT%, TS%)
- Calculates clutch usage rate and +/- impact
- Provides weighted performance ratings
- Grade scale: A+ to F based on comprehensive performance

USAGE EXAMPLE:
```python
from app.services.advanced_metrics.consistency_clutch import ConsistencyClutchMetrics

# Initialize service
metrics_service = ConsistencyClutchMetrics(db_session)

# Calculate consistency score
consistency = await metrics_service.calculate_consistency_score(
    player_id=player_id,
    season=2023,
    min_games=10
)

# Calculate clutch performance  
clutch = await metrics_service.calculate_clutch_performance(
    player_id=player_id,
    season=2023,
    min_clutch_minutes=5.0
)
```
""")


async def main():
    """Main test function."""
    try:
        # Demonstrate the concepts
        await demonstrate_metrics_concepts()
        
        # Test consistency metrics (will likely show no data for test parameters)
        await test_consistency_metrics()
        
        # Test clutch performance (will likely show no data for test parameters)
        await test_clutch_performance()
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        print("This is expected if database is not set up or no test data exists")


if __name__ == "__main__":
    print("Consistency and Clutch Performance Metrics Test")
    print("This script demonstrates the new advanced metrics implementation.")
    print("Database connection is required for actual calculations.\n")
    
    # Run the tests
    asyncio.run(main())