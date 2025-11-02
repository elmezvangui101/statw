"""Database models using SQLAlchemy ORM."""
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Date, Numeric,
    ForeignKey, Text, JSON, CheckConstraint, Index, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class User(Base):
    """User model for authentication and profile."""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    username = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    avatar_url = Column(Text)
    subscription_tier = Column(
        String(20),
        default="free",
        nullable=False
    )
    email_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    favorites = relationship("UserFavorite", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("UserAlert", back_populates="user", cascade="all, delete-orphan")
    comparison_history = relationship("ComparisonHistory", back_populates="user", cascade="all, delete-orphan")


class Team(Base):
    """WNBA team model."""
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    city = Column(String(100), nullable=False)
    abbreviation = Column(String(3), unique=True, nullable=False, index=True)
    conference = Column(String(10), nullable=False)
    division = Column(String(20), nullable=False)
    founded_year = Column(Integer)
    arena = Column(String(150))
    arena_capacity = Column(Integer)
    colors = Column(JSON)
    logo_url = Column(Text)
    website_url = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    players = relationship("Player", back_populates="team", foreign_keys="Player.team_id")
    home_games = relationship("Game", foreign_keys="Game.home_team_id", back_populates="home_team")
    away_games = relationship("Game", foreign_keys="Game.away_team_id", back_populates="away_team")
    matchup_stats_as_opponent = relationship("MatchupSpecificStats", 
                                           foreign_keys="MatchupSpecificStats.opponent_team_id", 
                                           back_populates="opponent_team",
                                           cascade="all, delete-orphan")


class Player(Base):
    """WNBA player model."""
    __tablename__ = "players"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="SET NULL"))
    position = Column(String(10))
    height_inches = Column(Integer)
    weight_lbs = Column(Integer)
    birth_date = Column(Date)
    college = Column(String(100))
    country = Column(String(2), default="US")
    jersey_number = Column(Integer)
    experience_years = Column(Integer, default=0)
    salary = Column(Numeric(10, 2))
    photo_url = Column(Text)
    is_active = Column(Boolean, default=True)
    is_rookie = Column(Boolean, default=False)
    rookie_year = Column(Integer)
    draft_pick = Column(Integer)
    draft_round = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    team = relationship("Team", back_populates="players", foreign_keys=[team_id])
    stats = relationship("PlayerStats", back_populates="player", cascade="all, delete-orphan")
    shot_chart_data = relationship("ShotChartData", back_populates="player", cascade="all, delete-orphan")
    favorited_by = relationship("UserFavorite", back_populates="player", cascade="all, delete-orphan")
    
    # Advanced Analytics Relationships
    potential_assists = relationship("PotentialAssist", back_populates="player", cascade="all, delete-orphan")
    hockey_assists = relationship("HockeyAssist", back_populates="player", cascade="all, delete-orphan")
    play_type_efficiency = relationship("PlayTypeEfficiency", back_populates="player", cascade="all, delete-orphan")
    shot_quality_metrics = relationship("ShotQualityMetrics", back_populates="player", cascade="all, delete-orphan")
    defensive_impact = relationship("DefensiveImpact", back_populates="player", cascade="all, delete-orphan")
    consistency_scores = relationship("ConsistencyScore", back_populates="player", cascade="all, delete-orphan")
    clutch_performance = relationship("ClutchPerformance", back_populates="player", cascade="all, delete-orphan")
    matchup_specific_stats = relationship("MatchupSpecificStats", back_populates="player", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_player_name", "name"),
        Index("idx_player_team", "team_id"),
        Index("idx_player_active", "is_active"),
    )


class Game(Base):
    """WNBA game model."""
    __tablename__ = "games"
    
    id = Column(Integer, primary_key=True)
    home_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    away_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    game_date = Column(DateTime(timezone=True), nullable=False, index=True)
    season = Column(Integer, nullable=False, index=True)
    game_type = Column(String(20), default="regular")
    status = Column(String(20), default="scheduled", index=True)
    venue = Column(String(150))
    attendance = Column(Integer)
    home_score = Column(Integer, default=0)
    away_score = Column(Integer, default=0)
    home_quarter_scores = Column(JSON)
    away_quarter_scores = Column(JSON)
    game_duration_minutes = Column(Integer)
    attendance_final = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    home_team = relationship("Team", foreign_keys=[home_team_id], back_populates="home_games")
    away_team = relationship("Team", foreign_keys=[away_team_id], back_populates="away_games")
    player_stats = relationship("PlayerStats", back_populates="game", cascade="all, delete-orphan")
    play_by_play = relationship("PlayByPlay", back_populates="game", cascade="all, delete-orphan")
    
    # Advanced Analytics Relationships
    potential_assists_data = relationship("PotentialAssist", back_populates="game", cascade="all, delete-orphan")
    hockey_assists_data = relationship("HockeyAssist", back_populates="game", cascade="all, delete-orphan")
    play_type_efficiency_data = relationship("PlayTypeEfficiency", back_populates="game", cascade="all, delete-orphan")
    shot_quality_metrics_data = relationship("ShotQualityMetrics", back_populates="game", cascade="all, delete-orphan")
    defensive_impact_data = relationship("DefensiveImpact", back_populates="game", cascade="all, delete-orphan")
    consistency_scores_data = relationship("ConsistencyScore", back_populates="game", cascade="all, delete-orphan")
    clutch_performance_data = relationship("ClutchPerformance", back_populates="game", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("home_team_id != away_team_id", name="check_different_teams"),
        CheckConstraint("home_score >= 0", name="check_home_score_non_negative"),
        CheckConstraint("away_score >= 0", name="check_away_score_non_negative"),
        Index("idx_game_date", "game_date"),
        Index("idx_game_season", "season"),
        Index("idx_game_status", "status"),
    )


class PlayerStats(Base):
    """Player statistics model."""
    __tablename__ = "player_stats"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"))
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date)
    
    # Basic stats
    minutes_played = Column(Numeric(5, 2), default=0)
    points = Column(Integer, default=0)
    rebounds = Column(Integer, default=0)
    assists = Column(Integer, default=0)
    steals = Column(Integer, default=0)
    blocks = Column(Integer, default=0)
    turnovers = Column(Integer, default=0)
    fouls = Column(Integer, default=0)
    
    # Shooting stats
    field_goals_made = Column(Integer, default=0)
    field_goals_attempted = Column(Integer, default=0)
    three_pointers_made = Column(Integer, default=0)
    three_pointers_attempted = Column(Integer, default=0)
    free_throws_made = Column(Integer, default=0)
    free_throws_attempted = Column(Integer, default=0)
    
    # Advanced stats
    offensive_rebounds = Column(Integer, default=0)
    defensive_rebounds = Column(Integer, default=0)
    plus_minus = Column(Integer, default=0)
    
    # Calculated advanced metrics
    true_shooting_pct = Column(Numeric(5, 4))
    effective_fg_pct = Column(Numeric(5, 4))
    usage_rate = Column(Numeric(5, 4))
    player_efficiency_rating = Column(Numeric(6, 2))
    box_plus_minus = Column(Numeric(6, 2))
    
    # Play type stats
    potential_assists = Column(Integer, default=0)
    hockey_assists = Column(Integer, default=0)
    secondary_assists = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="stats")
    game = relationship("Game", back_populates="player_stats")
    
    # Indexes
    __table_args__ = (
        Index("idx_player_stats_player", "player_id"),
        Index("idx_player_stats_game", "game_id"),
        Index("idx_player_stats_season", "season"),
        Index("idx_player_stats_date", "game_date"),
    )


class ShotChartData(Base):
    """Shot chart data model."""
    __tablename__ = "shot_chart_data"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False)
    
    # Shot details
    shot_made = Column(Boolean, nullable=False)
    shot_type = Column(String(50))
    shot_zone = Column(String(50))
    shot_distance = Column(Numeric(5, 2))
    x_coord = Column(Numeric(6, 2))
    y_coord = Column(Numeric(6, 2))
    quarter = Column(Integer)
    time_remaining = Column(String(10))
    shot_value = Column(Integer)
    assisted = Column(Boolean, default=False)
    play_type = Column(String(50))
    defender_distance = Column(Numeric(5, 2))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="shot_chart_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_shot_chart_player", "player_id"),
        Index("idx_shot_chart_game", "game_id"),
        Index("idx_shot_chart_season", "season"),
    )


class PlayByPlay(Base):
    """Play-by-play data model."""
    __tablename__ = "play_by_play"
    
    id = Column(Integer, primary_key=True)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    period = Column(Integer, nullable=False)
    time_remaining = Column(String(10))
    play_type = Column(String(50))
    description = Column(Text)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="SET NULL"))
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="SET NULL"))
    home_score = Column(Integer)
    away_score = Column(Integer)
    play_data = Column(JSON)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    game = relationship("Game", back_populates="play_by_play")
    
    # Indexes
    __table_args__ = (
        Index("idx_pbp_game", "game_id"),
        Index("idx_pbp_player", "player_id"),
    )


class UserFavorite(Base):
    """User favorite players model."""
    __tablename__ = "user_favorites"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="favorites")
    player = relationship("Player", back_populates="favorited_by")
    
    # Constraints - prevent duplicate favorites
    __table_args__ = (
        Index("idx_user_favorites", "user_id", "player_id", unique=True),
    )


class UserAlert(Base):
    """User custom alerts model."""
    __tablename__ = "user_alerts"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"))
    alert_type = Column(String(50), nullable=False)
    stat_type = Column(String(50))
    threshold_value = Column(Numeric(10, 2))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="alerts")


class ComparisonHistory(Base):
    """User player comparison history."""
    __tablename__ = "comparison_history"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    player_ids = Column(JSON, nullable=False)  # Array of player IDs
    comparison_type = Column(String(50))
    filters = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="comparison_history")
    
    # Indexes
    __table_args__ = (
        Index("idx_comparison_user", "user_id"),
        Index("idx_comparison_created", "created_at"),
    )
