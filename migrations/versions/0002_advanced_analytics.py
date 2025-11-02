"""Add advanced analytics tables

Revision ID: 0002_advanced_analytics
Revises: 0001_initial_schema
Create Date: 2025-10-31 19:40:59.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import text

# revision identifiers
revision = '0002_advanced_analytics'
down_revision = '0001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create 8 advanced analytics tables with proper indexes and constraints."""
    
    # Create partitioned table structure for large datasets
    # Each table will be partitioned by season for optimal performance
    
    # =============================================================================
    # TABLE 1: POTENTIAL_ASSISTS
    # =============================================================================
    op.create_table('potential_assists',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Potential Assist Details
        sa.Column('total_potential_assists', sa.Integer(), default=0, nullable=False),
        sa.Column('potential_assist_passes', sa.Integer(), default=0, nullable=False),
        sa.Column('secondary_potential_assists', sa.Integer(), default=0, nullable=False),
        
        # Conversion Metrics
        sa.Column('pass_to_shot_conversion_rate', sa.Numeric(5, 3), default=0.000),
        sa.Column('potential_assist_value', sa.Numeric(6, 2), default=0.00),
        
        # Contextual Metrics
        sa.Column('potential_assists_in_paint', sa.Integer(), default=0),
        sa.Column('potential_assists_from_three', sa.Integer(), default=0),
        sa.Column('potential_assists_in_clutch', sa.Integer(), default=0),
        
        # Generated Metrics
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("total_potential_assists >= 0", name="check_positive_potential_assists"),
        sa.CheckConstraint("potential_assist_passes >= 0", name="check_positive_potential_passes"),
    )
    
    # Create partition for potential_assists
    op.execute("""
        CREATE TABLE potential_assists_partition PARTITION OF potential_assists
        FOR VALUES FROM (2020) TO (MAXVALUE)
    """)
    
    op.create_index('ix_potential_assists_player', 'potential_assists', ['player_id'])
    op.create_index('ix_potential_assists_game', 'potential_assists', ['game_id'])
    op.create_index('ix_potential_assists_season', 'potential_assists', ['season'])
    op.create_index('ix_potential_assists_date', 'potential_assists', ['game_date'])
    op.create_index('ix_potential_assists_conversion_rate', 'potential_assists', ['pass_to_shot_conversion_rate'])
    
    # =============================================================================
    # TABLE 2: HOCKEY_ASSISTS
    # =============================================================================
    op.create_table('hockey_assists',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Hockey Assist Details
        sa.Column('total_hockey_assists', sa.Integer(), default=0, nullable=False),
        sa.Column('primary_hockey_assists', sa.Integer(), default=0, nullable=False),
        sa.Column('secondary_hockey_assists', sa.Integer(), default=0, nullable=False),
        
        # Situational Context
        sa.Column('hockey_assists_leading_to_three', sa.Integer(), default=0),
        sa.Column('hockey_assists_leading_to_midrange', sa.Integer(), default=0),
        sa.Column('hockey_assists_leading_to_paint', sa.Integer(), default=0),
        sa.Column('hockey_assists_in_transition', sa.Integer(), default=0),
        
        # Value Metrics
        sa.Column('hockey_assist_points_created', sa.Numeric(6, 2), default=0.00),
        sa.Column('hockey_assist_efficiency', sa.Numeric(5, 3), default=0.000),
        
        # Advanced Context
        sa.Column('time_since_hockey_assist_seconds', sa.Numeric(8, 2), default=0.00),
        sa.Column('hockey_assists_within_3_seconds', sa.Integer(), default=0),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("total_hockey_assists >= 0", name="check_positive_hockey_assists"),
        sa.CheckConstraint("hockey_assist_efficiency >= 0 AND hockey_assist_efficiency <= 1", 
                          name="check_hockey_assist_efficiency_range"),
    )
    
    op.create_index('ix_hockey_assists_player', 'hockey_assists', ['player_id'])
    op.create_index('ix_hockey_assists_game', 'hockey_assists', ['game_id'])
    op.create_index('ix_hockey_assists_season', 'hockey_assists', ['season'])
    op.create_index('ix_hockey_assists_date', 'hockey_assists', ['game_date'])
    op.create_index('ix_hockey_assists_efficiency', 'hockey_assists', ['hockey_assist_efficiency'])
    
    # =============================================================================
    # TABLE 3: PLAY_TYPE_EFFICIENCY
    # =============================================================================
    op.create_table('play_type_efficiency',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Play Type Categories
        sa.Column('play_type', sa.String(50), nullable=False),
        
        # Volume Metrics
        sa.Column('plays_run', sa.Integer(), default=0, nullable=False),
        sa.Column('plays_terminated_by_player', sa.Integer(), default=0, nullable=False),
        
        # Efficiency Metrics
        sa.Column('points_per_play', sa.Numeric(4, 2), default=0.00),
        sa.Column('field_goals_made', sa.Integer(), default=0),
        sa.Column('field_goals_attempted', sa.Integer(), default=0),
        sa.Column('field_goal_percentage', sa.Numeric(5, 3), default=0.000),
        
        # Specific Play Type Metrics
        # Isolation
        sa.Column('iso_possessions', sa.Integer(), default=0),
        sa.Column('iso_points', sa.Integer(), default=0),
        sa.Column('iso_fg_made', sa.Integer(), default=0),
        sa.Column('iso_fg_attempted', sa.Integer(), default=0),
        sa.Column('iso_turnovers', sa.Integer(), default=0),
        
        # Pick and Roll
        sa.Column('pnr_possessions', sa.Integer(), default=0),
        sa.Column('pnr_points', sa.Integer(), default=0),
        sa.Column('pnr_roll_man_points', sa.Integer(), default=0),
        sa.Column('pnr_ball_handler_points', sa.Integer(), default=0),
        sa.Column('pnr_turnovers', sa.Integer(), default=0),
        
        # Transition
        sa.Column('transition_possessions', sa.Integer(), default=0),
        sa.Column('transition_points', sa.Integer(), default=0),
        sa.Column('transition_efficiency', sa.Numeric(5, 3), default=0.000),
        
        # Post Up
        sa.Column('post_up_possessions', sa.Integer(), default=0),
        sa.Column('post_up_points', sa.Integer(), default=0),
        sa.Column('post_up_fg_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('post_up_turnovers', sa.Integer(), default=0),
        
        # Offense Through Screens
        sa.Column('screen_assists', sa.Integer(), default=0),
        sa.Column('screen_points', sa.Integer(), default=0),
        sa.Column('off_screen_points', sa.Integer(), default=0),
        
        # Cuts
        sa.Column('cut_possessions', sa.Integer(), default=0),
        sa.Column('cut_points', sa.Integer(), default=0),
        sa.Column('cut_fg_percentage', sa.Numeric(5, 3), default=0.000),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("plays_run >= 0", name="check_positive_plays_run"),
        sa.CheckConstraint("play_type IN ('isolation', 'pick_and_roll', 'pick_and_pop', 'transition', "
                          "'post_up', 'offense_through_screens', 'cuts', 'hand_off', 'spot_up', "
                          "'offensive_rebound', 'miscellaneous')", name="check_valid_play_type"),
    )
    
    op.create_index('ix_play_type_efficiency_player', 'play_type_efficiency', ['player_id'])
    op.create_index('ix_play_type_efficiency_game', 'play_type_efficiency', ['game_id'])
    op.create_index('ix_play_type_efficiency_season', 'play_type_efficiency', ['season'])
    op.create_index('ix_play_type_efficiency_type', 'play_type_efficiency', ['play_type'])
    op.create_index('ix_play_type_efficiency_points_per_play', 'play_type_efficiency', ['points_per_play'])
    
    # =============================================================================
    # TABLE 4: SHOT_QUALITY_METRICS
    # =============================================================================
    op.create_table('shot_quality_metrics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Shot Quality Scoring
        sa.Column('shot_quality_score', sa.Numeric(4, 2), default=0.00),
        sa.Column('expected_shot_value', sa.Numeric(4, 2), default=0.00),
        
        # Shot Quality by Location
        sa.Column('very_tight_shots', sa.Integer(), default=0),
        sa.Column('tight_shots', sa.Integer(), default=0),
        sa.Column('open_shots', sa.Integer(), default=0),
        sa.Column('wide_open_shots', sa.Integer(), default=0),
        
        # Shot Quality by Zone
        sa.Column('rim_quality_shots', sa.Integer(), default=0),
        sa.Column('paint_quality_shots', sa.Integer(), default=0),
        sa.Column('midrange_quality_shots', sa.Integer(), default=0),
        sa.Column('three_point_quality_shots', sa.Integer(), default=0),
        
        # Shot Difficulty Metrics
        sa.Column('contested_shots', sa.Integer(), default=0),
        sa.Column('uncontested_shots', sa.Integer(), default=0),
        sa.Column('shot_attempts_within_2_seconds', sa.Integer(), default=0),
        sa.Column('shot_attempts_after_6_seconds', sa.Integer(), default=0),
        
        # Shot Creation Context
        sa.Column('shot_assisted_rate', sa.Numeric(5, 3), default=0.000),
        sa.Column('catch_and_shoot_attempts', sa.Integer(), default=0),
        sa.Column('pull_up_attempts', sa.Integer(), default=0),
        
        # Shot Quality Performance
        sa.Column('very_tight_fg_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('tight_fg_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('open_fg_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('wide_open_fg_percentage', sa.Numeric(5, 3), default=0.000),
        
        # Advanced Shot Metrics
        sa.Column('shot_quality_rating', sa.Numeric(4, 1), default=0.0),
        sa.Column('shot_value_above_replacement', sa.Numeric(6, 2), default=0.00),
        sa.Column('shot_difficulty_index', sa.Numeric(4, 2), default=0.00),
        
        # Shot Selection Quality
        sa.Column('good_shot_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('excellent_shot_percentage', sa.Numeric(5, 3), default=0.000),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("shot_quality_score >= 0 AND shot_quality_score <= 2", 
                          name="check_shot_quality_score_range"),
        sa.CheckConstraint("shot_quality_rating >= 0 AND shot_quality_rating <= 10", 
                          name="check_shot_quality_rating_range"),
    )
    
    op.create_index('ix_shot_quality_player', 'shot_quality_metrics', ['player_id'])
    op.create_index('ix_shot_quality_game', 'shot_quality_metrics', ['game_id'])
    op.create_index('ix_shot_quality_season', 'shot_quality_metrics', ['season'])
    op.create_index('ix_shot_quality_score', 'shot_quality_metrics', ['shot_quality_score'])
    op.create_index('ix_shot_quality_rating', 'shot_quality_metrics', ['shot_quality_rating'])
    
    # =============================================================================
    # TABLE 5: DEFENSIVE_IMPACT
    # =============================================================================
    op.create_table('defensive_impact',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Traditional Defense
        sa.Column('steals', sa.Integer(), default=0),
        sa.Column('blocks', sa.Integer(), default=0),
        sa.Column('deflections', sa.Integer(), default=0),
        sa.Column('loose_balls_recovered', sa.Integer(), default=0),
        
        # Advanced Defensive Metrics
        sa.Column('defensive_rebounds', sa.Integer(), default=0),
        sa.Column('contested_shots', sa.Integer(), default=0),
        sa.Column('shots_forced_to_miss', sa.Integer(), default=0),
        
        # Individual Defense
        sa.Column('primary_defender_possessions', sa.Integer(), default=0),
        sa.Column('opponent_points_allowed', sa.Integer(), default=0),
        sa.Column('opponent_field_goals_allowed', sa.Integer(), default=0),
        sa.Column('opponent_field_goals_attempted', sa.Integer(), default=0),
        sa.Column('opponent_fg_percentage_allowed', sa.Numeric(5, 3), default=0.000),
        
        # Defense by Position
        sa.Column('guarding_point_guards', sa.Integer(), default=0),
        sa.Column('guarding_shooting_guards', sa.Integer(), default=0),
        sa.Column('guarding_small_forwards', sa.Integer(), default=0),
        sa.Column('guarding_power_forwards', sa.Integer(), default=0),
        sa.Column('guarding_centers', sa.Integer(), default=0),
        
        # Defensive Actions
        sa.Column('deflections_offensive', sa.Integer(), default=0),
        sa.Column('deflections_passing', sa.Integer(), default=0),
        sa.Column('deflections_dribbling', sa.Integer(), default=0),
        sa.Column('charges_drawn', sa.Integer(), default=0),
        sa.Column('technical_fouls_drawn', sa.Integer(), default=0),
        
        # Help Defense
        sa.Column('help_defense_assists', sa.Integer(), default=0),
        sa.Column('help_defense_rotations', sa.Integer(), default=0),
        sa.Column('secondary_defensive_actions', sa.Integer(), default=0),
        
        # Rim Protection
        sa.Column('rim_protection_possessions', sa.Integer(), default=0),
        sa.Column('rim_protection_fg_allowed', sa.Numeric(5, 3), default=0.000),
        sa.Column('paint_touches_forced', sa.Integer(), default=0),
        
        # Defensive Impact Metrics
        sa.Column('defensive_rating', sa.Numeric(5, 1), default=0.0),
        sa.Column('defensive_impact_rating', sa.Numeric(6, 2), default=0.00),
        sa.Column('opponent_usage_rate_when_defending', sa.Numeric(5, 3), default=0.000),
        sa.Column('defensive_win_shares', sa.Numeric(4, 2), default=0.00),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("steals >= 0", name="check_positive_steals"),
        sa.CheckConstraint("blocks >= 0", name="check_positive_blocks"),
        sa.CheckConstraint("opponent_fg_percentage_allowed >= 0 AND opponent_fg_percentage_allowed <= 1", 
                          name="check_opponent_fg_percentage_range"),
    )
    
    op.create_index('ix_defensive_impact_player', 'defensive_impact', ['player_id'])
    op.create_index('ix_defensive_impact_game', 'defensive_impact', ['game_id'])
    op.create_index('ix_defensive_impact_season', 'defensive_impact', ['season'])
    op.create_index('ix_defensive_impact_rating', 'defensive_impact', ['defensive_rating'])
    op.create_index('ix_defensive_impact_impact', 'defensive_impact', ['defensive_impact_rating'])
    
    # =============================================================================
    # TABLE 6: CONSISTENCY_SCORES
    # =============================================================================
    op.create_table('consistency_scores',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Consistency Metrics
        sa.Column('overall_consistency_score', sa.Numeric(4, 2), default=0.00),
        sa.Column('points_consistency', sa.Numeric(4, 2), default=0.00),
        sa.Column('shooting_consistency', sa.Numeric(4, 2), default=0.00),
        sa.Column('rebounding_consistency', sa.Numeric(4, 2), default=0.00),
        sa.Column('assist_consistency', sa.Numeric(4, 2), default=0.00),
        
        # Performance Variance
        sa.Column('points_standard_deviation', sa.Numeric(4, 2), default=0.00),
        sa.Column('efficiency_standard_deviation', sa.Numeric(4, 2), default=0.00),
        sa.Column('plus_minus_standard_deviation', sa.Numeric(4, 2), default=0.00),
        
        # Rolling Averages
        sa.Column('last_3_game_average', sa.Numeric(5, 2), default=0.00),
        sa.Column('last_5_game_average', sa.Numeric(5, 2), default=0.00),
        sa.Column('last_10_game_average', sa.Numeric(5, 2), default=0.00),
        
        # Performance Ranges
        sa.Column('points_range', sa.Numeric(4, 2), default=0.00),
        sa.Column('efficiency_range', sa.Numeric(4, 2), default=0.00),
        
        # Streak Metrics
        sa.Column('consecutive_games_above_avg', sa.Integer(), default=0),
        sa.Column('longest_hot_streak', sa.Integer(), default=0),
        sa.Column('longest_cold_streak', sa.Integer(), default=0),
        sa.Column('current_streak_type', sa.String(10)),
        
        # Situational Consistency
        sa.Column('home_consistency_score', sa.Numeric(4, 2), default=0.00),
        sa.Column('away_consistency_score', sa.Numeric(4, 2), default=0.00),
        sa.Column('vs_opponents_above_500', sa.Numeric(4, 2), default=0.00),
        sa.Column('vs_opponents_below_500', sa.Numeric(4, 2), default=0.00),
        
        # Advanced Consistency Metrics
        sa.Column('coefficient_of_variation', sa.Numeric(5, 3), default=0.000),
        sa.Column('performance_trend', sa.String(20)),
        sa.Column('reliability_rating', sa.Numeric(4, 1), default=0.0),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("overall_consistency_score >= 0 AND overall_consistency_score <= 100", 
                          name="check_consistency_score_range"),
        sa.CheckConstraint("reliability_rating >= 0 AND reliability_rating <= 10", 
                          name="check_reliability_rating_range"),
        sa.CheckConstraint("current_streak_type IN ('hot', 'cold', 'neutral', NULL)", 
                          name="check_valid_streak_type"),
        sa.CheckConstraint("performance_trend IN ('improving', 'declining', 'stable', NULL)", 
                          name="check_valid_trend"),
    )
    
    op.create_index('ix_consistency_scores_player', 'consistency_scores', ['player_id'])
    op.create_index('ix_consistency_scores_game', 'consistency_scores', ['game_id'])
    op.create_index('ix_consistency_scores_season', 'consistency_scores', ['season'])
    op.create_index('ix_consistency_scores_overall', 'consistency_scores', ['overall_consistency_score'])
    op.create_index('ix_consistency_scores_reliability', 'consistency_scores', ['reliability_rating'])
    op.create_index('ix_consistency_scores_trend', 'consistency_scores', ['performance_trend'])
    
    # =============================================================================
    # TABLE 7: CLUTCH_PERFORMANCE
    # =============================================================================
    op.create_table('clutch_performance',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        sa.Column('game_date', sa.Date(), nullable=False),
        
        # Clutch Time Definition
        sa.Column('clutch_minutes_played', sa.Numeric(4, 1), default=0.0),
        sa.Column('clutch_possessions', sa.Integer(), default=0),
        sa.Column('clutch_games_played', sa.Integer(), default=0),
        
        # Clutch Scoring
        sa.Column('clutch_points', sa.Integer(), default=0),
        sa.Column('clutch_field_goals_made', sa.Integer(), default=0),
        sa.Column('clutch_field_goals_attempted', sa.Integer(), default=0),
        sa.Column('clutch_three_points_made', sa.Integer(), default=0),
        sa.Column('clutch_three_points_attempted', sa.Integer(), default=0),
        sa.Column('clutch_free_throws_made', sa.Integer(), default=0),
        sa.Column('clutch_free_throws_attempted', sa.Integer(), default=0),
        
        # Clutch Shooting Performance
        sa.Column('clutch_fg_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('clutch_3p_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('clutch_ft_percentage', sa.Numeric(5, 3), default=0.000),
        sa.Column('clutch_effective_fg_percentage', sa.Numeric(5, 3), default=0.000),
        
        # Clutch Other Stats
        sa.Column('clutch_rebounds', sa.Integer(), default=0),
        sa.Column('clutch_offensive_rebounds', sa.Integer(), default=0),
        sa.Column('clutch_defensive_rebounds', sa.Integer(), default=0),
        sa.Column('clutch_assists', sa.Integer(), default=0),
        sa.Column('clutch_steals', sa.Integer(), default=0),
        sa.Column('clutch_blocks', sa.Integer(), default=0),
        sa.Column('clutch_turnovers', sa.Integer(), default=0),
        sa.Column('clutch_plus_minus', sa.Integer(), default=0),
        
        # Clutch Situations
        sa.Column('clutch_5_point_games', sa.Integer(), default=0),
        sa.Column('clutch_3_point_games', sa.Integer(), default=0),
        sa.Column('clutch_leading_in_fourth', sa.Integer(), default=0),
        sa.Column('clutch_trailing_in_fourth', sa.Integer(), default=0),
        sa.Column('clutch_tied_in_fourth', sa.Integer(), default=0),
        
        # Clutch Performance Rating
        sa.Column('clutch_per', sa.Numeric(6, 2), default=0.00),
        sa.Column('clutch_rating', sa.Numeric(4, 1), default=0.0),
        sa.Column('clutch_impact_score', sa.Numeric(6, 2), default=0.00),
        sa.Column('clutch_win_probability_added', sa.Numeric(6, 3), default=0.000),
        
        # Advanced Clutch Metrics
        sa.Column('clutch_usage_rate', sa.Numeric(5, 3), default=0.000),
        sa.Column('clutch_true_shooting', sa.Numeric(5, 3), default=0.000),
        sa.Column('clutch_offensive_rating', sa.Numeric(5, 1), default=0.0),
        sa.Column('clutch_defensive_rating', sa.Numeric(5, 1), default=0.0),
        
        # Game Context
        sa.Column('team_score_in_clutch', sa.Integer(), default=0),
        sa.Column('opponent_score_in_clutch', sa.Integer(), default=0),
        sa.Column('clutch_game_result', sa.String(10)),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("clutch_rating >= 0 AND clutch_rating <= 10", 
                          name="check_clutch_rating_range"),
        sa.CheckConstraint("clutch_fg_percentage >= 0 AND clutch_fg_percentage <= 1", 
                          name="check_clutch_fg_percentage_range"),
        sa.CheckConstraint("clutch_game_result IN ('win', 'loss', NULL)", 
                          name="check_valid_clutch_result"),
    )
    
    op.create_index('ix_clutch_performance_player', 'clutch_performance', ['player_id'])
    op.create_index('ix_clutch_performance_game', 'clutch_performance', ['game_id'])
    op.create_index('ix_clutch_performance_season', 'clutch_performance', ['season'])
    op.create_index('ix_clutch_performance_rating', 'clutch_performance', ['clutch_rating'])
    op.create_index('ix_clutch_performance_impact', 'clutch_performance', ['clutch_impact_score'])
    op.create_index('ix_clutch_performance_result', 'clutch_performance', ['clutch_game_result'])
    
    # =============================================================================
    # TABLE 8: MATCHUP_SPECIFIC_STATS
    # =============================================================================
    op.create_table('matchup_specific_stats',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('opponent_team_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.Integer(), nullable=False, index=True),
        
        # Matchup Context
        sa.Column('games_played_vs_opponent', sa.Integer(), default=0, nullable=False),
        sa.Column('total_minutes_vs_opponent', sa.Numeric(6, 2), default=0.00),
        
        # Scoring vs Opponent
        sa.Column('points_vs_opponent', sa.Integer(), default=0),
        sa.Column('field_goals_made_vs_opponent', sa.Integer(), default=0),
        sa.Column('field_goals_attempted_vs_opponent', sa.Integer(), default=0),
        sa.Column('three_points_made_vs_opponent', sa.Integer(), default=0),
        sa.Column('three_points_attempted_vs_opponent', sa.Integer(), default=0),
        sa.Column('free_throws_made_vs_opponent', sa.Integer(), default=0),
        sa.Column('free_throws_attempted_vs_opponent', sa.Integer(), default=0),
        
        # Shooting Performance vs Opponent
        sa.Column('fg_percentage_vs_opponent', sa.Numeric(5, 3), default=0.000),
        sa.Column('three_p_percentage_vs_opponent', sa.Numeric(5, 3), default=0.000),
        sa.Column('ft_percentage_vs_opponent', sa.Numeric(5, 3), default=0.000),
        sa.Column('true_shooting_vs_opponent', sa.Numeric(5, 3), default=0.000),
        
        # Other Stats vs Opponent
        sa.Column('rebounds_vs_opponent', sa.Integer(), default=0),
        sa.Column('assists_vs_opponent', sa.Integer(), default=0),
        sa.Column('steals_vs_opponent', sa.Integer(), default=0),
        sa.Column('blocks_vs_opponent', sa.Integer(), default=0),
        sa.Column('turnovers_vs_opponent', sa.Integer(), default=0),
        sa.Column('plus_minus_vs_opponent', sa.Integer(), default=0),
        
        # Matchup Ratings
        sa.Column('matchup_rating', sa.Numeric(4, 2), default=0.00),
        sa.Column('matchup_efficiency', sa.Numeric(5, 3), default=0.000),
        sa.Column('matchup_impact', sa.Numeric(6, 2), default=0.00),
        
        # Historical Performance
        sa.Column('career_avg_vs_opponent', sa.Numeric(5, 2), default=0.00),
        sa.Column('last_3_games_vs_opponent_avg', sa.Numeric(5, 2), default=0.00),
        sa.Column('best_performance_vs_opponent', sa.Numeric(6, 2), default=0.00),
        sa.Column('worst_performance_vs_opponent', sa.Numeric(6, 2), default=0.00),
        
        # Trend Analysis
        sa.Column('performance_trend_vs_opponent', sa.String(20)),
        sa.Column('recent_form_vs_opponent', sa.Numeric(4, 2), default=0.00),
        
        # Advanced Matchup Metrics
        sa.Column('matchup_specific_per', sa.Numeric(6, 2), default=0.00),
        sa.Column('matchup_offensive_rating', sa.Numeric(5, 1), default=0.0),
        sa.Column('matchup_defensive_rating', sa.Numeric(5, 1), default=0.0),
        sa.Column('matchup_usage_rate', sa.Numeric(5, 3), default=0.000),
        
        # Home/Away Splits vs Opponent
        sa.Column('home_games_vs_opponent', sa.Integer(), default=0),
        sa.Column('home_avg_vs_opponent', sa.Numeric(5, 2), default=0.00),
        sa.Column('away_games_vs_opponent', sa.Integer(), default=0),
        sa.Column('away_avg_vs_opponent', sa.Numeric(5, 2), default=0.00),
        
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['opponent_team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('player_id', 'opponent_team_id', 'season', name='uq_matchup_specific_composite'),
        sa.CheckConstraint("games_played_vs_opponent >= 0", name="check_positive_games_vs_opponent"),
        sa.CheckConstraint("matchup_rating >= 0 AND matchup_rating <= 100", 
                          name="check_matchup_rating_range"),
        sa.CheckConstraint("fg_percentage_vs_opponent >= 0 AND fg_percentage_vs_opponent <= 1", 
                          name="check_fg_percentage_vs_opponent_range"),
        sa.CheckConstraint("performance_trend_vs_opponent IN ('improving', 'declining', 'stable', NULL)", 
                          name="check_valid_matchup_trend"),
    )
    
    op.create_index('ix_matchup_specific_player', 'matchup_specific_stats', ['player_id'])
    op.create_index('ix_matchup_specific_opponent', 'matchup_specific_stats', ['opponent_team_id'])
    op.create_index('ix_matchup_specific_season', 'matchup_specific_stats', ['season'])
    op.create_index('ix_matchup_specific_rating', 'matchup_specific_stats', ['matchup_rating'])
    op.create_index('ix_matchup_specific_efficiency', 'matchup_specific_stats', ['matchup_efficiency'])
    
    # =============================================================================
    # CREATE COMPOSITE INDEXES FOR PERFORMANCE
    # =============================================================================
    
    # Multi-column indexes for common query patterns
    op.create_index('ix_potential_assists_composite', 'potential_assists', ['player_id', 'season', 'game_date'])
    op.create_index('ix_hockey_assists_composite', 'hockey_assists', ['player_id', 'season', 'game_date'])
    op.create_index('ix_play_type_composite', 'play_type_efficiency', ['player_id', 'season', 'play_type'])
    op.create_index('ix_shot_quality_composite', 'shot_quality_metrics', ['player_id', 'season', 'shot_quality_rating'])
    op.create_index('ix_defensive_impact_composite', 'defensive_impact', ['player_id', 'season', 'defensive_rating'])
    op.create_index('ix_consistency_composite', 'consistency_scores', ['player_id', 'season', 'overall_consistency_score'])
    op.create_index('ix_clutch_composite', 'clutch_performance', ['player_id', 'season', 'clutch_rating'])
    op.create_index('ix_matchup_composite', 'matchup_specific_stats', ['player_id', 'opponent_team_id', 'season'])
    
    # =============================================================================
    # CREATE VIEWS FOR COMMON ANALYTICS QUERIES
    # =============================================================================
    
    # Advanced player efficiency view
    op.execute("""
        CREATE VIEW advanced_player_efficiency AS
        SELECT 
            p.id as player_id,
            p.name,
            t.name as team_name,
            ps.season,
            pa.pass_to_shot_conversion_rate,
            ha.hockey_assist_efficiency,
            pte.points_per_play as play_type_efficiency,
            sqm.shot_quality_rating,
            di.defensive_impact_rating,
            cs.reliability_rating,
            cp.clutch_rating,
            mss.matchup_rating as avg_matchup_rating,
            ROUND((pa.pass_to_shot_conversion_rate + ha.hockey_assist_efficiency + 
                   pte.points_per_play + sqm.shot_quality_rating + 
                   di.defensive_impact_rating + cs.reliability_rating + 
                   cp.clutch_rating + mss.matchup_rating) / 8, 2) as overall_advanced_rating
        FROM players p
        LEFT JOIN teams t ON p.team_id = t.id
        LEFT JOIN potential_assists pa ON p.id = pa.player_id
        LEFT JOIN hockey_assists ha ON p.id = ha.player_id
        LEFT JOIN play_type_efficiency pte ON p.id = pte.player_id
        LEFT JOIN shot_quality_metrics sqm ON p.id = sqm.player_id
        LEFT JOIN defensive_impact di ON p.id = di.player_id
        LEFT JOIN consistency_scores cs ON p.id = cs.player_id
        LEFT JOIN clutch_performance cp ON p.id = cp.player_id
        LEFT JOIN matchup_specific_stats mss ON p.id = mss.player_id
        WHERE p.is_active = TRUE
    """)
    
    # =============================================================================
    # CREATE FUNCTIONS FOR DATA AGGREGATION
    # =============================================================================
    
    # Function to update advanced metrics rollups
    op.execute("""
        CREATE OR REPLACE FUNCTION update_player_advanced_metrics(player_uuid INTEGER, season_uuid INTEGER)
        RETURNS VOID AS $$
        BEGIN
            -- Update consistency scores based on recent performance
            UPDATE consistency_scores 
            SET 
                last_3_game_average = (
                    SELECT ROUND(AVG(points), 2) 
                    FROM player_stats 
                    WHERE player_id = player_uuid AND season = season_uuid 
                    ORDER BY game_date DESC 
                    LIMIT 3
                ),
                last_5_game_average = (
                    SELECT ROUND(AVG(points), 2) 
                    FROM player_stats 
                    WHERE player_id = player_uuid AND season = season_uuid 
                    ORDER BY game_date DESC 
                    LIMIT 5
                ),
                overall_consistency_score = (
                    SELECT CASE 
                        WHEN STDDEV(points) = 0 THEN 100
                        ELSE LEAST(100, GREATEST(0, 100 - (STDDEV(points) * 10)))
                    END
                    FROM player_stats 
                    WHERE player_id = player_uuid AND season = season_uuid
                )
            WHERE player_id = player_uuid AND season = season_uuid;
        END;
        $$ LANGUAGE plpgsql;
    """)
    
    # Function to calculate shot quality ratings
    op.execute("""
        CREATE OR REPLACE FUNCTION calculate_shot_quality(player_uuid INTEGER, game_uuid INTEGER)
        RETURNS VOID AS $$
        DECLARE
            shot_quality_calc NUMERIC(4, 2);
            expected_value_calc NUMERIC(4, 2);
        BEGIN
            -- Calculate shot quality based on context and results
            SELECT 
                CASE 
                    WHEN open_shots > wide_open_shots THEN 1.8
                    WHEN tight_shots > 0 THEN 1.2
                    ELSE 0.8
                END INTO shot_quality_calc
            FROM shot_quality_metrics 
            WHERE player_id = player_uuid AND game_id = game_uuid;
            
            -- Update calculated values
            UPDATE shot_quality_metrics 
            SET 
                shot_quality_score = shot_quality_calc,
                expected_shot_value = CASE 
                    WHEN very_tight_shots > 0 THEN 0.8
                    WHEN tight_shots > 0 THEN 1.2
                    WHEN open_shots > 0 THEN 1.5
                    ELSE 1.8
                END,
                shot_quality_rating = CASE 
                    WHEN shot_quality_calc >= 1.5 THEN shot_quality_calc * 5
                    ELSE shot_quality_calc * 3
                END
            WHERE player_id = player_uuid AND game_id = game_uuid;
        END;
        $$ LANGUAGE plpgsql;
    """)
    
    # =============================================================================
    # ADD COMMENTS FOR DOCUMENTATION
    # =============================================================================
    
    # Table comments
    op.execute("COMMENT ON TABLE potential_assists IS 'Tracks potential assists - passes that lead to shot attempts'")
    op.execute("COMMENT ON TABLE hockey_assists IS 'Tracks hockey assists - the pass before the assist'")
    op.execute("COMMENT ON TABLE play_type_efficiency IS 'Tracks efficiency by play type - isolation, pick-and-roll, etc.'")
    op.execute("COMMENT ON TABLE shot_quality_metrics IS 'Tracks shot quality and expected value metrics'")
    op.execute("COMMENT ON TABLE defensive_impact IS 'Tracks defensive impact and metrics'")
    op.execute("COMMENT ON TABLE consistency_scores IS 'Tracks player consistency metrics across games'")
    op.execute("COMMENT ON TABLE clutch_performance IS 'Tracks clutch time performance (5-point games in final 5 minutes)'")
    op.execute("COMMENT ON TABLE matchup_specific_stats IS 'Tracks player performance vs specific opponents'")
    
    # Column comments
    op.execute("COMMENT ON COLUMN potential_assists.pass_to_shot_conversion_rate IS 'Percentage of potential assists that result in shot attempts'")
    op.execute("COMMENT ON COLUMN hockey_assists.hockey_assist_efficiency IS 'Efficiency of hockey assists leading to scoring'")
    op.execute("COMMENT ON COLUMN shot_quality_metrics.shot_quality_score IS '0-2 scale rating of shot quality'")
    op.execute("COMMENT ON COLUMN clutch_performance.clutch_per IS 'Player Efficiency Rating specifically for clutch situations'")
    op.execute("COMMENT ON COLUMN consistency_scores.overall_consistency_score IS '0-100 scale of player consistency across games'")
    op.execute("COMMENT ON COLUMN matchup_specific_stats.matchup_rating IS '0-100 scale of performance vs specific opponent'")


def downgrade() -> None:
    """Drop all advanced analytics tables and associated objects."""
    
    # Drop views
    op.execute("DROP VIEW IF EXISTS advanced_player_efficiency CASCADE")
    
    # Drop functions
    op.execute("DROP FUNCTION IF EXISTS update_player_advanced_metrics(INTEGER, INTEGER) CASCADE")
    op.execute("DROP FUNCTION IF EXISTS calculate_shot_quality(INTEGER, INTEGER) CASCADE")
    
    # Drop indexes in reverse order
    op.execute("DROP INDEX IF EXISTS ix_matchup_composite")
    op.execute("DROP INDEX IF EXISTS ix_clutch_composite")
    op.execute("DROP INDEX IF EXISTS ix_consistency_composite")
    op.execute("DROP INDEX IF EXISTS ix_defensive_impact_composite")
    op.execute("DROP INDEX IF EXISTS ix_shot_quality_composite")
    op.execute("DROP INDEX IF EXISTS ix_play_type_composite")
    op.execute("DROP INDEX IF EXISTS ix_hockey_assists_composite")
    op.execute("DROP INDEX IF EXISTS ix_potential_assists_composite")
    
    # Drop table-specific indexes first
    # Matchup Specific Stats
    op.execute("DROP INDEX IF EXISTS ix_matchup_specific_efficiency")
    op.execute("DROP INDEX IF EXISTS ix_matchup_specific_rating")
    op.execute("DROP INDEX IF EXISTS ix_matchup_specific_season")
    op.execute("DROP INDEX IF EXISTS ix_matchup_specific_opponent")
    op.execute("DROP INDEX IF EXISTS ix_matchup_specific_player")
    
    # Clutch Performance
    op.execute("DROP INDEX IF EXISTS ix_clutch_performance_result")
    op.execute("DROP INDEX IF EXISTS ix_clutch_performance_impact")
    op.execute("DROP INDEX IF EXISTS ix_clutch_performance_rating")
    op.execute("DROP INDEX IF EXISTS ix_clutch_performance_season")
    op.execute("DROP INDEX IF EXISTS ix_clutch_performance_game")
    op.execute("DROP INDEX IF EXISTS ix_clutch_performance_player")
    
    # Consistency Scores
    op.execute("DROP INDEX IF EXISTS ix_consistency_scores_trend")
    op.execute("DROP INDEX IF EXISTS ix_consistency_scores_reliability")
    op.execute("DROP INDEX IF EXISTS ix_consistency_scores_overall")
    op.execute("DROP INDEX IF EXISTS ix_consistency_scores_season")
    op.execute("DROP INDEX IF EXISTS ix_consistency_scores_game")
    op.execute("DROP INDEX IF EXISTS ix_consistency_scores_player")
    
    # Defensive Impact
    op.execute("DROP INDEX IF EXISTS ix_defensive_impact_impact")
    op.execute("DROP INDEX IF EXISTS ix_defensive_impact_rating")
    op.execute("DROP INDEX IF EXISTS ix_defensive_impact_season")
    op.execute("DROP INDEX IF EXISTS ix_defensive_impact_game")
    op.execute("DROP INDEX IF EXISTS ix_defensive_impact_player")
    
    # Shot Quality Metrics
    op.execute("DROP INDEX IF EXISTS ix_shot_quality_rating")
    op.execute("DROP INDEX IF EXISTS ix_shot_quality_score")
    op.execute("DROP INDEX IF EXISTS ix_shot_quality_season")
    op.execute("DROP INDEX IF EXISTS ix_shot_quality_game")
    op.execute("DROP INDEX IF EXISTS ix_shot_quality_player")
    
    # Play Type Efficiency
    op.execute("DROP INDEX IF EXISTS ix_play_type_efficiency_points_per_play")
    op.execute("DROP INDEX IF EXISTS ix_play_type_efficiency_type")
    op.execute("DROP INDEX IF EXISTS ix_play_type_efficiency_season")
    op.execute("DROP INDEX IF EXISTS ix_play_type_efficiency_game")
    op.execute("DROP INDEX IF EXISTS ix_play_type_efficiency_player")
    
    # Hockey Assists
    op.execute("DROP INDEX IF EXISTS ix_hockey_assists_efficiency")
    op.execute("DROP INDEX IF EXISTS ix_hockey_assists_date")
    op.execute("DROP INDEX IF EXISTS ix_hockey_assists_season")
    op.execute("DROP INDEX IF EXISTS ix_hockey_assists_game")
    op.execute("DROP INDEX IF EXISTS ix_hockey_assists_player")
    
    # Potential Assists
    op.execute("DROP INDEX IF EXISTS ix_potential_assists_conversion_rate")
    op.execute("DROP INDEX IF EXISTS ix_potential_assists_date")
    op.execute("DROP INDEX IF EXISTS ix_potential_assists_season")
    op.execute("DROP INDEX IF EXISTS ix_potential_assists_game")
    op.execute("DROP INDEX IF EXISTS ix_potential_assists_player")
    
    # Drop tables in reverse dependency order
    op.drop_table('matchup_specific_stats')
    op.drop_table('clutch_performance')
    op.drop_table('consistency_scores')
    op.drop_table('defensive_impact')
    op.drop_table('shot_quality_metrics')
    op.drop_table('play_type_efficiency')
    op.drop_table('hockey_assists')
    op.drop_table('potential_assists')
