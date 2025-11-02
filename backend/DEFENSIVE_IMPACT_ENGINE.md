# Defensive Impact Estimation Engine

A comprehensive backend service for calculating advanced defensive impact metrics in basketball analytics. This engine provides robust defensive impact estimates using available proxy data while gracefully handling missing lineup data and providing confidence levels for all estimates.

## Features

### Core Defensive Metrics
- **Opponent FG% Differential**: Measures how much worse opponents shoot when the player is on court
- **Defensive Rebound Rate**: Percentage of team defensive rebounds grabbed by the player
- **Steal Rate**: Steals per 100 possessions
- **Block Rate**: Blocks per 100 possessions
- **Defensive Box Plus-Minus**: Comprehensive defensive impact metric

### Advanced Features
- **Confidence Level Assessment**: All estimates include reliability scores (Very High, High, Medium, Low, Very Low)
- **Missing Data Handling**: Graceful degradation when lineup data is unavailable
- **Sample Size Validation**: Minimum thresholds for reliable estimates
- **Team-Level Analysis**: Calculate defensive impact for entire teams
- **Error Handling**: Robust error handling with fallback responses

## Architecture

### Core Classes

#### `DefensiveImpactEstimator`
Main service class for calculating defensive metrics.

```python
from app.services.advanced_metrics import DefensiveImpactEstimator

estimator = DefensiveImpactEstimator(db_session)
metrics = await estimator.calculate_defensive_impact(player_id, season, min_games=5)
```

#### `DefensiveImpactMetrics`
Data class containing all calculated metrics and confidence levels.

```python
@dataclass
class DefensiveImpactMetrics:
    # Core metrics
    opponent_fg_pct_differential: Optional[float]
    defensive_rebound_rate: Optional[float]
    steal_rate: Optional[float]
    block_rate: Optional[float]
    defensive_box_plus_minus: Optional[float]
    
    # Confidence levels
    fg_diff_confidence: ConfidenceLevel
    rebound_rate_confidence: ConfidenceLevel
    steal_rate_confidence: ConfidenceLevel
    block_rate_confidence: ConfidenceLevel
    dbpm_confidence: ConfidenceLevel
    
    # Sample data
    games_played: int
    total_minutes: float
    defensive_possessions: int
```

#### `ConfidenceLevel`
Enum defining reliability levels:
- `VERY_HIGH`: >95% confidence (30+ games, 700+ minutes)
- `HIGH`: 85-95% confidence (20+ games, 500+ minutes)
- `MEDIUM`: 70-85% confidence (15+ games, 400+ minutes)
- `LOW`: 50-70% confidence (10+ games, 300+ minutes)
- `VERY_LOW`: <50% confidence (insufficient data)

## API Endpoints

### Individual Player Analysis

```http
GET /api/v1/defensive-impact/{player_id}?season=2024&min_games=5
```

**Response:**
```json
{
  "player_id": 123,
  "season": 2024,
  "metrics": {
    "player_id": 123,
    "games_played": 35,
    "total_minutes": 1050.5,
    "opponent_fg_pct_differential": -0.025,
    "defensive_rebound_rate": 28.5,
    "steal_rate": 3.75,
    "block_rate": 3.17,
    "defensive_box_plus_minus": 2.1,
    "fg_diff_confidence": "high",
    "rebound_rate_confidence": "high",
    "steal_rate_confidence": "high",
    "block_rate_confidence": "high",
    "dbpm_confidence": "medium"
  },
  "calculation_date": "2024-10-31T19:40:59Z"
}
```

### Team-Level Analysis

```http
GET /api/v1/defensive-impact/team/{team_id}?season=2024&min_games=10
```

**Response:**
```json
{
  "team_id": 5,
  "season": 2024,
  "players": [
    {
      "player_id": 123,
      "player_name": "Breanna Stewart",
      "games_played": 40,
      "total_minutes": 1200.0,
      "opponent_fg_pct_differential": -0.025,
      "defensive_rebound_rate": 28.5,
      "steal_rate": 3.75,
      "block_rate": 3.17,
      "defensive_box_plus_minus": 2.1,
      "fg_diff_confidence": "high",
      "rebound_rate_confidence": "high",
      "steal_rate_confidence": "high",
      "block_rate_confidence": "high",
      "dbpm_confidence": "medium"
    }
  ],
  "total_players_analyzed": 12,
  "calculation_date": "2024-10-31T19:40:59Z"
}
```

### League Summary

```http
GET /api/v1/defensive-impact/summary?season=2024&min_games=20&limit=50
```

## Calculation Methodologies

### Opponent FG% Differential
- **Formula**: League Average FG% - Team FG% when player is on court
- **Interpretation**: Negative values indicate better defense
- **Data Source**: Team shooting performance during player's minutes
- **Confidence**: Based on games played and minutes played

### Defensive Rebound Rate
- **Formula**: (Player DR / Team DR per minute) × 100
- **Interpretation**: Percentage of team defensive rebounds
- **Data Source**: Player and team defensive rebound totals
- **Confidence**: Based on total minutes and defensive rebound count

### Steal Rate
- **Formula**: (Steals / Minutes) × 100
- **Interpretation**: Steals per 100 possessions
- **Data Source**: Player steal totals
- **Confidence**: Based on steals recorded and minutes played

### Block Rate
- **Formula**: (Blocks / Minutes) × 100
- **Interpretation**: Blocks per 100 possessions
- **Data Source**: Player block totals
- **Confidence**: Based on blocks recorded and minutes played

### Defensive Box Plus-Minus
- **Primary Method**: Uses direct DBPM data if available
- **Proxy Method**: Weighted combination of defensive components when direct data unavailable
- **Formula**: Base PM × 0.6 + (Steal component × 2.0) + (Block component × 1.5) + (Rebound component × 0.5)
- **Confidence**: Higher for direct data, medium for proxy calculations

## Data Requirements

### Minimum Thresholds
- **Individual Analysis**: 5+ games, 50+ minutes
- **Team Analysis**: 10+ games, 200+ minutes
- **High Confidence**: 30+ games, 700+ minutes

### Graceful Degradation
- Players with insufficient data return `None` values with `very_low` confidence
- Calculations continue with available metrics
- Error responses include fallback data structure

## Error Handling

### Common Scenarios
1. **Player Not Found**: Returns empty metrics with very low confidence
2. **Insufficient Data**: Returns partial metrics with appropriate confidence levels
3. **Database Errors**: Returns error message with empty data structure
4. **Missing Team Data**: Calculates individual metrics where possible

### Best Practices
- Always check confidence levels before making decisions
- Use minimum games thresholds for reliable analysis
- Consider multiple metrics rather than single values
- Account for position and team context

## Usage Examples

### Basic Player Analysis
```python
from app.services.advanced_metrics import calculate_player_defensive_impact

# Calculate defensive impact for a star player
metrics = await calculate_player_defensive_impact(
    db=db_session,
    player_id=123,
    season=2024,
    min_games=10
)

if metrics.dbpm_confidence.value in ['high', 'very_high']:
    print(f"Strong defender: DBPM = {metrics.defensive_box_plus_minus}")
```

### Team Defense Analysis
```python
from app.services.advanced_metrics import get_team_defensive_impact

# Get all players' defensive impact for a team
team_metrics = await get_team_defensive_impact(
    db=db_session,
    team_id=5,
    season=2024,
    min_games=15
)

# Find best defenders
top_defenders = [
    m for m in team_metrics 
    if m.defensive_box_plus_minus and m.defensive_box_plus_minus > 2.0
]
```

### Bulk Analysis
```python
# Analyze multiple players
player_ids = [123, 124, 125, 126]
tasks = [
    calculate_player_defensive_impact(db, pid, 2024, 10)
    for pid in player_ids
]
results = await asyncio.gather(*tasks)

# Filter for high-confidence estimates
reliable_defenders = [
    r for r in results 
    if r.dbpm_confidence.value in ['high', 'very_high']
]
```

## Configuration

### Confidence Thresholds
Confidence levels are automatically calculated based on:
- Games played
- Minutes played  
- Total defensive actions (steals, blocks, rebounds)
- Data availability and quality

### Caching
API responses are cached using Redis with configurable TTL:
- Player defensive impact: 1 hour
- Team defensive impact: 30 minutes
- League summary: 6 hours

## Testing

Run the test suite to validate functionality:

```bash
cd backend
python test_defensive_impact.py
```

**Test Coverage:**
- Individual player calculations
- Team-level analysis
- Confidence level validation
- Error handling scenarios
- Edge cases (missing data, insufficient samples)

## Integration

### With Existing Services
The defensive impact engine integrates seamlessly with:
- `StatsService`: Uses existing player statistics
- `PlayerService`: Validates player data
- `TeamService`: Provides team context
- `GameService`: Links to game-level data

### Database Dependencies
- `PlayerStats`: Core statistics (steals, blocks, rebounds, minutes)
- `Player`: Player information and team relationships
- `Team`: Team context and league averages
- `Game`: Game-level data for context

## Performance Considerations

- **Async/Await**: All database operations are asynchronous
- **Efficient Queries**: Optimized SQLAlchemy queries with proper indexing
- **Caching**: Redis caching for frequently accessed data
- **Batch Processing**: Support for bulk player analysis
- **Error Isolation**: Individual calculation failures don't affect bulk operations

## Future Enhancements

### Planned Features
1. **Lineup Analysis**: Defensive impact when playing with specific lineups
2. **Matchup Data**: Player vs. position defensive ratings
3. **Temporal Analysis**: Defensive impact trends over time
4. **Advanced Metrics**: Defensive Rating, Defensive Win Shares
5. **Machine Learning**: Predictive defensive impact modeling

### Data Sources
- **Play-by-Play**: More granular defensive events
- **Shot Charts**: Defensive shooting impact by zone
- **Tracking Data**: Advanced defensive positioning metrics
- **Video Analysis**: Qualitative defensive assessment integration

## Support and Maintenance

### Monitoring
- Log all calculation errors and performance metrics
- Track confidence level distributions
- Monitor data quality and availability

### Updates
- Regular confidence threshold calibration
- Metric methodology improvements
- Database schema optimizations
- API enhancement based on usage patterns