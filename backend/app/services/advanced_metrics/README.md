# Matchup-Specific Stats Calculator

Advanced statistical analysis service for betting and fantasy sports analysis, providing detailed performance metrics based on specific game contexts and matchup conditions.

## Overview

This service provides sophisticated statistical analysis for sports analytics, specifically designed for:

- **Betting Analysis**: Identify profitable betting edges using advanced statistical methods
- **Fantasy Sports**: Generate accurate player projections incorporating matchup context
- **Performance Analysis**: Deep dive into player/team performance under specific conditions

## Key Features

### 1. Performance vs Specific Teams
- Analyze historical performance against specific opponents
- Statistical significance testing
- Confidence intervals for reliability assessment
- Context-aware adjustments

### 2. Home vs Away Splits
- Comprehensive home/away performance analysis
- Statistical variance and reliability metrics
- Coefficient of variation calculations
- Multiple confidence interval support (90%, 95%)

### 3. Defense Ranking Analysis
- Performance vs Top 5 defenses
- Performance vs Bottom 5 defenses  
- Middle-tier defense comparison
- Dynamic ranking integration

### 4. Back-to-Back Game Impact
- Performance analysis in back-to-back scenarios
- Rest day effect quantification
- Fatigue impact measurement
- Reliability scoring based on sample size

### 5. Rest Days Effect (0,1,2,3+ days)
- Granular rest day analysis
- Performance degradation/gain measurement
- Context-aware adjustments
- Statistical validation

### 6. Advanced Statistical Methods
- **Confidence Intervals**: 90% and 95% confidence levels
- **Sample Size Requirements**: Minimum thresholds for reliability
- **Reliability Scoring**: 0.0 to 1.0 scale based on statistical power
- **Coefficient of Variation**: Measure of consistency
- **T-Statistical Testing**: Significance validation

## Usage Examples

### Basic Matchup Analysis

```python
from app.services.advanced_metrics import MatchupStatsCalculator

# Initialize calculator
calculator = MatchupStatsCalculator()

# Analyze performance vs specific team
matchup_stats = calculator.calculate_performance_vs_specific_team(
    player_stats=player_dataframe,
    target_team_id="team_B"
)

for stat, data in matchup_stats.items():
    print(f"{stat}: {data.value:.2f} ± {data.confidence_interval[1] - data.value:.2f}")
```

### Fantasy Projections with Context

```python
# Generate fantasy projection with full context
projection = calculator.calculate_fantasy_projection_with_context(
    player_stats=player_dataframe,
    upcoming_opponent='team_B',
    is_home=True,
    rest_days=2,
    game_schedule=schedule_dataframe,
    defense_rankings=rankings_dataframe
)

for stat, data in projection['projections'].items():
    print(f"{stat}: {data['projected_value']:.2f} "
          f"[{data['confidence_interval'][0]:.2f}, {data['confidence_interval'][1]:.2f}]")
```

### Betting Edge Analysis

```python
from app.services.advanced_metrics import BettingAnalysisTool

betting_tool = BettingAnalysisTool(calculator)

market_lines = {
    'points': 18.5,
    'assists': 5.5,
    'rebounds': 7.5
}

context = {
    'opponent': 'team_B',
    'is_home': True,
    'rest_days': 2
}

edges = betting_tool.calculate_betting_edges(
    player_stats=player_dataframe,
    market_lines=market_lines,
    context=context,
    game_schedule=schedule_dataframe,
    defense_rankings=rankings_dataframe
)
```

## Data Requirements

### Player Stats DataFrame
Required columns:
- `player_id`: Unique player identifier
- `team_id`: Player's team identifier
- `opponent_team_id`: Opponent team identifier
- `game_date`: Date of the game
- `is_home`: Boolean indicating home/away status
- Statistical columns: `points`, `assists`, `rebounds`, `steals`, `blocks`, `turnovers`, `minutes`

### Defense Rankings DataFrame
Required columns:
- `team_id`: Team identifier
- `defense_rank`: Numerical ranking (1 = best defense)

### Game Schedule DataFrame
Required columns:
- `team_id`: Team identifier
- `game_date`: Scheduled game date

## Statistical Methodology

### Confidence Intervals
- Uses t-distribution for small samples
- 90% and 95% confidence levels supported
- Proper handling of sample size limitations

### Reliability Scoring
- Based on minimum sample size requirements
- Category-specific thresholds:
  - Matchup-specific: 10 games
  - Home/away: 20 games
  - Defense ranking: 12 games
  - Rest days: 15 games
  - Back-to-back: 8 games

### Sample Size Requirements
The service implements minimum sample size requirements for statistical reliability:
- Prevents overfitting with small samples
- Provides reliability scores (0.0-1.0)
- Warns users about low-confidence predictions

## API Endpoints

The service is designed to integrate with FastAPI applications and can be exposed through REST endpoints for real-time analysis.

### Example Endpoints:

```
GET /api/v1/stats/matchup/{player_id}/{opponent_id}
POST /api/v1/fantasy/projections
POST /api/v1/betting/edges
GET /api/v1/stats/splits/{player_id}
```

## Error Handling

The service includes robust error handling:
- Validates input data format
- Handles missing or incomplete data
- Provides informative error messages
- Maintains operation with reduced functionality when possible

## Performance Considerations

- Optimized for pandas DataFrame operations
- Efficient statistical calculations
- Caching-friendly architecture
- Scalable to large datasets

## Testing

The service includes comprehensive test coverage:
- Unit tests for all statistical methods
- Integration tests for full workflows
- Sample data generators for testing
- Performance benchmarks

Run tests with:
```bash
python test_matchup_stats_standalone.py
```

## Dependencies

- pandas: Data manipulation and analysis
- numpy: Numerical computations
- scipy: Statistical functions
- datetime: Date/time handling

## Installation

1. Ensure all dependencies are installed
2. Place the service in your backend services directory
3. Import and initialize as shown in examples
4. Configure minimum sample sizes if needed

## Contributing

When extending this service:
1. Maintain statistical rigor
2. Add comprehensive tests
3. Document all new features
4. Follow existing code patterns
5. Ensure backward compatibility

## License

This service is part of the advanced sports analytics backend infrastructure.