"""
Pydantic models for WNBA data pipeline.

This module defines data structures for all WNBA statistics with validation
rules, supporting both raw and processed data formats.
"""

from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional, Dict, List, Union, Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator, field_validator
from pydantic.types import conint, confloat


class GameStatus(str, Enum):
    """Game status enumeration."""
    SCHEDULED = "scheduled"
    LIVE = "live"
    FINAL = "final"
    POSTPONED = "postponed"
    CANCELED = "canceled"


class SeasonType(str, Enum):
    """Season type enumeration."""
    PRESEASON = "preseason"
    REGULAR = "regular"
    PLAYOFF = "playoff"


class Position(str, Enum):
    """Player position enumeration."""
    POINT_GUARD = "PG"
    SHOOTING_GUARD = "SG"
    SMALL_FORWARD = "SF"
    POWER_FORWARD = "PF"
    CENTER = "C"


class ShotResult(str, Enum):
    """Shot result enumeration."""
    MADE = "made"
    MISSED = "missed"
    BLOCKED = "blocked"


class PlayType(str, Enum):
    """Play type enumeration."""
    SHOT = "shot"
    FREE_THROW = "free_throw"
    REBOUND = "rebound"
    ASSIST = "assist"
    STEAL = "steal"
    BLOCK = "block"
    TURNOVER = "turnover"
    FOUL = "foul"
    SUBSTITUTION = "substitution"
    TIMEOUT = "timeout"
    VIOLATION = "violation"


class BasePipelineModel(BaseModel):
    """Base model with common fields and configuration."""
    
    id: Optional[UUID] = Field(
        default_factory=uuid4,
        description="Unique identifier for the record"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the record was created"
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the record was last updated"
    )
    
    class Config:
        """Pydantic configuration."""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }
        validate_assignment = True
        extra = "forbid"


class TeamInfo(BasePipelineModel):
    """
    Team metadata including name, city, colors, and other information.
    
    Stores comprehensive team information used across the data pipeline.
    """
    
    # Core team identifiers
    team_id: int = Field(
        ...,
        ge=1,
        description="Unique team identifier from WNBA API"
    )
    team_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Official team name (e.g., 'Las Vegas Aces')"
    )
    city: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Team city location"
    )
    abbreviation: str = Field(
        ...,
        min_length=2,
        max_length=5,
        pattern=r'^[A-Z]{2,5}$',
        description="Team abbreviation (e.g., 'LVA')"
    )
    
    # Conference and division
    conference: str = Field(
        ...,
        pattern=r'^(Eastern|Western)$',
        description="Conference (Eastern or Western)"
    )
    
    # Colors and branding
    primary_color: str = Field(
        ...,
        pattern=r'^#[0-9A-F]{6}$',
        description="Primary team color in hex format"
    )
    secondary_color: Optional[str] = Field(
        None,
        pattern=r'^#[0-9A-F]{6}$',
        description="Secondary team color in hex format"
    )
    logo_url: Optional[str] = Field(
        None,
        description="URL to team logo image"
    )
    
    # Venue information
    venue_name: Optional[str] = Field(
        None,
        max_length=100,
        description="Home venue name"
    )
    venue_capacity: Optional[conint(ge=0, le=50000)] = Field(
        None,
        description="Venue seating capacity"
    )
    
    # Season information
    active: bool = Field(
        default=True,
        description="Whether the team is active in current season"
    )
    founded_year: Optional[conint(ge=1996, le=2030)] = Field(
        None,
        description="Year the team was founded/joined WNBA"
    )
    
    # Metadata
    data_source: str = Field(
        default="wnba_api",
        description="Source of the team data"
    )
    
    @field_validator("team_name", "city")
    @classmethod
    def validate_name_format(cls, v):
        """Validate team name and city format."""
        if not v.strip():
            raise ValueError("Name cannot be empty or whitespace")
        return v.title()
    
    @field_validator("abbreviation")
    @classmethod
    def validate_abbreviation_uppercase(cls, v):
        """Ensure abbreviation is uppercase."""
        return v.upper()
    
    class Config:
        """Pydantic configuration for TeamInfo."""
        json_schema_extra = {
            "example": {
                "team_id": 1660615785,
                "team_name": "Las Vegas Aces",
                "city": "Las Vegas",
                "abbreviation": "LVA",
                "conference": "Western",
                "primary_color": "#C8102E",
                "secondary_color": "#000000",
                "venue_name": "Michelob ULTRA Arena",
                "venue_capacity": 12000,
                "active": True,
                "founded_year": 2018
            }
        }


class PlayerInfo(BasePipelineModel):
    """
    Player metadata and attributes.
    
    Stores comprehensive player information including biographical data,
    physical attributes, and career information.
    """
    
    # Core player identifiers
    player_id: int = Field(
        ...,
        ge=1,
        description="Unique player identifier from WNBA API"
    )
    first_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Player's first name"
    )
    last_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Player's last name"
    )
    
    # Physical attributes
    position: Position = Field(
        ...,
        description="Player's primary position"
    )
    height: conint(ge=60, le=90) = Field(
        ...,
        description="Height in inches"
    )
    weight: conint(ge=100, le=300) = Field(
        ...,
        description="Weight in pounds"
    )
    
    # Personal information
    date_of_birth: Optional[date] = Field(
        None,
        description="Player's date of birth"
    )
    nationality: Optional[str] = Field(
        None,
        max_length=50,
        description="Player's nationality"
    )
    
    # College information
    college: Optional[str] = Field(
        None,
        max_length=100,
        description="College attended"
    )
    college_class: Optional[str] = Field(
        None,
        pattern=r'^(Freshman|Sophomore|Junior|Senior)$',
        description="College class year"
    )
    
    # Career information
    draft_year: Optional[conint(ge=1996, le=2030)] = Field(
        None,
        description="Year player was drafted"
    )
    draft_round: Optional[conint(ge=1, le=3)] = Field(
        None,
        description="Draft round number"
    )
    draft_pick: Optional[conint(ge=1, le=60)] = Field(
        None,
        description="Overall draft pick number"
    )
    
    # Current team association
    current_team_id: Optional[int] = Field(
        None,
        ge=1,
        description="Current team ID"
    )
    jersey_number: Optional[conint(ge=0, le=99)] = Field(
        None,
        description="Jersey number"
    )
    
    # Status
    active: bool = Field(
        default=True,
        description="Whether player is currently active"
    )
    
    @property
    def full_name(self) -> str:
        """Return player's full name."""
        return f"{self.first_name} {self.last_name}"
    
    @field_validator("first_name", "last_name")
    @classmethod
    def validate_names(cls, v):
        """Validate name format."""
        if not v.strip():
            raise ValueError("Name cannot be empty or whitespace")
        return v.title()
    
    @field_validator("date_of_birth")
    @classmethod
    def validate_birth_date(cls, v):
        """Validate birth date is reasonable."""
        if v and v > date.today():
            raise ValueError("Birth date cannot be in the future")
        return v
    
    class Config:
        """Pydantic configuration for PlayerInfo."""
        json_schema_extra = {
            "example": {
                "player_id": 1628889,
                "first_name": "A'ja",
                "last_name": "Wilson",
                "position": "C",
                "height": 77,
                "weight": 200,
                "date_of_birth": "1997-03-08",
                "nationality": "USA",
                "college": "South Carolina",
                "college_class": "Senior",
                "draft_year": 2018,
                "draft_round": 1,
                "draft_pick": 1,
                "current_team_id": 1660615785,
                "jersey_number": 22,
                "active": True
            }
        }


class GameInfo(BasePipelineModel):
    """
    Game details including teams, date, location, and status.
    
    Stores comprehensive game information for tracking individual games
    across the season.
    """
    
    # Core game identifiers
    game_id: int = Field(
        ...,
        ge=1,
        description="Unique game identifier from WNBA API"
    )
    season: conint(ge=1996, le=2030) = Field(
        ...,
        description="Season year (e.g., 2024)"
    )
    season_type: SeasonType = Field(
        ...,
        description="Type of season (regular, playoff, etc.)"
    )
    
    # Date and time
    game_date: date = Field(
        ...,
        description="Date of the game"
    )
    game_time: Optional[str] = Field(
        None,
        pattern=r'^([01]\d|2[0-3]):[0-5]\d$',
        description="Game start time in HH:MM format"
    )
    
    # Teams
    home_team_id: int = Field(
        ...,
        ge=1,
        description="Home team identifier"
    )
    away_team_id: int = Field(
        ...,
        ge=1,
        description="Away team identifier"
    )
    
    # Venue
    venue_name: Optional[str] = Field(
        None,
        max_length=100,
        description="Game venue name"
    )
    venue_city: Optional[str] = Field(
        None,
        max_length=50,
        description="Game venue city"
    )
    
    # Game status and scoring
    status: GameStatus = Field(
        default=GameStatus.SCHEDULED,
        description="Current game status"
    )
    home_score: Optional[conint(ge=0, le=200)] = Field(
        None,
        description="Final home team score"
    )
    away_score: Optional[conint(ge=0, le=200)] = Field(
        None,
        description="Final away team score"
    )
    
    # Attendance and officials
    attendance: Optional[conint(ge=0, le=50000)] = Field(
        None,
        description="Game attendance"
    )
    officials: Optional[List[str]] = Field(
        None,
        description="List of game officials"
    )
    
    # Duration and periods
    game_duration: Optional[str] = Field(
        None,
        pattern=r'^\d{1,2}:\d{2}:\d{2}$',
        description="Total game duration in HH:MM:SS format"
    )
    periods_played: conint(ge=1, le=5) = Field(
        default=4,
        description="Number of periods played"
    )
    
    @field_validator("home_team_id", "away_team_id")
    @classmethod
    def validate_team_ids_different(cls, v, values):
        """Ensure home and away teams are different."""
        if "home_team_id" in values and "away_team_id" in values:
            if v == values["home_team_id"]:
                raise ValueError("Home and away teams must be different")
        return v
    
    @field_validator("home_score", "away_score")
    @classmethod
    def validate_scores(cls, v):
        """Ensure scores are non-negative."""
        return v if v is None else max(0, v)
    
    @model_validator(mode='before')
    @classmethod
    def validate_final_scores(cls, values):
        """Validate that final scores are only set for completed games."""
        if isinstance(values, dict):
            status = values.get("status")
            home_score = values.get("home_score")
            away_score = values.get("away_score")
            
            if status == GameStatus.FINAL:
                if home_score is None or away_score is None:
                    raise ValueError("Final scores must be set for completed games")
            else:
                if home_score is not None or away_score is not None:
                    raise ValueError("Scores should only be set for completed games")
        
        return values
    
    class Config:
        """Pydantic configuration for GameInfo."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "season": 2024,
                "season_type": "regular",
                "game_date": "2024-06-15",
                "game_time": "19:00",
                "home_team_id": 1660615785,
                "away_team_id": 1611661323,
                "venue_name": "Michelob ULTRA Arena",
                "venue_city": "Las Vegas",
                "status": "final",
                "home_score": 98,
                "away_score": 87,
                "attendance": 11240,
                "game_duration": "2:15:32",
                "periods_played": 4
            }
        }


class PlayerStats(BasePipelineModel):
    """
    Basic box score statistics for players.
    
    Tracks traditional basketball statistics recorded in game box scores.
    """
    
    # Game and player identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    player_id: int = Field(
        ...,
        ge=1,
        description="Player identifier"
    )
    team_id: int = Field(
        ...,
        ge=1,
        description="Team identifier"
    )
    
    # Playing time
    minutes: confloat(ge=0, le=60) = Field(
        ...,
        description="Minutes played"
    )
    
    # Shooting statistics
    field_goals_made: conint(ge=0, le=50) = Field(
        default=0,
        description="Field goals made"
    )
    field_goals_attempted: conint(ge=0, le=100) = Field(
        default=0,
        description="Field goals attempted"
    )
    field_goal_percentage: Optional[confloat(ge=0, le=1)] = Field(
        None,
        description="Field goal percentage (FG%)"
    )
    
    # Three-point shooting
    three_pointers_made: conint(ge=0, le=50) = Field(
        default=0,
        description="Three-pointers made"
    )
    three_pointers_attempted: conint(ge=0, le=50) = Field(
        default=0,
        description="Three-pointers attempted"
    )
    three_point_percentage: Optional[confloat(ge=0, le=1)] = Field(
        None,
        description="Three-point percentage (3P%)"
    )
    
    # Free throw shooting
    free_throws_made: conint(ge=0, le=30) = Field(
        default=0,
        description="Free throws made"
    )
    free_throws_attempted: conint(ge=0, le=30) = Field(
        default=0,
        description="Free throws attempted"
    )
    free_throw_percentage: Optional[confloat(ge=0, le=1)] = Field(
        None,
        description="Free throw percentage (FT%)"
    )
    
    # Rebounding
    offensive_rebounds: conint(ge=0, le=20) = Field(
        default=0,
        description="Offensive rebounds"
    )
    defensive_rebounds: conint(ge=0, le=30) = Field(
        default=0,
        description="Defensive rebounds"
    )
    total_rebounds: conint(ge=0, le=50) = Field(
        default=0,
        description="Total rebounds"
    )
    
    # Other statistics
    assists: conint(ge=0, le=30) = Field(
        default=0,
        description="Assists"
    )
    steals: conint(ge=0, le=15) = Field(
        default=0,
        description="Steals"
    )
    blocks: conint(ge=0, le=15) = Field(
        default=0,
        description="Blocks"
    )
    turnovers: conint(ge=0, le=15) = Field(
        default=0,
        description="Turnovers"
    )
    personal_fouls: conint(ge=0, le=10) = Field(
        default=0,
        description="Personal fouls"
    )
    
    # Scoring
    points: conint(ge=0, le=100) = Field(
        default=0,
        description="Total points scored"
    )
    
    # Plus/minus
    plus_minus: Optional[conint(ge=-99, le=99)] = Field(
        None,
        description="Plus/minus rating"
    )
    
    @field_validator("field_goals_made", "three_pointers_made", "free_throws_made")
    @classmethod
    def validate_made_less_than_attempted(cls, v, values, field):
        """Ensure made shots don't exceed attempted shots."""
        attempted_field = f"{field.name.replace('_made', '_attempted')}"
        attempted = values.get(attempted_field, 0)
        if attempted is not None and v > attempted:
            raise ValueError(f"Made shots cannot exceed attempted shots")
        return v
    
    @field_validator("total_rebounds")
    @classmethod
    def validate_total_rebounds(cls, v, values):
        """Ensure total rebounds equals offensive + defensive rebounds."""
        off_reb = values.get("offensive_rebounds", 0)
        def_reb = values.get("defensive_rebounds", 0)
        if v != off_reb + def_reb:
            raise ValueError("Total rebounds must equal offensive + defensive rebounds")
        return v
    
    @field_validator("field_goal_percentage", "three_point_percentage", "free_throw_percentage")
    @classmethod
    def validate_percentages(cls, v, values):
        """Calculate and validate shooting percentages."""
        if v is not None:
            return v
        
        # Calculate field goal percentage
        if "field_goal_percentage" in str(values):
            made = values.get("field_goals_made", 0)
            attempted = values.get("field_goals_attempted", 0)
            if attempted > 0:
                return Decimal(made) / Decimal(attempted)
        
        # Calculate three-point percentage
        if "three_point_percentage" in str(values):
            made = values.get("three_pointers_made", 0)
            attempted = values.get("three_pointers_attempted", 0)
            if attempted > 0:
                return Decimal(made) / Decimal(attempted)
        
        # Calculate free throw percentage
        if "free_throw_percentage" in str(values):
            made = values.get("free_throws_made", 0)
            attempted = values.get("free_throws_attempted", 0)
            if attempted > 0:
                return Decimal(made) / Decimal(attempted)
        
        return v
    
    class Config:
        """Pydantic configuration for PlayerStats."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "player_id": 1628889,
                "team_id": 1660615785,
                "minutes": 35.5,
                "field_goals_made": 12,
                "field_goals_attempted": 20,
                "three_pointers_made": 2,
                "three_pointers_attempted": 5,
                "free_throws_made": 6,
                "free_throws_attempted": 7,
                "offensive_rebounds": 3,
                "defensive_rebounds": 8,
                "assists": 4,
                "steals": 2,
                "blocks": 3,
                "turnovers": 1,
                "personal_fouls": 2,
                "points": 32,
                "plus_minus": 15
            }
        }


class AdvancedStats(BasePipelineModel):
    """
    Advanced basketball metrics and efficiency calculations.
    
    Tracks sophisticated basketball analytics including efficiency ratings,
    usage rates, and impact metrics.
    """
    
    # Game and player identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    player_id: int = Field(
        ...,
        ge=1,
        description="Player identifier"
    )
    team_id: int = Field(
        ...,
        ge=1,
        description="Team identifier"
    )
    
    # Player Efficiency Rating (PER)
    per: Optional[confloat(ge=0, le=50)] = Field(
        None,
        description="Player Efficiency Rating"
    )
    
    # True Shooting Percentage
    true_shooting_percentage: Optional[confloat(ge=0, le=1)] = Field(
        None,
        description="True shooting percentage (TS%)"
    )
    
    # Usage Rate
    usage_rate: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Usage rate percentage"
    )
    
    # Effective Field Goal Percentage
    effective_fg_percentage: Optional[confloat(ge=0, le=1)] = Field(
        None,
        description="Effective field goal percentage (eFG%)"
    )
    
    # Turnover Percentage
    turnover_percentage: Optional[confloat(ge=0, le=50)] = Field(
        None,
        description="Turnover percentage"
    )
    
    # Assist Ratio
    assist_ratio: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Assist ratio (assists per 100 possessions)"
    )
    
    # Rebounding Rates
    offensive_rebound_rate: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Offensive rebound rate"
    )
    defensive_rebound_rate: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Defensive rebound rate"
    )
    
    # Pace and tempo
    pace: Optional[confloat(ge=60, le=120)] = Field(
        None,
        description="Team pace (possessions per 48 minutes)"
    )
    
    # Plus/minus statistics
    offensive_rating: Optional[confloat(ge=50, le=150)] = Field(
        None,
        description="Offensive rating (points per 100 possessions)"
    )
    defensive_rating: Optional[confloat(ge=50, le=150)] = Field(
        None,
        description="Defensive rating (points allowed per 100 possessions)"
    )
    
    # Win Shares
    offensive_win_shares: Optional[confloat(ge=-5, le=15)] = Field(
        None,
        description="Offensive win shares"
    )
    defensive_win_shares: Optional[confloat(ge=-5, le=15)] = Field(
        None,
        description="Defensive win shares"
    )
    total_win_shares: Optional[confloat(ge=-5, le=25)] = Field(
        None,
        description="Total win shares"
    )
    
    # Box Plus/Minus
    box_plus_minus: Optional[confloat(ge=-20, le=20)] = Field(
        None,
        description="Box Plus/Minus"
    )
    offensive_box_plus_minus: Optional[confloat(ge=-20, le=20)] = Field(
        None,
        description="Offensive Box Plus/Minus"
    )
    defensive_box_plus_minus: Optional[confloat(ge=-20, le=20)] = Field(
        None,
        description="Defensive Box Plus/Minus"
    )
    
    # Value Over Replacement Player
    vorp: Optional[confloat(ge=-5, le=15)] = Field(
        None,
        description="Value Over Replacement Player"
    )
    
    @field_validator("true_shooting_percentage", "effective_fg_percentage")
    @classmethod
    def validate_shooting_efficiency(cls, v):
        """Ensure shooting efficiency percentages are valid."""
        return v if v is None else max(0, min(1, v))
    
    @field_validator("usage_rate", "pace")
    @classmethod
    def validate_rates(cls, v, field):
        """Validate rate statistics."""
        if v is not None:
            if field.name == "usage_rate" and not 0 <= v <= 100:
                raise ValueError("Usage rate must be between 0 and 100")
            if field.name == "pace" and not 60 <= v <= 120:
                raise ValueError("Pace must be between 60 and 120")
        return v
    
    class Config:
        """Pydantic configuration for AdvancedStats."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "player_id": 1628889,
                "team_id": 1660615785,
                "per": 28.5,
                "true_shooting_percentage": 0.645,
                "usage_rate": 32.1,
                "effective_fg_percentage": 0.650,
                "turnover_percentage": 8.5,
                "assist_ratio": 22.3,
                "offensive_rebound_rate": 8.2,
                "defensive_rebound_rate": 24.1,
                "pace": 82.5,
                "offensive_rating": 118.2,
                "defensive_rating": 95.8,
                "offensive_win_shares": 3.2,
                "defensive_win_shares": 1.8,
                "total_win_shares": 5.0,
                "box_plus_minus": 8.5,
                "offensive_box_plus_minus": 6.2,
                "defensive_box_plus_minus": 2.3,
                "vorp": 2.8
            }
        }


class ShotData(BasePipelineModel):
    """
    Shot location and result information.
    
    Tracks individual shot attempts with spatial and contextual data.
    """
    
    # Game and player identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    player_id: int = Field(
        ...,
        ge=1,
        description="Shooting player identifier"
    )
    team_id: int = Field(
        ...,
        ge=1,
        description="Shooting team identifier"
    )
    
    # Shot identification
    shot_id: int = Field(
        ...,
        ge=1,
        description="Unique shot identifier"
    )
    
    # Shot location (court coordinates)
    x_coordinate: confloat(ge=-25, le=25) = Field(
        ...,
        description="X coordinate on court (feet from center)"
    )
    y_coordinate: confloat(ge=0, le=47) = Field(
        ...,
        description="Y coordinate on court (feet from baseline)"
    )
    
    # Shot type and context
    shot_type: str = Field(
        ...,
        description="Type of shot (jump shot, layup, etc.)"
    )
    shot_zone: str = Field(
        ...,
        description="Court zone (restricted area, mid-range, etc.)"
    )
    shot_distance: conint(ge=0, le=50) = Field(
        ...,
        description="Shot distance in feet"
    )
    
    # Shot result
    made: bool = Field(
        ...,
        description="Whether the shot was made"
    )
    shot_value: conint(ge=1, le=3) = Field(
        ...,
        description="Point value of the shot (2 or 3)"
    )
    
    # Shot context
    period: conint(ge=1, le=5) = Field(
        ...,
        description="Period when shot was taken"
    )
    time_remaining: str = Field(
        ...,
        pattern=r'^[0-9]{1,2}:[0-9]{2}$',
        description="Time remaining in period (MM:SS)"
    )
    
    # Shot assistance
    assisted: bool = Field(
        default=False,
        description="Whether the shot was assisted"
    )
    assist_player_id: Optional[int] = Field(
        None,
        ge=1,
        description="Player who assisted the shot"
    )
    
    # Shot contest
    contested: bool = Field(
        default=False,
        description="Whether the shot was contested"
    )
    nearest_defender_id: Optional[int] = Field(
        None,
        ge=1,
        description="Nearest defender at time of shot"
    )
    
    # Shot clock
    shot_clock: Optional[confloat(ge=0, le=24)] = Field(
        None,
        description="Shot clock time when shot was taken"
    )
    
    # Shot timing
    play_time: Optional[str] = Field(
        None,
        pattern=r'^\\d{1,2}:\\d{2}$',
        description="Game time when shot was taken"
    )
    
    @field_validator("shot_zone")
    @classmethod
    def validate_shot_zone(cls, v):
        """Validate shot zone is valid."""
        valid_zones = [
            "restricted_area",
            "in_the_paint_non_ra",
            "mid_range",
            "left_corner_3",
            "right_corner_3",
            "above_the_break_3"
        ]
        if v not in valid_zones:
            raise ValueError(f"Shot zone must be one of: {valid_zones}")
        return v
    
    @field_validator("shot_value")
    @classmethod
    def validate_shot_value(cls, v, values):
        """Ensure shot value matches distance and type."""
        if v == 3:
            distance = values.get("shot_distance", 0)
            if distance < 22:
                raise ValueError("Three-point shots must be at least 22 feet")
        return v
    
    @field_validator("x_coordinate", "y_coordinate")
    @classmethod
    def validate_court_coordinates(cls, v, field):
        """Validate court coordinates are within bounds."""
        if field.name == "x_coordinate" and not -25 <= v <= 25:
            raise ValueError("X coordinate must be between -25 and 25 feet")
        if field.name == "y_coordinate" and not 0 <= v <= 47:
            raise ValueError("Y coordinate must be between 0 and 47 feet")
        return v
    
    class Config:
        """Pydantic configuration for ShotData."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "player_id": 1628889,
                "team_id": 1660615785,
                "shot_id": 1,
                "x_coordinate": 5.2,
                "y_coordinate": 22.8,
                "shot_type": "jump_shot",
                "shot_zone": "mid_range",
                "shot_distance": 18,
                "made": True,
                "shot_value": 2,
                "period": 1,
                "time_remaining": "11:23",
                "assisted": True,
                "assist_player_id": 1628365,
                "contested": True,
                "nearest_defender_id": 1630207,
                "shot_clock": 18.5,
                "play_time": "18:32"
            }
        }


class PlayByPlayEntry(BasePipelineModel):
    """
    Individual play events in the game sequence.
    
    Records detailed information about each play in chronological order.
    """
    
    # Game identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    
    # Play identification
    play_id: int = Field(
        ...,
        ge=1,
        description="Unique play identifier"
    )
    
    # Play sequence
    play_number: conint(ge=1) = Field(
        ...,
        description="Sequential play number in the game"
    )
    
    # Timing
    period: conint(ge=1, le=5) = Field(
        ...,
        description="Period when play occurred"
    )
    time_remaining: str = Field(
        ...,
        pattern=r'^[0-9]{1,2}:[0-9]{2}$',
        description="Time remaining in period (MM:SS)"
    )
    
    # Play type and description
    play_type: PlayType = Field(
        ...,
        description="Type of play that occurred"
    )
    description: str = Field(
        ...,
        description="Text description of the play"
    )
    
    # Players involved
    player1_id: Optional[int] = Field(
        None,
        ge=1,
        description="Primary player involved in play"
    )
    player2_id: Optional[int] = Field(
        None,
        ge=1,
        description="Secondary player involved in play"
    )
    player3_id: Optional[int] = Field(
        None,
        ge=1,
        description="Tertiary player involved in play"
    )
    
    # Teams
    team1_id: Optional[int] = Field(
        None,
        ge=1,
        description="Primary team involved in play"
    )
    team2_id: Optional[int] = Field(
        None,
        ge=1,
        description="Secondary team involved in play"
    )
    
    # Score impact
    home_score_after: Optional[conint(ge=0, le=200)] = Field(
        None,
        description="Home team score after play"
    )
    away_score_after: Optional[conint(ge=0, le=200)] = Field(
        None,
        description="Away team score after play"
    )
    
    # Shot details (for shot plays)
    shot_attempted: bool = Field(
        default=False,
        description="Whether the play involved a shot attempt"
    )
    shot_made: Optional[bool] = Field(
        None,
        description="Whether the shot was made"
    )
    shot_value: Optional[conint(ge=1, le=3)] = Field(
        None,
        description="Point value of shot"
    )
    shot_location: Optional[Dict[str, float]] = Field(
        None,
        description="Shot coordinates {x: float, y: float}"
    )
    
    # Foul details (for foul plays)
    foul_type: Optional[str] = Field(
        None,
        description="Type of foul committed"
    )
    foul_player: Optional[int] = Field(
        None,
        ge=1,
        description="Player who committed the foul"
    )
    personal_fouls: Optional[conint(ge=0, le=6)] = Field(
        None,
        description="Player's total personal fouls after this play"
    )
    
    # Free throw details (for free throw plays)
    free_throws_made: Optional[conint(ge=0, le=3)] = Field(
        None,
        description="Free throws made in this play"
    )
    free_throws_attempted: Optional[conint(ge=0, le=3)] = Field(
        None,
        description="Free throws attempted in this play"
    )
    
    # Jump ball details (for jump ball plays)
    jump_ball_players: Optional[List[int]] = Field(
        None,
        description="Players involved in jump ball"
    )
    
    # Timeout details
    timeout_team: Optional[int] = Field(
        None,
        ge=1,
        description="Team that called timeout"
    )
    timeout_type: Optional[str] = Field(
        None,
        description="Type of timeout (full, 20-second, etc.)"
    )
    
    # Violation details
    violation_type: Optional[str] = Field(
        None,
        description="Type of violation committed"
    )
    violation_player: Optional[int] = Field(
        None,
        ge=1,
        description="Player who committed the violation"
    )
    
    # Video reference
    video_available: bool = Field(
        default=True,
        description="Whether video is available for this play"
    )
    video_url: Optional[str] = Field(
        None,
        description="URL to play video if available"
    )
    
    @field_validator("play_number")
    @classmethod
    def validate_play_sequence(cls, v):
        """Ensure play numbers are sequential."""
        if v < 1:
            raise ValueError("Play number must be positive")
        return v
    
    @field_validator("free_throws_made", "free_throws_attempted")
    @classmethod
    def validate_free_throws(cls, v, values):
        """Ensure made free throws don't exceed attempted."""
        if v is not None and values.get("free_throws_attempted"):
            if v > values["free_throws_attempted"]:
                raise ValueError("Made free throws cannot exceed attempted")
        return v
    
    class Config:
        """Pydantic configuration for PlayByPlayEntry."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "play_id": 1,
                "play_number": 1,
                "period": 1,
                "time_remaining": "12:00",
                "play_type": "jump_ball",
                "description": "Jump ball: Wilson vs. Stewart",
                "player1_id": 1628889,
                "player2_id": 1628889,
                "team1_id": 1660615785,
                "team2_id": 1611661323,
                "jump_ball_players": [1628889, 1628889],
                "video_available": True
            }
        }


class PotentialAssist(BasePipelineModel):
    """
    Pass-to-shot relationships tracking potential assists.
    
    Analyzes passes that could have resulted in assists.
    """
    
    # Game and player identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    passer_player_id: int = Field(
        ...,
        ge=1,
        description="Player who made the pass"
    )
    shooter_player_id: int = Field(
        ...,
        ge=1,
        description="Player who received the pass and shot"
    )
    team_id: int = Field(
        ...,
        ge=1,
        description="Team of the passer and shooter"
    )
    
    # Play identification
    play_id: int = Field(
        ...,
        ge=1,
        description="Associated play-by-play entry ID"
    )
    shot_id: int = Field(
        ...,
        ge=1,
        description="Associated shot attempt ID"
    )
    
    # Timing
    period: conint(ge=1, le=5) = Field(
        ...,
        description="Period when pass was made"
    )
    time_remaining: str = Field(
        ...,
        pattern=r'^[0-9]{1,2}:[0-9]{2}$',
        description="Time remaining in period (MM:SS)"
    )
    
    # Pass details
    pass_type: str = Field(
        ...,
        description="Type of pass (chest, bounce, no-look, etc.)"
    )
    pass_quality: str = Field(
        ...,
        description="Quality of pass (excellent, good, average, poor)"
    )
    
    # Shot context
    shot_distance: conint(ge=0, le=50) = Field(
        ...,
        description="Distance of shot in feet"
    )
    shot_type: str = Field(
        ...,
        description="Type of shot taken"
    )
    shot_result: ShotResult = Field(
        ...,
        description="Result of the shot attempt"
    )
    
    # Tracking metrics
    pass_to_shot_time: confloat(ge=0, le=10) = Field(
        ...,
        description="Time from pass to shot in seconds"
    )
    defensive_pressure: str = Field(
        ...,
        description="Level of defensive pressure on shooter"
    )
    pass_accuracy: confloat(ge=0, le=1) = Field(
        ...,
        description="Accuracy of the pass (0-1 scale)"
    )
    
    # Shot location
    shot_x: confloat(ge=-25, le=25) = Field(
        ...,
        description="X coordinate of shot"
    )
    shot_y: confloat(ge=0, le=47) = Field(
        ...,
        description="Y coordinate of shot"
    )
    
    # Pass value
    expected_assist_value: confloat(ge=0, le=3) = Field(
        ...,
        description="Expected point value from assist"
    )
    assist_conversion_rate: confloat(ge=0, le=1) = Field(
        ...,
        description="Historical conversion rate for similar passes"
    )
    
    # Contextual factors
    court_position: str = Field(
        ...,
        description="Court area where pass was made"
    )
    passer_defender_distance: confloat(ge=0, le=30) = Field(
        ...,
        description="Distance between passer and nearest defender"
    )
    shooter_defender_distance: confloat(ge=0, le=30) = Field(
        ...,
        description="Distance between shooter and nearest defender"
    )
    
    @field_validator("pass_quality")
    @classmethod
    def validate_pass_quality(cls, v):
        """Validate pass quality values."""
        valid_qualities = ["excellent", "good", "average", "poor"]
        if v not in valid_qualities:
            raise ValueError(f"Pass quality must be one of: {valid_qualities}")
        return v
    
    @field_validator("defensive_pressure")
    @classmethod
    def validate_defensive_pressure(cls, v):
        """Validate defensive pressure levels."""
        valid_levels = ["none", "light", "moderate", "heavy", "contested"]
        if v not in valid_levels:
            raise ValueError(f"Defensive pressure must be one of: {valid_levels}")
        return v
    
    class Config:
        """Pydantic configuration for PotentialAssist."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "passer_player_id": 1628365,
                "shooter_player_id": 1628889,
                "team_id": 1660615785,
                "play_id": 45,
                "shot_id": 32,
                "period": 2,
                "time_remaining": "8:34",
                "pass_type": "chest",
                "pass_quality": "excellent",
                "shot_distance": 16,
                "shot_type": "jump_shot",
                "shot_result": "made",
                "pass_to_shot_time": 1.2,
                "defensive_pressure": "light",
                "pass_accuracy": 0.95,
                "shot_x": 4.2,
                "shot_y": 21.5,
                "expected_assist_value": 2.0,
                "assist_conversion_rate": 0.65,
                "court_position": "perimeter",
                "passer_defender_distance": 8.5,
                "shooter_defender_distance": 6.2
            }
        }


class HockeyAssist(BasePipelineModel):
    """
    Secondary assist tracking for hockey-style assists.
    
    Records assists on assists - passes that led to the primary assist.
    """
    
    # Game and player identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    primary_assister_id: int = Field(
        ...,
        ge=1,
        description="Player who made the primary assist"
    )
    hockey_assister_id: int = Field(
        ...,
        ge=1,
        description="Player who made the hockey assist"
    )
    scorer_player_id: int = Field(
        ...,
        ge=1,
        description="Player who scored"
    )
    team_id: int = Field(
        ...,
        ge=1,
        description="Team of all players involved"
    )
    
    # Associated plays
    hockey_play_id: int = Field(
        ...,
        ge=1,
        description="Hockey assist play-by-play entry ID"
    )
    primary_assist_play_id: int = Field(
        ...,
        ge=1,
        description="Primary assist play-by-play entry ID"
    )
    shot_play_id: int = Field(
        ...,
        ge=1,
        description="Shot/play-by-play entry ID"
    )
    
    # Timing - hockey assist moment
    hockey_period: conint(ge=1, le=5) = Field(
        ...,
        description="Period when hockey assist occurred"
    )
    hockey_time: str = Field(
        ...,
        pattern=r'^[0-9]{1,2}:[0-9]{2}$',
        description="Time when hockey assist occurred"
    )
    
    # Timing - sequence timing
    hockey_to_assist_time: confloat(ge=0, le=30) = Field(
        ...,
        description="Time between hockey assist and primary assist"
    )
    assist_to_shot_time: confloat(ge=0, le=30) = Field(
        ...,
        description="Time between primary assist and shot"
    )
    total_sequence_time: confloat(ge=0, le=60) = Field(
        ...,
        description="Total time from hockey assist to shot"
    )
    
    # Pass details
    hockey_pass_type: str = Field(
        ...,
        description="Type of hockey assist pass"
    )
    primary_pass_type: str = Field(
        ...,
        description="Type of primary assist pass"
    )
    
    # Pass quality
    hockey_pass_quality: str = Field(
        ...,
        description="Quality of hockey assist pass"
    )
    primary_pass_quality: str = Field(
        ...,
        description="Quality of primary assist pass"
    )
    
    # Shot context
    shot_distance: conint(ge=0, le=50) = Field(
        ...,
        description="Distance of final shot in feet"
    )
    shot_type: str = Field(
        ...,
        description="Type of final shot taken"
    )
    shot_made: bool = Field(
        ...,
        description="Whether the shot was made"
    )
    shot_value: conint(ge=1, le=3) = Field(
        ...,
        description="Point value of the shot"
    )
    
    # Basketball IQ metrics
    hockey_vision_rating: confloat(ge=0, le=10) = Field(
        ...,
        description="Hockey assist player's court vision (0-10)"
    )
    spacing_value: confloat(ge=0, le=5) = Field(
        ...,
        description="Court spacing value created by hockey assist"
    )
    
    # Pass locations
    hockey_pass_x: confloat(ge=-25, le=25) = Field(
        ...,
        description="X coordinate where hockey assist pass was made"
    )
    hockey_pass_y: confloat(ge=0, le=47) = Field(
        ...,
        description="Y coordinate where hockey assist pass was made"
    )
    primary_pass_x: confloat(ge=-25, le=25) = Field(
        ...,
        description="X coordinate where primary assist pass was made"
    )
    primary_pass_y: confloat(ge=0, le=47) = Field(
        ...,
        description="Y coordinate where primary assist pass was made"
    )
    
    # Defensive factors
    hockey_pass_defense: str = Field(
        ...,
        description="Defensive pressure on hockey assist pass"
    )
    primary_pass_defense: str = Field(
        ...,
        description="Defensive pressure on primary assist pass"
    )
    
    # Advanced metrics
    hockey_assist_value: confloat(ge=0, le=3) = Field(
        ...,
        description="Estimated value of the hockey assist"
    )
    assist_chain_complexity: confloat(ge=0, le=10) = Field(
        ...,
        description="Complexity of the assist chain (0-10)"
    )
    
    # Recognition
    credited: bool = Field(
        default=False,
        description="Whether hockey assist is officially credited"
    )
    highlight_play: bool = Field(
        default=False,
        description="Whether this was a highlight-worthy play"
    )
    
    @field_validator("hockey_to_assist_time", "assist_to_shot_time", "total_sequence_time")
    @classmethod
    def validate_timing(cls, v, field):
        """Validate timing constraints."""
        if v < 0:
            raise ValueError(f"{field.name} cannot be negative")
        if field.name == "total_sequence_time" and v > 60:
            raise ValueError("Total sequence time cannot exceed 60 seconds")
        return v
    
    class Config:
        """Pydantic configuration for HockeyAssist."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "primary_assister_id": 1628365,
                "hockey_assister_id": 1630207,
                "scorer_player_id": 1628889,
                "team_id": 1660615785,
                "hockey_play_id": 78,
                "primary_assist_play_id": 82,
                "shot_play_id": 85,
                "hockey_period": 3,
                "hockey_time": "6:45",
                "hockey_to_assist_time": 2.1,
                "assist_to_shot_time": 1.8,
                "total_sequence_time": 3.9,
                "hockey_pass_type": "skip",
                "primary_pass_type": "drive_and_kick",
                "hockey_pass_quality": "good",
                "primary_pass_quality": "excellent",
                "shot_distance": 22,
                "shot_type": "three_point_jump",
                "shot_made": True,
                "shot_value": 3,
                "hockey_vision_rating": 7.8,
                "spacing_value": 3.2,
                "hockey_pass_x": -12.5,
                "hockey_pass_y": 18.2,
                "primary_pass_x": 8.7,
                "primary_pass_y": 25.1,
                "hockey_pass_defense": "moderate",
                "primary_pass_defense": "light",
                "hockey_assist_value": 2.1,
                "assist_chain_complexity": 6.5,
                "credited": False,
                "highlight_play": True
            }
        }


class PlayTypeData(BasePipelineModel):
    """
    Categorized play analysis and classification.
    
    Analyzes and categorizes plays by type for tactical analysis.
    """
    
    # Game and player identification
    game_id: int = Field(
        ...,
        ge=1,
        description="Game identifier"
    )
    team_id: int = Field(
        ...,
        ge=1,
        description="Team identifier"
    )
    
    # Play identification
    play_type_id: int = Field(
        ...,
        ge=1,
        description="Unique play type analysis ID"
    )
    play_id: int = Field(
        ...,
        ge=1,
        description="Associated play-by-play entry ID"
    )
    
    # Play categorization
    primary_type: PlayType = Field(
        ...,
        description="Primary play type classification"
    )
    secondary_type: Optional[PlayType] = Field(
        None,
        description="Secondary play type (for complex plays)"
    )
    
    # Tactical classification
    offensive_scheme: str = Field(
        ...,
        description="Offensive play called or executed"
    )
    defensive_scheme: Optional[str] = Field(
        None,
        description="Defensive scheme played against"
    )
    
    # Formation and alignment
    formation: str = Field(
        ...,
        description="Player formation/alignment"
    )
    play_action: Optional[str] = Field(
        None,
        description="Action taken within the play"
    )
    
    # Success metrics
    play_successful: bool = Field(
        ...,
        description="Whether the play achieved its intended result"
    )
    efficiency_rating: confloat(ge=0, le=10) = Field(
        ...,
        description="Play efficiency rating (0-10 scale)"
    )
    
    # Timing and tempo
    play_duration: confloat(ge=0, le=30) = Field(
        ...,
        description="Duration of the play in seconds"
    )
    possession_start_time: str = Field(
        ...,
        pattern=r'^[0-9]{1,2}:[0-9]{2}$',
        description="Time when possession started"
    )
    possession_end_time: Optional[str] = Field(
        None,
        pattern=r'^[0-9]{1,2}:[0-9]{2}$',
        description="Time when possession ended"
    )
    
    # Players involved
    primary_player_id: Optional[int] = Field(
        None,
        ge=1,
        description="Primary player executing the play"
    )
    secondary_player_ids: Optional[List[int]] = Field(
        None,
        description="Secondary players involved in the play"
    )
    
    # Result details
    outcome: str = Field(
        ...,
        description="Specific outcome of the play"
    )
    points_result: Optional[conint(ge=0, le=6)] = Field(
        None,
        description="Points scored as result of play"
    )
    possession_result: str = Field(
        ...,
        description="Final result of possession"
    )
    
    # Advanced metrics
    expected_points: confloat(ge=0, le=3) = Field(
        ...,
        description="Expected points from this play type"
    )
    value_added: confloat(ge=-3, le=3) = Field(
        ...,
        description="Value added compared to average play"
    )
    
    # Context factors
    court_position: str = Field(
        ...,
        description="Court area where play occurred"
    )
    score_situation: str = Field(
        ...,
        description="Score situation during play"
    )
    time_situation: str = Field(
        ...,
        description="Game time situation"
    )
    
    # Coaching decisions
    called_play: bool = Field(
        default=False,
        description="Whether this was a called play vs. improvised"
    )
    coach_decision: Optional[str] = Field(
        None,
        description="Coaching decision context"
    )
    
    # Analytics
    similarity_score: Optional[confloat(ge=0, le=1)] = Field(
        None,
        description="Similarity to other plays of this type"
    )
    unique_identifier: Optional[str] = Field(
        None,
        description="Identifier for unique play types"
    )
    
    @field_validator("efficiency_rating")
    @classmethod
    def validate_efficiency_rating(cls, v):
        """Ensure efficiency rating is within bounds."""
        if not 0 <= v <= 10:
            raise ValueError("Efficiency rating must be between 0 and 10")
        return v
    
    @field_validator("primary_type", "secondary_type")
    @classmethod
    def validate_play_types_different(cls, v, values):
        """Ensure primary and secondary types are different if both set."""
        primary = values.get("primary_type")
        if primary and v and v == primary:
            raise ValueError("Primary and secondary play types must be different")
        return v
    
    class Config:
        """Pydantic configuration for PlayTypeData."""
        json_schema_extra = {
            "example": {
                "game_id": 12025728,
                "team_id": 1660615785,
                "play_type_id": 1,
                "play_id": 42,
                "primary_type": "shot",
                "secondary_type": "assist",
                "offensive_scheme": "pick_and_roll",
                "defensive_scheme": "switch",
                "formation": "1-4_high",
                "play_action": "roll_to_rim",
                "play_successful": True,
                "efficiency_rating": 8.5,
                "play_duration": 8.2,
                "possession_start_time": "7:45",
                "possession_end_time": "7:15",
                "primary_player_id": 1628365,
                "secondary_player_ids": [1628889, 1630207],
                "outcome": "layup_made",
                "points_result": 2,
                "possession_result": "basket",
                "expected_points": 1.8,
                "value_added": 0.2,
                "court_position": "paint",
                "score_situation": "tied",
                "time_situation": "early_game",
                "called_play": True,
                "coach_decision": "keep_scheme",
                "similarity_score": 0.75
            }
        }


class DataQualityReport(BasePipelineModel):
    """
    Validation results and data quality metrics.
    
    Tracks data validation results, quality scores, and integrity checks
    for all WNBA data pipeline components.
    """
    
    # Report identification
    report_id: int = Field(
        ...,
        ge=1,
        description="Unique quality report identifier"
    )
    report_date: date = Field(
        ...,
        description="Date the quality report was generated"
    )
    
    # Data source information
    data_source: str = Field(
        ...,
        description="Source of the data being validated"
    )
    source_version: Optional[str] = Field(
        None,
        description="Version of the data source"
    )
    
    # Overall quality metrics
    overall_quality_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Overall data quality score (0-100)"
    )
    completeness_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data completeness score"
    )
    accuracy_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data accuracy score"
    )
    consistency_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data consistency score"
    )
    timeliness_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data timeliness score"
    )
    
    # Validation results
    total_records: conint(ge=0) = Field(
        ...,
        description="Total number of records validated"
    )
    valid_records: conint(ge=0) = Field(
        ...,
        description="Number of valid records"
    )
    invalid_records: conint(ge=0) = Field(
        ...,
        description="Number of invalid records"
    )
    warning_records: conint(ge=0) = Field(
        ...,
        description="Number of records with warnings"
    )
    
    # Error categories
    missing_data_errors: conint(ge=0) = Field(
        default=0,
        description="Number of missing data errors"
    )
    format_errors: conint(ge=0) = Field(
        default=0,
        description="Number of format validation errors"
    )
    range_errors: conint(ge=0) = Field(
        default=0,
        description="Number of out-of-range errors"
    )
    consistency_errors: conint(ge=0) = Field(
        default=0,
        description="Number of consistency errors"
    )
    duplicate_errors: conint(ge=0) = Field(
        default=0,
        description="Number of duplicate record errors"
    )
    
    # Field-level validation
    field_validation_results: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Detailed field-level validation results"
    )
    
    # Business rule validation
    business_rule_violations: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of business rule violations"
    )
    
    # Referential integrity
    referential_integrity_checks: Dict[str, conint(ge=0)] = Field(
        default_factory=dict,
        description="Results of referential integrity checks"
    )
    
    # Data patterns and trends
    anomaly_flags: List[str] = Field(
        default_factory=list,
        description="List of detected anomalies"
    )
    outlier_records: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Records flagged as statistical outliers"
    )
    
    # Temporal consistency
    temporal_anomalies: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Temporal consistency issues detected"
    )
    
    # Data lineage
    data_lineage: Optional[Dict[str, str]] = Field(
        None,
        description="Data lineage and transformation history"
    )
    
    # Validation metadata
    validation_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when validation was performed"
    )
    validator_version: str = Field(
        ...,
        description="Version of validation engine used"
    )
    validation_duration_seconds: Optional[confloat(ge=0)] = Field(
        None,
        description="Duration of validation process in seconds"
    )
    
    # Recommendations
    quality_recommendations: List[str] = Field(
        default_factory=list,
        description="Recommendations for improving data quality"
    )
    action_items: List[str] = Field(
        default_factory=list,
        description="Recommended action items"
    )
    
    # Certification
    quality_certified: bool = Field(
        default=False,
        description="Whether data quality meets certification standards"
    )
    certification_level: Optional[str] = Field(
        None,
        pattern=r'^(Bronze|Silver|Gold|Platinum)$',
        description="Quality certification level"
    )
    certification_expiry: Optional[date] = Field(
        None,
        description="Expiry date of quality certification"
    )
    
    # Compliance
    regulatory_compliance: Dict[str, bool] = Field(
        default_factory=dict,
        description="Regulatory compliance status"
    )
    
    @field_validator("overall_quality_score", "completeness_score", "accuracy_score", 
              "consistency_score", "timeliness_score")
    @classmethod
    def validate_scores(cls, v):
        """Ensure all quality scores are within bounds."""
        if not 0 <= v <= 100:
            raise ValueError("Quality scores must be between 0 and 100")
        return v
    
    @field_validator("valid_records", "invalid_records", "warning_records")
    @classmethod
    def validate_record_counts(cls, v, values):
        """Ensure record counts sum to total records."""
        total = values.get("total_records")
        if total is not None and v is not None:
            valid = values.get("valid_records", 0)
            invalid = values.get("invalid_records", 0)
            warning = values.get("warning_records", 0)
            if valid + invalid + warning != total:
                raise ValueError("Record counts must sum to total records")
        return v
    
    @field_validator("certification_level", "certification_expiry")
    @classmethod
    def validate_certification(cls, v, values):
        """Ensure certification level and expiry are consistent."""
        certified = values.get("quality_certified")
        if certified and not v:
            raise ValueError("Certification level required for certified data")
        if not certified and v:
            raise ValueError("Cannot have certification without being certified")
        return v
    
    @property
    def error_rate(self) -> float:
        """Calculate error rate as percentage."""
        if self.total_records == 0:
            return 0.0
        return (self.invalid_records / self.total_records) * 100
    
    @property
    def pass_rate(self) -> float:
        """Calculate pass rate as percentage."""
        if self.total_records == 0:
            return 0.0
        return (self.valid_records / self.total_records) * 100
    
    class Config:
        """Pydantic configuration for DataQualityReport."""
        json_schema_extra = {
            "example": {
                "report_id": 1,
                "report_date": "2024-06-15",
                "data_source": "wnba_api",
                "source_version": "v2.1",
                "overall_quality_score": 94.5,
                "completeness_score": 96.2,
                "accuracy_score": 95.8,
                "consistency_score": 93.1,
                "timeliness_score": 94.7,
                "total_records": 1250,
                "valid_records": 1180,
                "invalid_records": 45,
                "warning_records": 25,
                "missing_data_errors": 12,
                "format_errors": 15,
                "range_errors": 8,
                "consistency_errors": 5,
                "duplicate_errors": 5,
                "field_validation_results": {
                    "player_id": {"valid_count": 1245, "invalid_count": 5},
                    "team_id": {"valid_count": 1250, "invalid_count": 0}
                },
                "business_rule_violations": [
                    {"rule": "min_max_height", "violations": 3},
                    {"rule": "valid_position", "violations": 2}
                ],
                "referential_integrity_checks": {
                    "team_references": 0,
                    "player_references": 2
                },
                "anomaly_flags": ["unusual_scoring_pattern", "outlier_pace"],
                "outlier_records": [
                    {"player_id": 12345, "metric": "points", "value": 75}
                ],
                "validator_version": "1.2.3",
                "validation_duration_seconds": 45.7,
                "quality_recommendations": [
                    "Improve timestamp precision",
                    "Add field constraints validation"
                ],
                "action_items": [
                    "Review duplicate detection logic",
                    "Update validation rules for new fields"
                ],
                "quality_certified": True,
                "certification_level": "Gold",
                "certification_expiry": "2024-12-15",
                "regulatory_compliance": {
                    "privacy": True,
                    "data_governance": True
                }
            }
        }