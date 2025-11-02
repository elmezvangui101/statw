# Shot Quality Metrics System

## Overview

The Shot Quality Metrics system provides advanced basketball analytics using shot chart x/y coordinates to calculate player shooting efficiency compared to league averages. This system calculates Expected Field Goal Percentage by zone, Actual FG% by player, and Shot Quality Index (Actual - Expected) with confidence intervals and sample size warnings.

## Key Features

### 🎯 Shot Zone Classification
- **Rim (0-3 ft)**: Close shots near the basket
- **Short Midrange (3-10 ft)**: Mid-range shots in the paint area
- **Long Midrange (10-16 ft)**: Extended mid-range shots
- **Corner 3**: 3-point attempts in the corners
- **Above-the-Break 3**: 3-point attempts not in corners

### 📊 Core Metrics

#### Shot Quality Index (SQI)
```
SQI = Actual FG% - Expected FG%
```
- Positive values indicate above-average efficiency
- Negative values indicate below-average efficiency
- Values > +5% considered "elite"
- Values < -5% considered "below average"

#### Expected FG% by Zone
Historical league averages used as baseline:
- **Rim**: 62.0%
- **Short Midrange**: 45.0%
- **Long Midrange**: 38.0%
- **Corner 3**: 38.0%
- **Above-the-Break 3**: 34.0%

### 📈 Statistical Features

#### Confidence Intervals
- 95% Wilson Score confidence intervals for FG%
- Helps assess statistical significance of results
- Wider intervals for smaller sample sizes

#### Sample Size Warnings
Minimum thresholds for reliable statistics:
- **Rim**: 50+ attempts
- **Short Midrange**: 40+ attempts
- **Long Midrange**: 30+ attempts
- **Corner 3**: 25+ attempts
- **Above-the-Break 3**: 35+ attempts

## File Structure

```
backend/app/services/advanced_metrics/
├── __init__.py
└── shot_quality.py
```

## Usage Examples

### Basic Usage

```python
from app.services.advanced_metrics import ShotQualityCalculator, ShotData

# Create shot data
shots = [
    ShotData(player_id=1, x_coordinate=0, y_coordinate=2.5, shot_made=True),
    ShotData(player_id=1, x_coordinate=23, y_coordinate=5, shot_made=False, shot_value=3),
    # ... more shots
]

# Calculate metrics
calculator = ShotQualityCalculator()
report = calculator.generate_shot_quality_report(shots, player_id=1)

print(f"Overall SQI: {report['overall_metrics']['shot_quality_index']:+.3f}")
```

### Player Comparison

```python
comparison = calculator.compare_players(
    player1_shots, player2_shots, player1_id=1, player2_id=2
)

for zone, data in comparison.items():
    sqi_diff = data['difference']['sqi_diff']
    print(f"{zone}: SQI difference = {sqi_diff:+.3f}")
```

### Team Analysis

```python
team_stats = calculate_team_shot_quality(team_shots, team_id=1)
for player_id, player_zones in team_stats['player_shot_quality'].items():
    print(f"Player {player_id} zones:", list(player_zones.keys()))
```

## Coordinate System

The system uses standard basketball court coordinates:
- **(0, 0)**: Center of the basket
- **X-axis**: -25 to +25 feet (court width)
- **Y-axis**: 0 to 47 feet (court length from baseline)

### Shot Zone Logic

```python
def classify_shot_zone(self, shot):
    distance = shot.distance_from_basket()
    
    if distance <= 3.0:
        return ShotZone.RIM
    elif distance <= 10.0:
        return ShotZone.SHORT_MIDRANGE
    elif distance <= 16.0:
        return ShotZone.LONG_MIDRANGE
    elif shot.is_corner_3():
        return ShotZone.CORNER_3
    else:
        return ShotZone.ABOVE_BREAK_3
```

## API Response Format

### Shot Quality Report

```json
{
  "player_id": 1,
  "total_shots": 150,
  "overall_metrics": {
    "actual_fg_pct": 0.456,
    "expected_fg_pct": 0.423,
    "shot_quality_index": 0.033
  },
  "zone_breakdown": {
    "rim": {
      "zone": "rim",
      "total_shots": 75,
      "made_shots": 48,
      "actual_fg_pct": 0.640,
      "expected_fg_pct": 0.620,
      "shot_quality_index": 0.020,
      "confidence_interval_95": [0.521, 0.748],
      "sample_size_warning": false
    }
  },
  "best_zone": {
    "zone": "above_break_3",
    "sqi": 0.080,
    "fg_pct": 0.420
  },
  "worst_zone": {
    "zone": "corner_3", 
    "sqi": -0.050,
    "fg_pct": 0.330
  },
  "insights": [
    "Elite efficiency in above_break_3 (+8.0%)",
    "Below average in corner_3 (-5.0%)"
  ],
  "sample_size_warnings": []
}
```

## Data Integration

### From Play-by-Play Data

```python
# Convert play-by-play events to shot data
def process_play_by_play_shots(play_by_play_data):
    shots = []
    for event in play_by_play_data:
        if event['event_type'] == 'field_goal_attempt':
            shot = ShotData(
                player_id=event['player_id'],
                x_coordinate=event['x_coordinate'],
                y_coordinate=event['y_coordinate'], 
                shot_made=event['result'] == 'made',
                shot_value=event['points']
            )
            shots.append(shot)
    return shots
```

### From Shot Chart APIs

The system can integrate with shot chart data from:
- NBA.com Stats API
- Second Spectrum tracking data
- Custom shot chart feeds

## Statistical Methodology

### Confidence Intervals

Uses Wilson Score interval for binomial proportions:

```
center = (p + z²/2n) / (1 + z²/n)
half_width = z * sqrt(p(1-p)/n + z²/4n²) / (1 + z²/n)
```

Where:
- `p` = sample proportion (made shots / total shots)
- `n` = sample size
- `z` = 1.96 for 95% confidence

### Sample Size Thresholds

Based on statistical power analysis and industry standards:
- Minimum 30 attempts for basic reliability
- Higher thresholds (40-50) for more precise zones
- Sample size warnings when below thresholds

## Use Cases

### Player Evaluation
- Identify player strengths and weaknesses by zone
- Compare players across similar shot profiles
- Detect efficiency changes over time

### Team Analytics
- Team shooting efficiency by area
- Player role optimization
- Lineup effectiveness analysis

### Betting & Fantasy
- Player prop efficiency analysis
- Team defense vs. shot location
- Historical matchup trends

### Coaching Applications
- Practice focus areas
- Shot selection analysis
- Player development tracking

## Performance Considerations

- Efficient zone classification using distance calculations
- Optimized confidence interval calculations
- Memory-efficient shot storage
- Suitable for real-time analysis

## Future Enhancements

### Planned Features
- **Shot Difficulty Adjustment**: Factor in defender distance
- **Context Sensitivity**: Clutch time, home/away adjustments
- **Temporal Analysis**: Game flow and momentum effects
- **Multi-Season Tracking**: Career-long efficiency trends
- **Weather/Altitude Effects**: Environmental factors
- **Defender Impact**: Shot difficulty based on defender positioning

### Advanced Analytics
- **Shot Quality Trends**: Performance over time
- **Matchup Analysis**: vs. specific defensive schemes
- **Spatial Analytics**: Heat map generation
- **Predictive Modeling**: Future performance forecasting

## Testing

Run the test suite to validate functionality:

```bash
python test_shot_quality_simple.py
```

Tests include:
- Shot zone classification accuracy
- Confidence interval calculations
- Sample size warning triggers
- Player comparison functionality

## Dependencies

- Python 3.8+
- NumPy (for statistical calculations)
- SciPy (for advanced statistics)
- Standard library modules: math, statistics, dataclasses

## License

Part of the StatW Analytics Platform
Copyright (c) 2025 StatW Analytics Team