"""Game schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class GameBase(BaseModel):
    """Base game schema."""
    home_team_id: int
    away_team_id: int
    game_date: datetime
    season: int


class GameResponse(GameBase):
    """Game response schema."""
    id: int
    home_team_name: Optional[str] = None
    away_team_name: Optional[str] = None
    home_team_abbreviation: Optional[str] = None
    away_team_abbreviation: Optional[str] = None
    game_type: str
    status: str
    venue: Optional[str] = None
    home_score: int
    away_score: int
    home_quarter_scores: Optional[dict] = None
    away_quarter_scores: Optional[dict] = None
    
    class Config:
        from_attributes = True


class GameDetailResponse(GameResponse):
    """Detailed game response with box score."""
    attendance: Optional[int] = None
    game_duration_minutes: Optional[int] = None
    box_score: Optional[dict] = None
    play_by_play: Optional[List[dict]] = None


class GameFilters(BaseModel):
    """Game list filters."""
    team_id: Optional[int] = None
    season: Optional[int] = None
    game_type: Optional[str] = None
    status: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class LiveGameResponse(GameResponse):
    """Live game response with real-time stats."""
    current_quarter: Optional[int] = None
    time_remaining: Optional[str] = None
    last_play: Optional[str] = None
    top_performers: Optional[dict] = None
