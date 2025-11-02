"""Player schemas."""
from datetime import date, datetime
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field


class PlayerBase(BaseModel):
    """Base player schema."""
    name: str
    position: Optional[str] = None
    jersey_number: Optional[int] = None


class PlayerResponse(PlayerBase):
    """Player response schema."""
    id: int
    team_id: Optional[int] = None
    team_name: Optional[str] = None
    team_abbreviation: Optional[str] = None
    height_inches: Optional[int] = None
    weight_lbs: Optional[int] = None
    birth_date: Optional[date] = None
    age: Optional[int] = None
    college: Optional[str] = None
    country: Optional[str] = None
    experience_years: Optional[int] = None
    photo_url: Optional[str] = None
    is_active: bool
    is_rookie: bool
    
    class Config:
        from_attributes = True


class PlayerDetailResponse(PlayerResponse):
    """Detailed player response with stats."""
    season_stats: Optional[dict] = None
    career_stats: Optional[dict] = None


class PlayerStatsBase(BaseModel):
    """Base player stats schema."""
    points: int = 0
    rebounds: int = 0
    assists: int = 0
    steals: int = 0
    blocks: int = 0
    turnovers: int = 0
    minutes_played: Decimal = Decimal("0.00")


class PlayerStatsResponse(PlayerStatsBase):
    """Player stats response."""
    id: int
    player_id: int
    player_name: Optional[str] = None
    game_id: Optional[int] = None
    season: int
    game_date: Optional[date] = None
    
    # Shooting
    field_goals_made: int = 0
    field_goals_attempted: int = 0
    field_goal_pct: Optional[float] = None
    three_pointers_made: int = 0
    three_pointers_attempted: int = 0
    three_point_pct: Optional[float] = None
    free_throws_made: int = 0
    free_throws_attempted: int = 0
    free_throw_pct: Optional[float] = None
    
    # Advanced
    true_shooting_pct: Optional[Decimal] = None
    effective_fg_pct: Optional[Decimal] = None
    usage_rate: Optional[Decimal] = None
    player_efficiency_rating: Optional[Decimal] = None
    box_plus_minus: Optional[Decimal] = None
    
    # Play types
    potential_assists: int = 0
    hockey_assists: int = 0
    
    class Config:
        from_attributes = True


class GameLogResponse(BaseModel):
    """Game log entry response."""
    game_id: int
    game_date: date
    opponent: str
    opponent_abbreviation: str
    home_away: str
    result: str  # W/L
    score: str  # e.g., "85-72"
    stats: PlayerStatsResponse
    
    class Config:
        from_attributes = True


class ShotChartDataPoint(BaseModel):
    """Shot chart data point."""
    shot_made: bool
    shot_type: str
    shot_zone: str
    shot_distance: Optional[Decimal] = None
    x_coord: Decimal
    y_coord: Decimal
    quarter: int
    shot_value: int


class ShotChartResponse(BaseModel):
    """Shot chart response."""
    player_id: int
    player_name: str
    season: int
    total_shots: int
    shots_made: int
    shooting_pct: float
    zones: dict  # Zone-based aggregates
    shots: List[ShotChartDataPoint]


class PlayerTrendPoint(BaseModel):
    """Player trend data point."""
    game_date: date
    opponent: str
    points: int
    rebounds: int
    assists: int
    trend: str  # "up", "down", "neutral"


class PlayerTrendsResponse(BaseModel):
    """Player trends response."""
    player_id: int
    player_name: str
    games_count: int
    trends: List[PlayerTrendPoint]
    averages: dict


class PlayerSplitsResponse(BaseModel):
    """Player splits response."""
    player_id: int
    player_name: str
    season: int
    home: PlayerStatsBase
    away: PlayerStatsBase
    by_opponent: dict
    by_month: dict


class PlayerComparisonItem(BaseModel):
    """Player comparison item."""
    player: PlayerResponse
    stats: PlayerStatsResponse
    advanced_metrics: dict


class PlayerComparisonResponse(BaseModel):
    """Player comparison response."""
    players: List[PlayerComparisonItem]
    season: int
    comparison_type: str = "season"


class PlayerFilters(BaseModel):
    """Player list filters."""
    team_id: Optional[int] = None
    position: Optional[str] = None
    is_active: Optional[bool] = None
    is_rookie: Optional[bool] = None
    search: Optional[str] = None  # Search by name
