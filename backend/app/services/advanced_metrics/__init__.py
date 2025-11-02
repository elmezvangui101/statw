"""
Advanced Metrics Services

This package contains advanced statistical analysis services for basketball analytics including:
- Shot quality metrics and analysis
- Player efficiency metrics
- Matchup analysis
- Betting and fantasy sports analytics
- Advanced statistical models
"""

# Shot Quality Metrics
from .shot_quality import (
    ShotQualityCalculator,
    ShotData,
    ShotZone,
    ShotZoneStats,
    process_play_by_play_shots,
    calculate_team_shot_quality
)

# Matchup Stats (existing)
from .matchup_stats import (
    MatchupStatsCalculator,
    BettingAnalysisTool,
    MatchupStats,
    SplitStats,
    RestDays,
    DefenseRanking
)

# Defensive Impact Metrics
from .defensive_impact import (
    DefensiveImpactEstimator,
    DefensiveImpactMetrics,
    ConfidenceLevel,
    calculate_player_defensive_impact,
    get_team_defensive_impact
)

# Play Type Analysis
from .play_type_analyzer import (
    PlayTypeAnalyzer,
    PlayType,
    PlayTypePattern
)

# Hockey Assists Tracking
from .hockey_assists import (
    HockeyAssistsTracker,
    HockeyAssistSequence,
    PassEvent,
    ShotEvent,
    PlayType as HockeyPlayType,
    SequenceStatus
)

# Consistency and Clutch Performance Metrics
from .consistency_clutch import (
    ConsistencyClutchMetrics
)

__all__ = [
    # Shot Quality Metrics
    'ShotQualityCalculator',
    'ShotData', 
    'ShotZone',
    'ShotZoneStats',
    'process_play_by_play_shots',
    'calculate_team_shot_quality',
    
    # Matchup Stats
    'MatchupStatsCalculator',
    'BettingAnalysisTool', 
    'MatchupStats',
    'SplitStats',
    'RestDays',
    'DefenseRanking',
    
    # Defensive Impact Metrics
    'DefensiveImpactEstimator',
    'DefensiveImpactMetrics',
    'ConfidenceLevel',
    'calculate_player_defensive_impact',
    'get_team_defensive_impact',
    
    # Play Type Analysis
    'PlayTypeAnalyzer',
    'PlayType',
    'PlayTypePattern',
    
    # Hockey Assists Tracking
    'HockeyAssistsTracker',
    'HockeyAssistSequence',
    'PassEvent',
    'ShotEvent',
    'HockeyPlayType',
    'DataValidationError',
    
    # Consistency and Clutch Performance Metrics
    'ConsistencyClutchMetrics'
]
