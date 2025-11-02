# Consistency Score and Clutch Performance Metrics

## Overview

This module implements advanced basketball analytics for measuring player consistency and clutch performance using sophisticated statistical methods.

## Files

- `backend/app/services/advanced_metrics/consistency_clutch.py` - Main implementation
- `backend/test_consistency_clutch.py` - Test and demonstration script

## Algorithms Implemented

### 1. Consistency Score

**Purpose**: Measures player reliability and consistency across games within a season.

**Methodology**:
- **Coefficient of Variation (CV)**: SD/Mean for key statistics
- **Reliable Games**: Games within 20% of season average
- **Statistical Analysis**: Points, Rebounds, Assists, Minutes Played
- **Trend Analysis**: First half vs second half of season comparison

**Formula**:
```
CV = Standard Deviation / Mean
Reliability % = (Reliable Games / Total Games) × 100
Overall Score = Weighted average of stat-specific consistency scores
```

**Rating Scale**:
- Excellent: CV ≤ 0.25 AND Reliability ≥ 80%
- Good: CV ≤ 0.35 AND Reliability ≥ 65%
- Average: CV ≤ 0.50 AND Reliability ≥ 50%
- Below Average: CV ≤ 0.70 AND Reliability ≥ 35%
- Poor: CV > 0.70 OR Reliability < 35%

### 2. Clutch Performance

**Purpose**: Analyzes player performance in high-pressure situations.

**Definition of Clutch Time**:
- Last 5 minutes of 4th quarter or overtime periods
- Score differential ≤ 5 points

**Metrics Calculated**:
- **Shooting**: FG%, 3P%, FT%, True Shooting%
- **Usage**: Possessions, Usage Rate
- **Impact**: Plus/Minus, Points per Clutch Minute
- **Supporting**: Assists, Rebounds, Turnovers, Steals, Blocks

**Clutch Rating Formula**:
```
Shooting Efficiency (40%) = (FG% + TS%) / 2
Clutch Scoring (25%) = Points per Minute × 20 (scaled)
Impact Metrics (20%) = (Plus Minus + Assists + Rebounds) normalized
Clutch Opportunity (15%) = Minutes played (scaled)

Overall Rating = Weighted sum of components
```

**Grade Scale**:
- A+ (95-100), A (90-94), A- (85-89)
- B+ (80-84), B (75-79), B- (70-74)
- C+ (65-69), C (60-64), C- (55-59)
- D+ (50-54), D (45-49), F (0-44)

## Data Sources

### Database Tables Used
- `PlayerStats` - Game-by-game statistics
- `PlayByPlay` - Clutch time play identification
- `Game` - Game context and timing
- `Player` - Player information
- `Team` - Team identification

### Required Data Fields
- Basic stats: points, rebounds, assists, minutes_played
- Advanced metrics: true_shooting_pct, usage_rate, plus_minus
- Play-by-play: period, time_remaining, play_type, scores

## Usage

### Basic Usage

```python
from app.services.advanced_metrics.consistency_clutch import ConsistencyClutchMetrics

# Initialize service
metrics_service = ConsistencyClutchMetrics(db_session)

# Calculate consistency score
consistency = await metrics_service.calculate_consistency_score(
    player_id=123,
    season=2023,
    min_games=10
)

# Calculate clutch performance
clutch = await metrics_service.calculate_clutch_performance(
    player_id=123,
    season=2023,
    min_clutch_minutes=5.0
)
```

### Response Format

#### Consistency Score Response
```python
{
    'player_id': 123,
    'season': 2023,
    'games_played': 25,
    'overall_consistency_score': 78.5,
    'consistency_metrics': {
        'points': {
            'mean': 15.2,
            'std_dev': 4.1,
            'coefficient_of_variation': 0.270,
            'reliability_percentage': 72.0,
            'consistency_rating': 'Good'
        }
        # ... other stats
    },
    'trend_analysis': {
        'points': {
            'first_half_avg': 14.8,
            'second_half_avg': 15.6,
            'trend_percentage': 5.4,
            'improving': True
        }
        # ... other stats
    }
}
```

#### Clutch Performance Response
```python
{
    'player_id': 123,
    'season': 2023,
    'games_played': 30,
    'clutch_games_identified': 8,
    'total_clutch_minutes': 12.5,
    'clutch_performance': {
        'field_goal_percentage': 45.2,
        'true_shooting_percentage': 52.1,
        'points_per_clutch_minute': 1.8,
        'plus_minus': 8,
        'clutch_possessions': 15
    },
    'clutch_rating': {
        'rating': 'Good',
        'score': 78.3,
        'grade': 'B+'
    }
}
```

## Technical Implementation

### Key Features
- **Asynchronous Operations**: All database queries use async/await
- **Statistical Rigor**: Uses numpy for statistical calculations
- **Data Validation**: Handles missing data and edge cases
- **Performance Optimized**: Efficient SQL queries with proper indexing
- **Comprehensive Error Handling**: Graceful degradation with insufficient data

### Dependencies
- SQLAlchemy (async operations)
- pandas (data manipulation)
- numpy (statistical calculations)
- datetime (time-based analysis)

### Error Handling
- Insufficient games played
- Missing clutch time data
- Invalid season/player combinations
- Database connection issues

## Integration

The module is integrated into the `app.services.advanced_metrics` package and can be imported alongside other advanced metrics services.

```python
from app.services.advanced_metrics import ConsistencyClutchMetrics
```

## Testing

Run the test script to verify implementation:

```bash
cd backend
python test_consistency_clutch.py
```

Note: Tests require a properly configured database with test data.

## Performance Considerations

- Clutch time analysis requires play-by-play data
- Consistency analysis benefits from 15+ games for reliable results
- Database indexes on player_id, season, and game_date improve query performance
- Consider caching results for frequently accessed players

## Future Enhancements

- Add team-level consistency metrics
- Implement position-adjusted consistency scores
- Add opponent strength adjustments to clutch ratings
- Extend clutch definition to include other pressure situations
- Add multi-season consistency trending