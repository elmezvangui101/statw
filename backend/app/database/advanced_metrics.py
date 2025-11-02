"""Advanced analytics database models for StatW.
Contains models for potential assists, hockey assists, play type efficiency,
shot quality metrics, defensive impact, consistency scores, clutch performance,
and matchup-specific stats.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Date, Numeric, 
    ForeignKey, Text, JSON, CheckConstraint, Index, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class PotentialAssist(Base):
    """Tracks potential assists - passes that lead to shot attempts."""
    __tablename__ = "potential_assists"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Potential Assist Details
    total_potential_assists = Column(Integer, default=0, nullable=False)
    potential_assist_passes = Column(Integer, default=0, nullable=False)
    secondary_potential_assists = Column(Integer, default=0, nullable=False)
    
    # Conversion Metrics
    pass_to_shot_conversion_rate = Column(Numeric(5, 3), default=0.000)
    potential_assist_value = Column(Numeric(6, 2), default=0.00)
    
    # Contextual Metrics
    potential_assists_in_paint = Column(Integer, default=0)
    potential_assists_from_three = Column(Integer, default=0)
    potential_assists_in_clutch = Column(Integer, default=0)
    
    # Generated Metrics
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="potential_assists")
    game = relationship("Game", back_populates="potential_assists_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_potential_assists_player", "player_id"),
        Index("idx_potential_assists_game", "game_id"),
        Index("idx_potential_assists_season", "season"),
        Index("idx_potential_assists_date", "game_date"),
        Index("idx_potential_assists_conversion_rate", "pass_to_shot_conversion_rate"),
        CheckConstraint("total_potential_assists >= 0", name="check_positive_potential_assists"),
        CheckConstraint("potential_assist_passes >= 0", name="check_positive_potential_passes"),
    )


class HockeyAssist(Base):
    """Tracks hockey assists - the pass before the assist."""
    __tablename__ = "hockey_assists"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Hockey Assist Details
    total_hockey_assists = Column(Integer, default=0, nullable=False)
    primary_hockey_assists = Column(Integer, default=0, nullable=False)
    secondary_hockey_assists = Column(Integer, default=0, nullable=False)
    
    # Situational Context
    hockey_assists_leading_to_three = Column(Integer, default=0)
    hockey_assists_leading_to_midrange = Column(Integer, default=0)
    hockey_assists_leading_to_paint = Column(Integer, default=0)
    hockey_assists_in_transition = Column(Integer, default=0)
    
    # Value Metrics
    hockey_assist_points_created = Column(Numeric(6, 2), default=0.00)
    hockey_assist_efficiency = Column(Numeric(5, 3), default=0.000)
    
    # Advanced Context
    time_since_hockey_assist_seconds = Column(Numeric(8, 2), default=0.00)
    hockey_assists_within_3_seconds = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="hockey_assists")
    game = relationship("Game", back_populates="hockey_assists_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_hockey_assists_player", "player_id"),
        Index("idx_hockey_assists_game", "game_id"),
        Index("idx_hockey_assists_season", "season"),
        Index("idx_hockey_assists_date", "game_date"),
        Index("idx_hockey_assists_efficiency", "hockey_assist_efficiency"),
        CheckConstraint("total_hockey_assists >= 0", name="check_positive_hockey_assists"),
        CheckConstraint("hockey_assist_efficiency >= 0 AND hockey_assist_efficiency <= 1", 
                       name="check_hockey_assist_efficiency_range"),
    )


class PlayTypeEfficiency(Base):
    """Tracks efficiency by play type - isolation, pick-and-roll, etc."""
    __tablename__ = "play_type_efficiency"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Play Type Categories
    play_type = Column(String(50), nullable=False)
    
    # Volume Metrics
    plays_run = Column(Integer, default=0, nullable=False)
    plays_terminated_by_player = Column(Integer, default=0, nullable=False)
    
    # Efficiency Metrics
    points_per_play = Column(Numeric(4, 2), default=0.00)
    field_goals_made = Column(Integer, default=0)
    field_goals_attempted = Column(Integer, default=0)
    field_goal_percentage = Column(Numeric(5, 3), default=0.000)
    
    # Specific Play Type Metrics
    # Isolation
    iso_possessions = Column(Integer, default=0)
    iso_points = Column(Integer, default=0)
    iso_fg_made = Column(Integer, default=0)
    iso_fg_attempted = Column(Integer, default=0)
    iso_turnovers = Column(Integer, default=0)
    
    # Pick and Roll
    pnr_possessions = Column(Integer, default=0)
    pnr_points = Column(Integer, default=0)
    pnr_roll_man_points = Column(Integer, default=0)
    pnr_ball_handler_points = Column(Integer, default=0)
    pnr_turnovers = Column(Integer, default=0)
    
    # Transition
    transition_possessions = Column(Integer, default=0)
    transition_points = Column(Integer, default=0)
    transition_efficiency = Column(Numeric(5, 3), default=0.000)
    
    # Post Up
    post_up_possessions = Column(Integer, default=0)
    post_up_points = Column(Integer, default=0)
    post_up_fg_percentage = Column(Numeric(5, 3), default=0.000)
    post_up_turnovers = Column(Integer, default=0)
    
    # Offense Through Screens
    screen_assists = Column(Integer, default=0)
    screen_points = Column(Integer, default=0)
    off_screen_points = Column(Integer, default=0)
    
    # Cuts
    cut_possessions = Column(Integer, default=0)
    cut_points = Column(Integer, default=0)
    cut_fg_percentage = Column(Numeric(5, 3), default=0.000)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="play_type_efficiency")
    game = relationship("Game", back_populates="play_type_efficiency_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_play_type_efficiency_player", "player_id"),
        Index("idx_play_type_efficiency_game", "game_id"),
        Index("idx_play_type_efficiency_season", "season"),
        Index("idx_play_type_efficiency_type", "play_type"),
        Index("idx_play_type_efficiency_points_per_play", "points_per_play"),
        CheckConstraint("plays_run >= 0", name="check_positive_plays_run"),
        CheckConstraint("play_type IN ('isolation', 'pick_and_roll', 'pick_and_pop', 'transition', "
                       "'post_up', 'offense_through_screens', 'cuts', 'hand_off', 'spot_up', "
                       "'offensive_rebound', 'miscellaneous')", name="check_valid_play_type"),
    )


class ShotQualityMetrics(Base):
    """Tracks shot quality and expected value metrics."""
    __tablename__ = "shot_quality_metrics"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Shot Quality Scoring
    shot_quality_score = Column(Numeric(4, 2), default=0.00)  # 0-2 scale
    expected_shot_value = Column(Numeric(4, 2), default=0.00)  # Expected points per shot
    
    # Shot Quality by Location
    very_tight_shots = Column(Integer, default=0)
    tight_shots = Column(Integer, default=0)
    open_shots = Column(Integer, default=0)
    wide_open_shots = Column(Integer, default=0)
    
    # Shot Quality by Zone
    rim_quality_shots = Column(Integer, default=0)
    paint_quality_shots = Column(Integer, default=0)
    midrange_quality_shots = Column(Integer, default=0)
    three_point_quality_shots = Column(Integer, default=0)
    
    # Shot Difficulty Metrics
    contested_shots = Column(Integer, default=0)
    uncontested_shots = Column(Integer, default=0)
    shot_attempts_within_2_seconds = Column(Integer, default=0)
    shot_attempts_after_6_seconds = Column(Integer, default=0)
    
    # Shot Creation Context
    shot_assisted_rate = Column(Numeric(5, 3), default=0.000)
    catch_and_shoot_attempts = Column(Integer, default=0)
    pull_up_attempts = Column(Integer, default=0)
    
    # Shot Quality Performance
    very_tight_fg_percentage = Column(Numeric(5, 3), default=0.000)
    tight_fg_percentage = Column(Numeric(5, 3), default=0.000)
    open_fg_percentage = Column(Numeric(5, 3), default=0.000)
    wide_open_fg_percentage = Column(Numeric(5, 3), default=0.000)
    
    # Advanced Shot Metrics
    shot_quality_rating = Column(Numeric(4, 1), default=0.0)  # 0-10 scale
    shot_value_above_replacement = Column(Numeric(6, 2), default=0.00)
    shot_difficulty_index = Column(Numeric(4, 2), default=0.00)
    
    # Shot Selection Quality
    good_shot_percentage = Column(Numeric(5, 3), default=0.000)  # Shots with >0.5 expected value
    excellent_shot_percentage = Column(Numeric(5, 3), default=0.000)  # Shots with >0.8 expected value
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="shot_quality_metrics")
    game = relationship("Game", back_populates="shot_quality_metrics_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_shot_quality_player", "player_id"),
        Index("idx_shot_quality_game", "game_id"),
        Index("idx_shot_quality_season", "season"),
        Index("idx_shot_quality_score", "shot_quality_score"),
        Index("idx_shot_quality_rating", "shot_quality_rating"),
        CheckConstraint("shot_quality_score >= 0 AND shot_quality_score <= 2", 
                       name="check_shot_quality_score_range"),
        CheckConstraint("shot_quality_rating >= 0 AND shot_quality_rating <= 10", 
                       name="check_shot_quality_rating_range"),
    )


class DefensiveImpact(Base):
    """Tracks defensive impact and metrics."""
    __tablename__ = "defensive_impact"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Traditional Defense
    steals = Column(Integer, default=0)
    blocks = Column(Integer, default=0)
    deflections = Column(Integer, default=0)
    loose_balls_recovered = Column(Integer, default=0)
    
    # Advanced Defensive Metrics
    defensive_rebounds = Column(Integer, default=0)
    contested_shots = Column(Integer, default=0)
    shots_forced_to_miss = Column(Integer, default=0)
    
    # Individual Defense
    primary_defender_possessions = Column(Integer, default=0)
    opponent_points_allowed = Column(Integer, default=0)
    opponent_field_goals_allowed = Column(Integer, default=0)
    opponent_field_goals_attempted = Column(Integer, default=0)
    opponent_fg_percentage_allowed = Column(Numeric(5, 3), default=0.000)
    
    # Defense by Position
    guarding_point_guards = Column(Integer, default=0)
    guarding_shooting_guards = Column(Integer, default=0)
    guarding_small_forwards = Column(Integer, default=0)
    guarding_power_forwards = Column(Integer, default=0)
    guarding_centers = Column(Integer, default=0)
    
    # Defensive Actions
    deflections_offensive = Column(Integer, default=0)
    deflections_passing = Column(Integer, default=0)
    deflections_dribbling = Column(Integer, default=0)
    charges_drawn = Column(Integer, default=0)
    technical_fouls_drawn = Column(Integer, default=0)
    
    # Help Defense
    help_defense_assists = Column(Integer, default=0)
    help_defense_rotations = Column(Integer, default=0)
    secondary_defensive_actions = Column(Integer, default=0)
    
    # Rim Protection
    rim_protection_possessions = Column(Integer, default=0)
    rim_protection_fg_allowed = Column(Numeric(5, 3), default=0.000)
    paint_touches_forced = Column(Integer, default=0)
    
    # Defensive Impact Metrics
    defensive_rating = Column(Numeric(5, 1), default=0.0)
    defensive_impact_rating = Column(Numeric(6, 2), default=0.00)
    opponent_usage_rate_when_defending = Column(Numeric(5, 3), default=0.000)
    defensive_win_shares = Column(Numeric(4, 2), default=0.00)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="defensive_impact")
    game = relationship("Game", back_populates="defensive_impact_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_defensive_impact_player", "player_id"),
        Index("idx_defensive_impact_game", "game_id"),
        Index("idx_defensive_impact_season", "season"),
        Index("idx_defensive_impact_rating", "defensive_rating"),
        Index("idx_defensive_impact_impact", "defensive_impact_rating"),
        CheckConstraint("steals >= 0", name="check_positive_steals"),
        CheckConstraint("blocks >= 0", name="check_positive_blocks"),
        CheckConstraint("opponent_fg_percentage_allowed >= 0 AND opponent_fg_percentage_allowed <= 1", 
                       name="check_opponent_fg_percentage_range"),
    )


class ConsistencyScore(Base):
    """Tracks player consistency metrics across games."""
    __tablename__ = "consistency_scores"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Consistency Metrics
    overall_consistency_score = Column(Numeric(4, 2), default=0.00)  # 0-100 scale
    points_consistency = Column(Numeric(4, 2), default=0.00)
    shooting_consistency = Column(Numeric(4, 2), default=0.00)
    rebounding_consistency = Column(Numeric(4, 2), default=0.00)
    assist_consistency = Column(Numeric(4, 2), default=0.00)
    
    # Performance Variance
    points_standard_deviation = Column(Numeric(4, 2), default=0.00)
    efficiency_standard_deviation = Column(Numeric(4, 2), default=0.00)
    plus_minus_standard_deviation = Column(Numeric(4, 2), default=0.00)
    
    # Rolling Averages
    last_3_game_average = Column(Numeric(5, 2), default=0.00)
    last_5_game_average = Column(Numeric(5, 2), default=0.00)
    last_10_game_average = Column(Numeric(5, 2), default=0.00)
    
    # Performance Ranges
    points_range = Column(Numeric(4, 2), default=0.00)  # Max - Min
    efficiency_range = Column(Numeric(4, 2), default=0.00)
    
    # Streak Metrics
    consecutive_games_above_avg = Column(Integer, default=0)
    longest_hot_streak = Column(Integer, default=0)
    longest_cold_streak = Column(Integer, default=0)
    current_streak_type = Column(String(10))  # 'hot', 'cold', 'neutral'
    
    # Situational Consistency
    home_consistency_score = Column(Numeric(4, 2), default=0.00)
    away_consistency_score = Column(Numeric(4, 2), default=0.00)
    vs_opponents_above_500 = Column(Numeric(4, 2), default=0.00)
    vs_opponents_below_500 = Column(Numeric(4, 2), default=0.00)
    
    # Advanced Consistency Metrics
    coefficient_of_variation = Column(Numeric(5, 3), default=0.000)
    performance_trend = Column(String(20))  # 'improving', 'declining', 'stable'
    reliability_rating = Column(Numeric(4, 1), default=0.0)  # 0-10 scale
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="consistency_scores")
    game = relationship("Game", back_populates="consistency_scores_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_consistency_scores_player", "player_id"),
        Index("idx_consistency_scores_game", "game_id"),
        Index("idx_consistency_scores_season", "season"),
        Index("idx_consistency_scores_overall", "overall_consistency_score"),
        Index("idx_consistency_scores_reliability", "reliability_rating"),
        Index("idx_consistency_scores_trend", "performance_trend"),
        CheckConstraint("overall_consistency_score >= 0 AND overall_consistency_score <= 100", 
                       name="check_consistency_score_range"),
        CheckConstraint("reliability_rating >= 0 AND reliability_rating <= 10", 
                       name="check_reliability_rating_range"),
        CheckConstraint("current_streak_type IN ('hot', 'cold', 'neutral', NULL)", 
                       name="check_valid_streak_type"),
        CheckConstraint("performance_trend IN ('improving', 'declining', 'stable', NULL)", 
                       name="check_valid_trend"),
    )


class ClutchPerformance(Base):
    """Tracks clutch time performance (5-point games in final 5 minutes)."""
    __tablename__ = "clutch_performance"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(Date, nullable=False)
    
    # Clutch Time Definition
    clutch_minutes_played = Column(Numeric(4, 1), default=0.0)
    clutch_possessions = Column(Integer, default=0)
    clutch_games_played = Column(Integer, default=0)
    
    # Clutch Scoring
    clutch_points = Column(Integer, default=0)
    clutch_field_goals_made = Column(Integer, default=0)
    clutch_field_goals_attempted = Column(Integer, default=0)
    clutch_three_points_made = Column(Integer, default=0)
    clutch_three_points_attempted = Column(Integer, default=0)
    clutch_free_throws_made = Column(Integer, default=0)
    clutch_free_throws_attempted = Column(Integer, default=0)
    
    # Clutch Shooting Performance
    clutch_fg_percentage = Column(Numeric(5, 3), default=0.000)
    clutch_3p_percentage = Column(Numeric(5, 3), default=0.000)
    clutch_ft_percentage = Column(Numeric(5, 3), default=0.000)
    clutch_effective_fg_percentage = Column(Numeric(5, 3), default=0.000)
    
    # Clutch Other Stats
    clutch_rebounds = Column(Integer, default=0)
    clutch_offensive_rebounds = Column(Integer, default=0)
    clutch_defensive_rebounds = Column(Integer, default=0)
    clutch_assists = Column(Integer, default=0)
    clutch_steals = Column(Integer, default=0)
    clutch_blocks = Column(Integer, default=0)
    clutch_turnovers = Column(Integer, default=0)
    clutch_plus_minus = Column(Integer, default=0)
    
    # Clutch Situations
    clutch_5_point_games = Column(Integer, default=0)
    clutch_3_point_games = Column(Integer, default=0)
    clutch_leading_in_fourth = Column(Integer, default=0)
    clutch_trailing_in_fourth = Column(Integer, default=0)
    clutch_tied_in_fourth = Column(Integer, default=0)
    
    # Clutch Performance Rating
    clutch_per = Column(Numeric(6, 2), default=0.00)  # Clutch Player Efficiency Rating
    clutch_rating = Column(Numeric(4, 1), default=0.0)  # 0-10 scale
    clutch_impact_score = Column(Numeric(6, 2), default=0.00)
    clutch_win_probability_added = Column(Numeric(6, 3), default=0.000)
    
    # Advanced Clutch Metrics
    clutch_usage_rate = Column(Numeric(5, 3), default=0.000)
    clutch_true_shooting = Column(Numeric(5, 3), default=0.000)
    clutch_offensive_rating = Column(Numeric(5, 1), default=0.0)
    clutch_defensive_rating = Column(Numeric(5, 1), default=0.0)
    
    # Game Context
    team_score_in_clutch = Column(Integer, default=0)
    opponent_score_in_clutch = Column(Integer, default=0)
    clutch_game_result = Column(String(10))  # 'win', 'loss'
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="clutch_performance")
    game = relationship("Game", back_populates="clutch_performance_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_clutch_performance_player", "player_id"),
        Index("idx_clutch_performance_game", "game_id"),
        Index("idx_clutch_performance_season", "season"),
        Index("idx_clutch_performance_rating", "clutch_rating"),
        Index("idx_clutch_performance_impact", "clutch_impact_score"),
        Index("idx_clutch_performance_result", "clutch_game_result"),
        CheckConstraint("clutch_rating >= 0 AND clutch_rating <= 10", 
                       name="check_clutch_rating_range"),
        CheckConstraint("clutch_fg_percentage >= 0 AND clutch_fg_percentage <= 1", 
                       name="check_clutch_fg_percentage_range"),
        CheckConstraint("clutch_game_result IN ('win', 'loss', NULL)", 
                       name="check_valid_clutch_result"),
    )


class MatchupSpecificStats(Base):
    """Tracks player performance vs specific opponents."""
    __tablename__ = "matchup_specific_stats"
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    opponent_team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    season = Column(Integer, nullable=False, index=True)
    
    # Matchup Context
    games_played_vs_opponent = Column(Integer, default=0, nullable=False)
    total_minutes_vs_opponent = Column(Numeric(6, 2), default=0.00)
    
    # Scoring vs Opponent
    points_vs_opponent = Column(Integer, default=0)
    field_goals_made_vs_opponent = Column(Integer, default=0)
    field_goals_attempted_vs_opponent = Column(Integer, default=0)
    three_points_made_vs_opponent = Column(Integer, default=0)
    three_points_attempted_vs_opponent = Column(Integer, default=0)
    free_throws_made_vs_opponent = Column(Integer, default=0)
    free_throws_attempted_vs_opponent = Column(Integer, default=0)
    
    # Shooting Performance vs Opponent
    fg_percentage_vs_opponent = Column(Numeric(5, 3), default=0.000)
    three_p_percentage_vs_opponent = Column(Numeric(5, 3), default=0.000)
    ft_percentage_vs_opponent = Column(Numeric(5, 3), default=0.000)
    true_shooting_vs_opponent = Column(Numeric(5, 3), default=0.000)
    
    # Other Stats vs Opponent
    rebounds_vs_opponent = Column(Integer, default=0)
    assists_vs_opponent = Column(Integer, default=0)
    steals_vs_opponent = Column(Integer, default=0)
    blocks_vs_opponent = Column(Integer, default=0)
    turnovers_vs_opponent = Column(Integer, default=0)
    plus_minus_vs_opponent = Column(Integer, default=0)
    
    # Matchup Ratings
    matchup_rating = Column(Numeric(4, 2), default=0.00)  # 0-100 scale
    matchup_efficiency = Column(Numeric(5, 3), default=0.000)
    matchup_impact = Column(Numeric(6, 2), default=0.00)
    
    # Historical Performance
    career_avg_vs_opponent = Column(Numeric(5, 2), default=0.00)
    last_3_games_vs_opponent_avg = Column(Numeric(5, 2), default=0.00)
    best_performance_vs_opponent = Column(Numeric(6, 2), default=0.00)
    worst_performance_vs_opponent = Column(Numeric(6, 2), default=0.00)
    
    # Trend Analysis
    performance_trend_vs_opponent = Column(String(20))  # 'improving', 'declining', 'stable'
    recent_form_vs_opponent = Column(Numeric(4, 2), default=0.00)
    
    # Advanced Matchup Metrics
    matchup_specific_per = Column(Numeric(6, 2), default=0.00)
    matchup_offensive_rating = Column(Numeric(5, 1), default=0.0)
    matchup_defensive_rating = Column(Numeric(5, 1), default=0.0)
    matchup_usage_rate = Column(Numeric(5, 3), default=0.000)
    
    # Home/Away Splits vs Opponent
    home_games_vs_opponent = Column(Integer, default=0)
    home_avg_vs_opponent = Column(Numeric(5, 2), default=0.00)
    away_games_vs_opponent = Column(Integer, default=0)
    away_avg_vs_opponent = Column(Numeric(5, 2), default=0.00)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="matchup_specific_stats")
    opponent_team = relationship("Team", foreign_keys=[opponent_team_id], 
                                back_populates="matchup_stats_as_opponent")
    
    # Indexes
    __table_args__ = (
        Index("idx_matchup_specific_player", "player_id"),
        Index("idx_matchup_specific_opponent", "opponent_team_id"),
        Index("idx_matchup_specific_season", "season"),
        Index("idx_matchup_specific_rating", "matchup_rating"),
        Index("idx_matchup_specific_efficiency", "matchup_efficiency"),
        Index("idx_matchup_specific_composite", "player_id", "opponent_team_id", "season", unique=True),
        CheckConstraint("games_played_vs_opponent >= 0", name="check_positive_games_vs_opponent"),
        CheckConstraint("matchup_rating >= 0 AND matchup_rating <= 100", 
                       name="check_matchup_rating_range"),
        CheckConstraint("fg_percentage_vs_opponent >= 0 AND fg_percentage_vs_opponent <= 1", 
                       name="check_fg_percentage_vs_opponent_range"),
        CheckConstraint("performance_trend_vs_opponent IN ('improving', 'declining', 'stable', NULL)", 
                       name="check_valid_matchup_trend"),
    )
