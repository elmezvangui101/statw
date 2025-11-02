# Play Type Efficiency Analyzer

Advanced basketball analytics service for analyzing play type efficiency and frequency using text pattern matching on play-by-play data.

## Features

### Play Types Analyzed
1. **Transition** - Possessions under 8 seconds (fast breaks, quick scores)
2. **Pick and Roll** - Screen/roll combinations and variations
3. **Isolation** - One-on-one situations with extended dribbling (>3 sec)
4. **Post-Up** - Close-range shots (<5 ft), back-to-basket situations
5. **Spot-Up** - Catch-and-shoot 3-point attempts
6. **Cut** - Movement plays that receive passes

### Key Metrics
- **Frequency** - Percentage of possessions for each play type
- **Efficiency** - Points per possession (PPP)
- **Percentile Rankings** - Performance rankings by position
- **Success Rate** - Percentage of possessions resulting in points

## Usage

### Basic Player Analysis

```python
from app.services.advanced_metrics.play_type_analyzer import PlayTypeAnalyzer

async def analyze_player(player_id: int, season: int):
    async with get_async_session() as db:
        analyzer = PlayTypeAnalyzer(db)
        
        results = await analyzer.analyze_player_play_types(
            player_id=player_id,
            season=season,
            min_possessions=50  # Minimum possessions required
        )
        
        for play_type, data in results.items():
            print(f"{play_type}:")
            print(f"  Frequency: {data['frequency_percent']}%")
            print(f"  Efficiency: {data['points_per_possession']} PPP")
            print(f"  Possessions: {data['possessions']}")
```

### Team Analysis

```python
# Analyze team performance
team_results = await analyzer.analyze_team_play_types(
    team_id=team_id,
    season=season,
    opponent_id=None,  # Optional: specific opponent
    min_possessions=100
)
```

### Percentile Rankings

```python
# Get percentile rankings for specific play type and position
percentiles = await analyzer.get_play_type_percentiles(
    play_type="pick_and_roll",
    season=season,
    position="PG"  # Optional: filter by position
)
```

### Matchup Analysis

```python
# Analyze player performance against specific defense
matchup = await analyzer.get_matchup_analysis(
    player_id=player_id,
    opponent_team_id=opponent_id,
    season=season
)
```

## Pattern Matching

The analyzer uses regex patterns to categorize play descriptions:

### Transition Patterns
- "fast break", "transition", "breakaway", "quick", "outlet"
- Detects fast-paced scoring opportunities

### Pick and Roll Patterns
- "pick and roll", "screen", "roll", "pop", "hedge"
- Identifies ball-screen actions

### Isolation Patterns
- "isolation", "iso", "one-on-one", "create"
- Finds individual offensive actions

### Post-Up Patterns
- "post up", "back down", "hook shot", "in paint"
- Recognizes interior positioning

### Spot-Up Patterns
- "catch and shoot", "spot up", "3-pointer", "wide open"
- Identifies catch-and-shoot situations

### Cut Patterns
- "cut", "backdoor", "curl", "relocate"
- Finds movement-based plays

## Response Format

### Player Analysis Response
```python
{
    "transition": {
        "frequency_percent": 15.2,
        "possessions": 45,
        "points_per_possession": 1.28,
        "total_points": 58,
        "successful_plays_count": 38,
        "play_types": {
            "frequency": "medium",
            "efficiency": "good"
        }
    },
    "pick_and_roll": {
        "frequency_percent": 22.8,
        "possessions": 68,
        "points_per_possession": 1.15,
        # ... additional metrics
    }
}
```

### Percentile Rankings Response
```python
{
    "play_type": "pick_and_roll",
    "position": "PG",
    "season": 2024,
    "total_players": 45,
    "percentiles": {
        "90th": {"frequency": 28.5, "efficiency": 1.45},
        "75th": {"frequency": 22.1, "efficiency": 1.25},
        "50th": {"frequency": 15.8, "efficiency": 1.10},
        "25th": {"frequency": 10.2, "efficiency": 0.95},
        "10th": {"frequency": 6.5, "efficiency": 0.78}
    },
    "leaderboard": [
        {
            "player_id": 12345,
            "player_name": "Player Name",
            "position": "PG",
            "team": "ABC",
            "frequency_percent": 25.2,
            "efficiency": 1.35,
            "frequency_percentile": 88.5,
            "efficiency_percentile": 82.3,
            "overall_percentile": 85.4
        }
        # ... more players
    ]
}
```

## Integration with Existing Services

The Play Type Analyzer integrates with:

- **StatsService** - Extends existing statistical analysis
- **PlayerService** - Provides player-specific insights
- **GameService** - Analyzes game-level play type trends

### API Integration

```python
from app.services.stats_service import StatsService

# Extend existing play type efficiency method
async def get_play_type_efficiency_enhanced(
    self,
    season: int,
    play_type: str,
    limit: int = 10
):
    async with get_async_session() as db:
        analyzer = PlayTypeAnalyzer(db)
        
        # Get enhanced analysis
        results = await analyzer.get_play_type_percentiles(
            play_type=play_type,
            season=season
        )
        
        return results['leaderboard'][:limit]
```

## Requirements

- Python 3.8+
- SQLAlchemy with async support
- PostgreSQL database
- Play-by-play data in `play_by_play` table

### Database Schema Requirements

The analyzer expects the following columns in the `play_by_play` table:
- `description` (Text) - Play description for pattern matching
- `play_data` (JSON) - Additional play metadata
- `time_remaining` (String) - Game time
- `player_id` (Integer) - Player identifier
- `team_id` (Integer) - Team identifier

## Testing

Run the test suite:

```bash
cd backend
python -m pytest tests/test_play_type_analyzer.py -v
```

Test coverage includes:
- Pattern matching accuracy
- Edge case handling
- Data processing logic
- Response format validation

## Performance Considerations

- Minimum possession thresholds prevent statistical noise
- Async database operations for scalability
- Efficient pattern matching with compiled regex
- Caching opportunities for frequent queries

## Future Enhancements

1. **Machine Learning Integration**
   - Train models on pattern classifications
   - Automatic pattern discovery
   - Confidence scoring

2. **Real-time Analysis**
   - Live play type tracking
   - In-game adjustments
   - Momentum indicators

3. **Advanced Metrics**
   - Shot quality integration
   - Defensive impact correlation
   - Predictive modeling

4. **Visualization Support**
   - Play type heatmaps
   - Efficiency trends
   - Comparative analysis charts