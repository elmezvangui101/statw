"""Defensive impact metrics schemas."""
from typing import List, Optional
from decimal import Decimal
from pydantic import BaseModel
from enum import Enum


class ConfidenceLevel(str, Enum):
    """Confidence levels for estimates."""
    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    VERY_LOW = "very_low"


class DefensiveImpactPlayer(BaseModel):
    """Defensive impact player metrics entry."""
    player_id: int
    player_name: Optional[str] = None
    games_played: int
    total_minutes: float
    opponent_fg_pct_differential: Optional[float] = None
    defensive_rebound_rate: Optional[float] = None
    steal_rate: Optional[float] = None
    block_rate: Optional[float] = None
    defensive_box_plus_minus: Optional[float] = None
    
    # Confidence levels
    fg_diff_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    rebound_rate_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    steal_rate_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    block_rate_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW
    dbpm_confidence: ConfidenceLevel = ConfidenceLevel.VERY_LOW


class DefensiveImpactResponse(BaseModel):
    """Defensive impact response for individual player."""
    player_id: int
    season: int
    metrics: DefensiveImpactPlayer
    calculation_date: Optional[str] = None


class TeamDefensiveImpactResponse(BaseModel):
    """Team defensive impact response."""
    team_id: int
    season: int
    players: List[DefensiveImpactPlayer]
    total_players_analyzed: int
    calculation_date: Optional[str] = None


class DefensiveImpactSummary(BaseModel):
    """Summary of defensive impact for a group of players."""
    season: int
    total_players: int
    high_confidence_players: int
    top_defensive_impact: List[DefensiveImpactPlayer]
    calculation_date: Optional[str] = None