"""Stats and leaderboard schemas."""
from typing import List, Optional
from decimal import Decimal
from pydantic import BaseModel


class LeaderboardPlayer(BaseModel):
    """Leaderboard player entry."""
    rank: int
    player_id: int
    player_name: str
    team_abbreviation: Optional[str] = None
    value: float
    games_played: int


class LeaderboardResponse(BaseModel):
    """Leaderboard response."""
    stat_type: str
    season: int
    leaders: List[LeaderboardPlayer]


class AdvancedMetricLeader(BaseModel):
    """Advanced metric leaderboard entry."""
    rank: int
    player_id: int
    player_name: str
    team_abbreviation: Optional[str] = None
    true_shooting_pct: Optional[Decimal] = None
    player_efficiency_rating: Optional[Decimal] = None
    box_plus_minus: Optional[Decimal] = None
    usage_rate: Optional[Decimal] = None


class AdvancedMetricsResponse(BaseModel):
    """Advanced metrics leaderboard response."""
    season: int
    leaders: List[AdvancedMetricLeader]


class PotentialAssistsLeader(BaseModel):
    """Potential assists leaderboard entry."""
    rank: int
    player_id: int
    player_name: str
    team_abbreviation: Optional[str] = None
    potential_assists: int
    hockey_assists: int
    total_assists: int
    assist_opportunities: int


class PotentialAssistsResponse(BaseModel):
    """Potential assists leaderboard response."""
    season: int
    leaders: List[PotentialAssistsLeader]


class PlayTypeEfficiency(BaseModel):
    """Play type efficiency entry."""
    rank: int
    player_id: int
    player_name: str
    team_abbreviation: Optional[str] = None
    play_type: str
    attempts: int
    points_per_attempt: float
    efficiency_rating: float


class PlayTypeEfficiencyResponse(BaseModel):
    """Play type efficiency response."""
    play_type: str
    season: int
    leaders: List[PlayTypeEfficiency]
