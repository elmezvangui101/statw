"""Team schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class TeamBase(BaseModel):
    """Base team schema."""
    name: str
    city: str
    abbreviation: str
    conference: str
    division: str


class TeamResponse(TeamBase):
    """Team response schema."""
    id: int
    founded_year: Optional[int] = None
    arena: Optional[str] = None
    arena_capacity: Optional[int] = None
    colors: Optional[dict] = None
    logo_url: Optional[str] = None
    website_url: Optional[str] = None
    is_active: bool
    
    class Config:
        from_attributes = True


class TeamRosterPlayer(BaseModel):
    """Team roster player item."""
    id: int
    name: str
    position: Optional[str] = None
    jersey_number: Optional[int] = None
    height_inches: Optional[int] = None
    weight_lbs: Optional[int] = None
    experience_years: Optional[int] = None
    photo_url: Optional[str] = None
    season_avg_points: Optional[float] = None
    season_avg_rebounds: Optional[float] = None
    season_avg_assists: Optional[float] = None


class TeamRosterResponse(BaseModel):
    """Team roster response."""
    team: TeamResponse
    players: List[TeamRosterPlayer]
    season: int


class TeamStatsResponse(BaseModel):
    """Team aggregate stats response."""
    team_id: int
    team_name: str
    season: int
    games_played: int
    wins: int
    losses: int
    win_pct: float
    
    # Offense
    points_per_game: float
    field_goal_pct: float
    three_point_pct: float
    free_throw_pct: float
    assists_per_game: float
    
    # Defense
    points_allowed_per_game: float
    rebounds_per_game: float
    steals_per_game: float
    blocks_per_game: float
    
    # Advanced
    offensive_rating: Optional[float] = None
    defensive_rating: Optional[float] = None
    net_rating: Optional[float] = None
