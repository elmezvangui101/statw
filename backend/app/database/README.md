# StatW Advanced Analytics Database Schema

## Overview

This document describes the advanced analytics database schema for StatW's basketball analytics engine. The schema includes 8 specialized tables designed to track advanced basketball metrics with proper indexing, foreign key relationships, and partitioning for optimal performance with large datasets.

## Architecture Design

### Core Principles

1. **Performance Optimized**: Partitioning by season for large tables
2. **Relationship Integrity**: Comprehensive foreign key constraints
3. **Data Validation**: Extensive check constraints for data quality
4. **Scalable Design**: Indexing strategy for common query patterns
5. **Analytics Ready**: Pre-calculated metrics with contextual data

### Partitioning Strategy

All main analytics tables are partitioned by season (`season` column) using PostgreSQL range partitioning:

```sql
CREATE TABLE table_name PARTITION OF table_name
FOR VALUES FROM (2020) TO (MAXVALUE)
```

This ensures:
- Efficient data archival
- Faster queries on current seasons
- Simplified maintenance operations

## Advanced Analytics Tables

### 1. Potential Assists (`potential_assists`)

**Purpose**: Tracks potential assists - passes that lead to shot attempts but don't result in official assists.

**Key Metrics**:
- `total_potential_assists`: Count of potential assists
- `pass_to_shot_conversion_rate`: Percentage of potential assists leading to shots
- `potential_assist_value`: Estimated point value created

**Use Cases**:
- Identify playmakers who create shot opportunities
- Evaluate court vision and passing accuracy
- Context for traditional assist statistics

### 2. Hockey Assists (`hockey_assists`)

**Purpose**: Tracks hockey assists - the pass before the assist, measuring secondary playmaking.

**Key Metrics**:
- `total_hockey_assists`: Count of hockey assists
- `hockey_assist_efficiency`: Efficiency of hockey assists leading to scoring
- `time_since_hockey_assist_seconds`: Timing analysis

**Use Cases**:
- Measure secondary playmaking ability
- Identify players who create opportunities for playmakers
- Evaluate offensive system complexity

### 3. Play Type Efficiency (`play_type_efficiency`)

**Purpose**: Tracks efficiency by specific play types (isolation, pick-and-roll, etc.).

**Key Metrics**:
- `play_type`: Categorized play type
- `points_per_play`: Efficiency metric for each play type
- Specialized metrics for each play type (isolation, P&R, transition, etc.)

**Play Types Tracked**:
- Isolation (`isolation`)
- Pick and Roll (`pick_and_roll`)
- Pick and Pop (`pick_and_pop`)
- Transition (`transition`)
- Post Up (`post_up`)
- Offense Through Screens (`offense_through_screens`)
- Cuts (`cuts`)
- Hand Off (`hand_off`)
- Spot Up (`spot_up`)
- Offensive Rebound (`offensive_rebound`)
- Miscellaneous (`miscellaneous`)

**Use Cases**:
- Team offensive scheme analysis
- Player role identification
- Matchup-based strategic decisions

### 4. Shot Quality Metrics (`shot_quality_metrics`)

**Purpose**: Analyzes shot quality and expected value based on context and defensive pressure.

**Key Metrics**:
- `shot_quality_score`: 0-2 scale rating of shot difficulty
- `expected_shot_value`: Expected points per shot based on context
- `shot_quality_rating`: 0-10 scale comprehensive rating

**Quality Categories**:
- **By Defender Distance**: Very tight, tight, open, wide open
- **By Court Zone**: Rim, paint, midrange, three-point
- **By Creation**: Catch and shoot, pull-up, assisted

**Use Cases**:
- Shot selection analysis
- Player efficiency beyond raw percentages
- Team offensive system evaluation

### 5. Defensive Impact (`defensive_impact`)

**Purpose**: Comprehensive defensive metrics beyond traditional steals and blocks.

**Key Metrics**:
- `defensive_impact_rating`: Overall defensive value (0-100 scale)
- `opponent_fg_percentage_allowed`: Defensive effectiveness
- Position-specific defensive tracking

**Defensive Categories**:
- **Traditional**: Steals, blocks, deflections
- **Advanced**: Help defense, rim protection, contested shots
- **Positional**: Defense vs specific positions (PG, SG, SF, PF, C)
- **Situational**: Primary defender possessions, secondary actions

**Use Cases**:
- Defensive player evaluation
- Matchup analysis
- Team defensive scheme effectiveness

### 6. Consistency Scores (`consistency_scores`)

**Purpose**: Measures player performance consistency across games and situations.

**Key Metrics**:
- `overall_consistency_score`: 0-100 scale overall consistency
- `performance_trend`: Improving, declining, or stable
- `reliability_rating`: 0-10 scale of predictable performance

**Consistency Metrics**:
- Points consistency
- Shooting consistency
- Rebounding consistency
- Assist consistency
- Rolling averages (3, 5, 10 games)
- Standard deviations

**Use Cases**:
- Fantasy sports reliability
- Betting analysis
- Player projection models

### 7. Clutch Performance (`clutch_performance`)

**Purpose**: Tracks performance in clutch situations (5-point games in final 5 minutes).

**Key Metrics**:
- `clutch_per`: Player Efficiency Rating for clutch situations
- `clutch_rating`: 0-10 scale clutch performance rating
- `clutch_impact_score`: Overall clutch value contribution

**Clutch Definitions**:
- Games within 5 points in final 5 minutes
- Separate tracking for home/away/tied situations
- Efficiency metrics specific to clutch contexts

**Use Cases**:
- Game-winning ability analysis
- Pressure performance evaluation
- Fourth-quarter strategic decisions

### 8. Matchup Specific Stats (`matchup_specific_stats`)

**Purpose**: Tracks player performance vs specific opponents across seasons.

**Key Metrics**:
- `matchup_rating`: 0-100 scale performance vs opponent
- `matchup_efficiency`: Efficiency metrics vs specific teams
- `performance_trend_vs_opponent`: Historical trend analysis

**Tracking Dimensions**:
- **Overall**: Career averages vs opponent
- **Recent**: Last 3 games performance
- **Situational**: Home vs away splits vs opponent
- **Historical**: Best/worst performances vs opponent

**Use Cases**:
- Strategic matchup planning
- Fantasy lineup optimization
- Betting market analysis

## Database Relationships

### Foreign Key Relationships

```sql
-- All analytics tables reference these core tables
players.id → analytics_tables.player_id
games.id → analytics_tables.game_id
teams.id → matchup_specific_stats.opponent_team_id
```

### Model Relationships (SQLAlchemy)

```python
# Player relationships
player.potential_assists
player.hockey_assists
player.play_type_efficiency
player.shot_quality_metrics
player.defensive_impact
player.consistency_scores
player.clutch_performance
player.matchup_specific_stats

# Game relationships
game.potential_assists_data
game.hockey_assists_data
game.play_type_efficiency_data
game.shot_quality_metrics_data
game.defensive_impact_data
game.consistency_scores_data
game.clutch_performance_data

# Team relationships
team.matchup_stats_as_opponent
```

## Indexing Strategy

### Performance Indexes

Each table includes optimized indexes for common query patterns:

```sql
-- Single column indexes
CREATE INDEX ix_table_player ON table_name(player_id);
CREATE INDEX ix_table_season ON table_name(season);
CREATE INDEX ix_table_game ON table_name(game_id);

-- Composite indexes for complex queries
CREATE INDEX ix_table_composite ON table_name(player_id, season, date);

-- Specialized indexes for analytics queries
CREATE INDEX ix_table_rating ON table_name(rating_column);
```

### Query Optimization Patterns

1. **Player Season Queries**: Use `player_id + season` composite indexes
2. **Game Analysis**: Use `game_id` for single-game analytics
3. **Rating Comparisons**: Use specialized rating column indexes
4. **Trend Analysis**: Use date-based indexes for time series queries

## Usage Examples

### SQLAlchemy Model Usage

```python
from app.database import (
    PotentialAssist, HockeyAssist, PlayTypeEfficiency,
    ShotQualityMetrics, DefensiveImpact, ConsistencyScore,
    ClutchPerformance, MatchupSpecificStats
)

# Get player consistency scores
player_consistency = session.query(ConsistencyScore).filter(
    ConsistencyScore.player_id == player_id,
    ConsistencyScore.season == 2024
).all()

# Calculate average clutch rating
avg_clutch = session.query(
    func.avg(ClutchPerformance.clutch_rating)
).filter(
    ClutchPerformance.player_id == player_id,
    ClutchPerformance.season == 2024
).scalar()

# Get matchup-specific performance
matchup_stats = session.query(MatchupSpecificStats).filter(
    MatchupSpecificStats.player_id == player_id,
    MatchupSpecificStats.opponent_team_id == opponent_team_id,
    MatchupSpecificStats.season == 2024
).first()
```

### Analytics Views

```sql
-- Advanced player efficiency view
SELECT * FROM advanced_player_efficiency 
WHERE player_id = 123 AND season = 2024;

-- Shot quality leaders
SELECT name, shot_quality_rating 
FROM advanced_player_efficiency 
WHERE season = 2024 
ORDER BY shot_quality_rating DESC 
LIMIT 10;

-- Clutch performance comparison
SELECT name, clutch_rating, clutch_impact_score
FROM advanced_player_efficiency 
WHERE season = 2024 AND clutch_rating > 7.0
ORDER BY clutch_rating DESC;
```

### Stored Functions

```sql
-- Update player advanced metrics
SELECT update_player_advanced_metrics(123, 2024);

-- Calculate shot quality for a specific game
SELECT calculate_shot_quality(123, 456);
```

## Data Quality and Constraints

### Check Constraints

All tables include comprehensive check constraints:

```sql
-- Ensures non-negative counts
CHECK (total_potential_assists >= 0)
CHECK (clutch_rating >= 0 AND clutch_rating <= 10)

-- Validates enum values
CHECK (play_type IN ('isolation', 'pick_and_roll', ...))
CHECK (current_streak_type IN ('hot', 'cold', 'neutral'))

-- Validates percentages
CHECK (clutch_fg_percentage >= 0 AND clutch_fg_percentage <= 1)
```

### Data Validation

1. **Non-negative Counts**: All count columns must be >= 0
2. **Percentage Ranges**: All percentage columns must be 0-1
3. **Rating Scales**: All rating columns have defined ranges
4. **Referential Integrity**: All foreign keys properly constrained

## Performance Considerations

### Partitioning Benefits

1. **Query Performance**: Only relevant partitions scanned
2. **Maintenance**: Easier archival and cleanup
3. **Storage**: Efficient compression per partition
4. **Parallelism**: Better query parallelization

### Index Usage

1. **Composite Indexes**: Optimize multi-column queries
2. **Covering Indexes**: Include frequently accessed columns
3. **Partial Indexes**: Index only active/in-season data
4. **Index-Only Scans**: Minimize table access

### Query Optimization

```sql
-- Efficient player season query
SELECT * FROM potential_assists 
WHERE player_id = ? AND season = ? 
ORDER BY game_date DESC;

-- Efficient rating query
SELECT name, overall_advanced_rating 
FROM advanced_player_efficiency 
WHERE overall_advanced_rating > 8.0 
ORDER BY overall_advanced_rating DESC 
LIMIT 20;
```

## Maintenance and Operations

### Regular Maintenance Tasks

1. **Index Rebuilding**: Monthly index maintenance
2. **Partition Management**: Seasonal partition creation/archival
3. **Statistics Updates**: Query plan optimization
4. **Data Validation**: Automated data quality checks

### Monitoring Queries

```sql
-- Check table sizes
SELECT 
    schemaname, 
    tablename, 
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE tablename LIKE '%_analytics' OR tablename LIKE '%_specific';

-- Check index usage
SELECT 
    schemaname, 
    tablename, 
    indexname, 
    idx_scan 
FROM pg_stat_user_indexes 
ORDER BY idx_scan DESC;

-- Check partition sizes
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE tablename LIKE '%2024%' 
ORDER BY tablename;
```

## Integration Guidelines

### Data Pipeline Integration

1. **ETL Process**: Update analytics tables after base stats
2. **Real-time Updates**: Incremental updates for live games
3. **Batch Processing**: Daily aggregation jobs
4. **Data Validation**: Automated quality checks

### API Integration

```python
# FastAPI endpoint example
@router.get("/players/{player_id}/advanced-metrics")
async def get_player_advanced_metrics(
    player_id: int, 
    season: int = 2024,
    db: Session = Depends(get_db)
):
    metrics = db.query(
        func.avg(PotentialAssist.pass_to_shot_conversion_rate).label('avg_potential_assist_rate'),
        func.avg(HockeyAssist.hockey_assist_efficiency).label('avg_hockey_assist_rate'),
        func.avg(ShotQualityMetrics.shot_quality_rating).label('avg_shot_quality'),
        func.avg(ClutchPerformance.clutch_rating).label('avg_clutch_rating')
    ).join(
        PotentialAssist, PotentialAssist.player_id == Player.id
    ).filter(
        Player.id == player_id,
        PotentialAssist.season == season
    ).first()
    
    return metrics
```

## Conclusion

This advanced analytics schema provides a comprehensive foundation for basketball analytics with:

- **8 specialized tables** for different aspects of performance
- **Proper partitioning** for scalability
- **Comprehensive indexing** for performance
- **Data validation** for quality
- **SQLAlchemy models** for easy integration
- **Migration scripts** for deployment

The schema is designed to support real-time analytics, historical analysis, and predictive modeling while maintaining optimal performance for large datasets.
