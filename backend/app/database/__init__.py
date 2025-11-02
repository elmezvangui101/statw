"""Advanced analytics database models package.

This package contains SQLAlchemy models for advanced basketball analytics including:
- Potential assists and hockey assists tracking
- Play type efficiency metrics
- Shot quality and expected value analysis
- Defensive impact measurements
- Player consistency scoring
- Clutch performance tracking
- Matchup-specific statistical analysis

All models are designed with proper relationships, constraints, and indexes
for optimal performance with large datasets.
"""

from .advanced_metrics import (
    PotentialAssist,
    HockeyAssist,
    PlayTypeEfficiency,
    ShotQualityMetrics,
    DefensiveImpact,
    ConsistencyScore,
    ClutchPerformance,
    MatchupSpecificStats,
)

__all__ = [
    "PotentialAssist",
    "HockeyAssist",
    "PlayTypeEfficiency",
    "ShotQualityMetrics",
    "DefensiveImpact",
    "ConsistencyScore",
    "ClutchPerformance",
    "MatchupSpecificStats",
]

# Model metadata for documentation
MODELS_INFO = {
    "PotentialAssist": "Tracks potential assists - passes that lead to shot attempts",
    "HockeyAssist": "Tracks hockey assists - the pass before the assist",
    "PlayTypeEfficiency": "Tracks efficiency by play type - isolation, pick-and-roll, etc.",
    "ShotQualityMetrics": "Tracks shot quality and expected value metrics",
    "DefensiveImpact": "Tracks defensive impact and metrics",
    "ConsistencyScore": "Tracks player consistency metrics across games",
    "ClutchPerformance": "Tracks clutch time performance (5-point games in final 5 minutes)",
    "MatchupSpecificStats": "Tracks player performance vs specific opponents",
}
