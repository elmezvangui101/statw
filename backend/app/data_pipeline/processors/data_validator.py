"""
Comprehensive data validation and quality checks for WNBA statistics.

This module provides robust validation for WNBA basketball statistics with configurable
validation levels, business rule enforcement, and performance optimization.
"""

import logging
import math
import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Union, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import warnings
from collections import defaultdict, Counter
import json


class ValidationLevel(Enum):
    """Validation strictness levels."""
    LENIENT = "lenient"     # Only critical errors
    NORMAL = "normal"       # Standard validation
    STRICT = "strict"       # Maximum validation


class ValidationCategory(Enum):
    """Categories of validation rules."""
    STATISTICAL = "statistical"
    BUSINESS_LOGIC = "business_logic"
    TEMPORAL = "temporal"
    CONSISTENCY = "consistency"
    OUTLIER = "outlier"
    PERFORMANCE = "performance"


@dataclass
class ValidationResult:
    """Result of a validation check."""
    is_valid: bool
    category: ValidationCategory
    rule_name: str
    message: str
    severity: str  # "error", "warning", "info"
    data_value: Any = None
    expected_range: Tuple[Any, Any] = None
    suggestion: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationSummary:
    """Summary of all validation results."""
    total_checks: int = 0
    passed: int = 0
    warnings: int = 0
    errors: int = 0
    results: List[ValidationResult] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate as percentage."""
        if self.total_checks == 0:
            return 0.0
        return (self.passed / self.total_checks) * 100
    
    def add_result(self, result: ValidationResult) -> None:
        """Add a validation result and update counters."""
        self.results.append(result)
        self.total_checks += 1
        
        if result.is_valid:
            self.passed += 1
        elif result.severity == "warning":
            self.warnings += 1
        else:
            self.errors += 1


@dataclass
class ValidationConfig:
    """Configuration for validation rules."""
    level: ValidationLevel = ValidationLevel.NORMAL
    enable_business_rules: bool = True
    enable_outlier_detection: bool = True
    enable_performance_optimization: bool = True
    custom_rules: Dict[str, Callable] = field(default_factory=dict)
    statistical_thresholds: Dict[str, float] = field(default_factory=dict)
    business_rule_limits: Dict[str, Any] = field(default_factory=dict)


class DataValidator:
    """
    Comprehensive WNBA statistics validator with configurable rules.
    """
    
    def __init__(self, config: ValidationConfig = None):
        """Initialize validator with configuration."""
        self.config = config or ValidationConfig()
        self.logger = logging.getLogger(__name__)
        self._initialize_validation_rules()
        
    def _initialize_validation_rules(self) -> None:
        """Initialize validation rules based on configuration."""
        # Statistical thresholds
        default_thresholds = {
            'z_score_outlier': 3.0,  # Z-score threshold for outlier detection
            'min_fg_percentage': 0.0,
            'max_fg_percentage': 1.0,
            'min_3p_percentage': 0.0,
            'max_3p_percentage': 1.0,
            'min_ft_percentage': 0.0,
            'max_ft_percentage': 1.0,
            'max_points_per_game': 50,  # Reasonable WNBA upper limit
            'max_assists_per_game': 15,
            'max_rebounds_per_game': 20,
            'max_steals_per_game': 8,
            'max_blocks_per_game': 8,
            'max_turnovers_per_game': 10
        }
        
        # Update with custom thresholds
        if self.config.statistical_thresholds:
            default_thresholds.update(self.config.statistical_thresholds)
        self.thresholds = default_thresholds
        
        # Business rule limits
        default_business_limits = {
            'max_possessions_per_game': 120,
            'typical_game_duration': 120,  # minutes
            'max_player_age': 50,
            'min_player_age': 18,
            'season_games': 34,  # WNBA season games
            'max_fg_attempts_per_game': 40,
            'max_3p_attempts_per_game': 15,
            'max_ft_attempts_per_game': 20
        }
        
        if self.config.business_rule_limits:
            default_business_limits.update(self.config.business_rule_limits)
        self.business_limits = default_business_limits
        
        # Validation rules based on level
        if self.config.level == ValidationLevel.LENIENT:
            self._apply_lenient_rules()
        elif self.config.level == ValidationLevel.STRICT:
            self._apply_strict_rules()
    
    def _apply_lenient_rules(self) -> None:
        """Apply lenient validation rules."""
        # More permissive thresholds
        self.thresholds.update({
            'z_score_outlier': 4.0,
            'max_points_per_game': 60,
            'max_assists_per_game': 20,
        })
    
    def _apply_strict_rules(self) -> None:
        """Apply strict validation rules."""
        # More restrictive thresholds
        self.thresholds.update({
            'z_score_outlier': 2.0,
            'max_points_per_game': 40,
            'max_assists_per_game': 12,
            'max_rebounds_per_game': 15,
        })
    
    def validate_player_stats(self, stats_dict: Dict[str, Any]) -> ValidationSummary:
        """
        Validate player statistics for business rule violations.
        
        Args:
            stats_dict: Player statistics dictionary
            
        Returns:
            ValidationSummary with all validation results
        """
        summary = ValidationSummary()
        
        if not isinstance(stats_dict, dict):
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="input_type",
                message="Player stats must be a dictionary",
                severity="error",
                suggestion="Ensure input is a valid dictionary with numeric values"
            ))
            return summary
        
        try:
            # Validate shooting percentages
            self._validate_shooting_percentages(stats_dict, summary)
            
            # Validate points against attempts
            self._validate_points_consistency(stats_dict, summary)
            
            # Validate assists against field goals
            self._validate_assists_logic(stats_dict, summary)
            
            # Validate defensive stats
            self._validate_defensive_stats(stats_dict, summary)
            
            # Validate minutes played
            self._validate_minutes_played(stats_dict, summary)
            
            # Validate negative values
            self._validate_negative_values(stats_dict, summary)
            
            # Apply custom validation rules
            self._apply_custom_rules(stats_dict, summary)
            
        except Exception as e:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="validation_exception",
                message=f"Exception during validation: {str(e)}",
                severity="error",
                suggestion="Check input data format and try again"
            ))
        
        return summary
    
    def _validate_shooting_percentages(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate shooting percentage ranges."""
        percentage_stats = {
            'fg_pct': ('Field Goal Percentage', 'FG%'),
            'fg_pct_game': ('Field Goal Percentage', 'FG%'),
            '3p_pct': ('3-Point Percentage', '3P%'),
            '3p_pct_game': ('3-Point Percentage', '3P%'),
            'ft_pct': ('Free Throw Percentage', 'FT%'),
            'ft_pct_game': ('Free Throw Percentage', 'FT%')
        }
        
        for stat_key, (name, short_name) in percentage_stats.items():
            if stat_key in stats and stats[stat_key] is not None:
                value = stats[stat_key]
                
                # Handle both decimal (0.5) and percentage (50) formats
                if value > 1.0:
                    value = value / 100.0
                
                if not (0.0 <= value <= 1.0):
                    summary.add_result(ValidationResult(
                        is_valid=False,
                        category=ValidationCategory.STATISTICAL,
                        rule_name="percentage_range",
                        message=f"{name} ({short_name}) must be between 0-100%, got {stats[stat_key]}",
                        severity="error",
                        data_value=stats[stat_key],
                        expected_range=(0.0, 1.0),
                        suggestion=f"Check if value should be {value*100:.1f}% or {value:.3f}"
                    ))
                else:
                    summary.add_result(ValidationResult(
                        is_valid=True,
                        category=ValidationCategory.STATISTICAL,
                        rule_name="percentage_range",
                        message=f"{name} is within valid range",
                        severity="info"
                    ))
    
    def _validate_points_consistency(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate points consistency with field goals and free throws."""
        # Check if we have the necessary components
        has_fg = 'fg' in stats or ('fg_m' in stats and 'fg_a' in stats)
        has_3p = 'fg_3p' in stats or ('fg_3p_m' in stats and 'fg_3p_a' in stats)
        has_ft = 'ft' in stats or ('ft_m' in stats and 'ft_a' in stats)
        has_points = 'pts' in stats
        
        if not has_points:
            return
        
        points = stats.get('pts', 0)
        calculated_points = 0
        
        # Calculate points from field goals
        if has_fg:
            if 'fg' in stats:
                fg_points = stats['fg'] * 2  # Assume average 2 points per FG
            else:
                fg_points = stats.get('fg_m', 0) * 2 + stats.get('fg_3p_m', 0)  # 2pt + 3pt FGs
            calculated_points += fg_points
        
        # Add 3-point contributions
        if has_3p and 'fg_3p_m' in stats:
            calculated_points += stats['fg_3p_m']  # Extra point for 3-pointers
        
        # Calculate points from free throws
        if has_ft:
            if 'ft' in stats:
                ft_points = stats['ft']
            else:
                ft_points = stats.get('ft_m', 0)
            calculated_points += ft_points
        
        # Check for reasonable point calculation
        if calculated_points > 0:
            point_diff = abs(points - calculated_points)
            if point_diff > 5:  # Allow 5-point difference
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.CONSISTENCY,
                    rule_name="points_consistency",
                    message=f"Points ({points}) don't match calculated total ({calculated_points:.1f})",
                    severity="warning",
                    data_value=points,
                    suggestion="Check field goal and free throw calculations"
                ))
        
        # Check against theoretical maximum
        max_possible_points = self._calculate_max_possible_points(stats)
        if points > max_possible_points:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="points_exceed_maximum",
                message=f"Points ({points}) exceed theoretical maximum ({max_possible_points})",
                severity="error",
                data_value=points,
                expected_range=(0, max_possible_points),
                suggestion="Verify field goal attempts and free throw attempts"
            ))
    
    def _validate_assists_logic(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate assists against field goals made."""
        assists = stats.get('ast', 0)
        field_goals_made = stats.get('fg_m', 0)
        
        if assists > field_goals_made * 1.5:  # Allow 50% more assists than FGM
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="assists_exceed_fgm",
                message=f"Assists ({assists}) cannot reasonably exceed 150% of field goals made ({field_goals_made})",
                severity="warning",
                data_value=assists,
                expected_range=(0, field_goals_made * 1.5),
                suggestion="Check assist counting or field goal made statistics"
            ))
    
    def _validate_defensive_stats(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate defensive statistics."""
        steals = stats.get('stl', 0)
        blocks = stats.get('blk', 0)
        
        # Check steal + block ratio to possessions
        estimated_possessions = stats.get('minutes', 0) / 2.4  # Rough estimation
        total_defensive_actions = steals + blocks
        
        if total_defensive_actions > estimated_possessions * 0.8:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="defensive_actions_exceed_possessions",
                message=f"Steals + Blocks ({total_defensive_actions}) exceed estimated possessions ({estimated_possessions:.1f})",
                severity="warning",
                data_value=(steals, blocks),
                suggestion="Check defensive statistics or verify possession estimates"
            ))
        
        # Check individual limits
        max_steals = self.thresholds['max_steals_per_game']
        max_blocks = self.thresholds['max_blocks_per_game']
        
        if steals > max_steals:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.STATISTICAL,
                rule_name="steals_exceed_realistic",
                message=f"Steals ({steals}) exceed realistic maximum ({max_steals})",
                severity="warning",
                data_value=steals,
                expected_range=(0, max_steals)
            ))
        
        if blocks > max_blocks:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.STATISTICAL,
                rule_name="blocks_exceed_realistic",
                message=f"Blocks ({blocks}) exceed realistic maximum ({max_blocks})",
                severity="warning",
                data_value=blocks,
                expected_range=(0, max_blocks)
            ))
    
    def _validate_minutes_played(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate minutes played."""
        minutes = stats.get('minutes', 0)
        game_duration = self.business_limits['typical_game_duration']
        
        if minutes > game_duration:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="minutes_exceed_game_time",
                message=f"Minutes played ({minutes}) exceed game duration ({game_duration})",
                severity="error",
                data_value=minutes,
                expected_range=(0, game_duration),
                suggestion="Check if overtime minutes are included or verify timing"
            ))
    
    def _validate_negative_values(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Check for negative statistics where they shouldn't exist."""
        non_negative_stats = [
            'pts', 'fg_m', 'fg_a', 'fg_3p_m', 'fg_3p_a', 'ft_m', 'ft_a',
            'reb', 'ast', 'stl', 'blk', 'to', 'pf', 'minutes'
        ]
        
        for stat in non_negative_stats:
            if stat in stats and stats[stat] < 0:
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.BUSINESS_LOGIC,
                    rule_name="negative_value",
                    message=f"Statistics cannot be negative: {stat} = {stats[stat]}",
                    severity="error",
                    data_value=stats[stat],
                    suggestion="Remove negative values or check data source"
                ))
    
    def _calculate_max_possible_points(self, stats: Dict[str, Any]) -> int:
        """Calculate theoretical maximum points from attempts."""
        max_points = 0
        
        # From 2-point field goals
        fg_a = stats.get('fg_a', 0)
        fg_3p_a = stats.get('fg_3p_a', 0)
        max_points += fg_a * 2 + fg_3p_a * 3  # 2pt + 3pt attempts
        
        # From free throws
        ft_a = stats.get('ft_a', 0)
        max_points += ft_a
        
        return max_points
    
    def validate_game_data(self, game_info: Dict[str, Any]) -> ValidationSummary:
        """
        Validate game-level data consistency.
        
        Args:
            game_info: Game information dictionary
            
        Returns:
            ValidationSummary with all validation results
        """
        summary = ValidationSummary()
        
        try:
            # Validate final scores
            self._validate_final_scores(game_info, summary)
            
            # Validate game duration
            self._validate_game_duration(game_info, summary)
            
            # Validate team stats consistency
            self._validate_team_stats_consistency(game_info, summary)
            
            # Validate no negative statistics
            self._validate_game_negative_values(game_info, summary)
            
        except Exception as e:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="game_validation_exception",
                message=f"Exception during game validation: {str(e)}",
                severity="error"
            ))
        
        return summary
    
    def _validate_final_scores(self, game_info: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate final scores are reasonable."""
        home_score = game_info.get('home_score', 0)
        away_score = game_info.get('away_score', 0)
        total_score = home_score + away_score
        
        # Check for reasonable score ranges
        if home_score < 0 or away_score < 0:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="negative_score",
                message=f"Scores cannot be negative: Home={home_score}, Away={away_score}",
                severity="error",
                suggestion="Verify score data from official sources"
            ))
        
        # Check for reasonable total score (WNBA games typically 120-200 total points)
        if total_score < 80 or total_score > 250:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.STATISTICAL,
                rule_name="unusual_total_score",
                message=f"Total score ({total_score}) is unusual for WNBA game",
                severity="warning",
                data_value=total_score,
                suggestion="Verify scores, overtime periods, or unusual game conditions"
            ))
        
        # Check for reasonable score difference
        score_diff = abs(home_score - away_score)
        if score_diff > 60:  # Very large blowout
            summary.add_result(ValidationResult(
                is_valid=True,  # Not technically invalid, just unusual
                category=ValidationCategory.STATISTICAL,
                rule_name="large_score_difference",
                message=f"Large score difference ({score_diff} points) - verify accuracy",
                severity="info",
                data_value=score_diff
            ))
    
    def _validate_game_duration(self, game_info: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate game duration makes sense."""
        duration = game_info.get('duration_minutes', 0)
        typical_duration = self.business_limits['typical_game_duration']
        
        if duration <= 0:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.TEMPORAL,
                rule_name="invalid_duration",
                message="Game duration must be positive",
                severity="error",
                suggestion="Check timing data or use estimated duration"
            ))
        elif duration > 300:  # 5+ hours is impossible
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.TEMPORAL,
                rule_name="excessive_duration",
                message=f"Game duration ({duration} minutes) is excessive",
                severity="error",
                data_value=duration,
                expected_range=(0, 300)
            ))
        elif duration < 90:  # Very short game
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.TEMPORAL,
                rule_name="short_duration",
                message=f"Game duration ({duration} minutes) is unusually short",
                severity="warning",
                data_value=duration,
                suggestion="Check for shortened game due to weather, technical issues, etc."
            ))
    
    def _validate_team_stats_consistency(self, game_info: Dict[str, Any], summary: ValidationSummary) -> None:
        """Validate team statistics sum to game totals."""
        home_stats = game_info.get('home_team_stats', {})
        away_stats = game_info.get('away_team_stats', {})
        
        if not home_stats or not away_stats:
            return
        
        # Check field goal attempts sum to total game attempts
        home_fg_a = home_stats.get('fg_a', 0)
        away_fg_a = away_stats.get('fg_a', 0)
        total_fg_a = home_fg_a + away_fg_a
        
        # Estimate reasonable range for total FG attempts in a game
        if total_fg_a < 60 or total_fg_a > 160:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.CONSISTENCY,
                rule_name="total_fg_attempts_unusual",
                message=f"Total field goal attempts ({total_fg_a}) unusual for game",
                severity="warning",
                data_value=total_fg_a,
                suggestion="Verify team statistics and game conditions"
            ))
        
        # Check free throw attempts
        home_ft_a = home_stats.get('ft_a', 0)
        away_ft_a = away_stats.get('ft_a', 0)
        total_ft_a = home_ft_a + away_ft_a
        
        if total_ft_a > 80:  # Very high FT attempts
            summary.add_result(ValidationResult(
                is_valid=True,  # Not invalid, just notable
                category=ValidationCategory.STATISTICAL,
                rule_name="high_ft_attempts",
                message=f"High free throw attempts ({total_ft_a}) - verify fouling data",
                severity="info",
                data_value=total_ft_a
            ))
    
    def _validate_game_negative_values(self, game_info: Dict[str, Any], summary: ValidationSummary) -> None:
        """Check for negative values in game data."""
        score_fields = ['home_score', 'away_score']
        
        for field in score_fields:
            if field in game_info and game_info[field] < 0:
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.BUSINESS_LOGIC,
                    rule_name="negative_game_score",
                    message=f"Game score cannot be negative: {field} = {game_info[field]}",
                    severity="error",
                    data_value=game_info[field]
                ))
        
        # Check team stats
        for team in ['home_team_stats', 'away_team_stats']:
            if team in game_info:
                team_stats = game_info[team]
                if isinstance(team_stats, dict):
                    negative_fields = [k for k, v in team_stats.items() 
                                     if isinstance(v, (int, float)) and v < 0]
                    if negative_fields:
                        summary.add_result(ValidationResult(
                            is_valid=False,
                            category=ValidationCategory.BUSINESS_LOGIC,
                            rule_name="negative_team_stats",
                            message=f"Negative values in {team}: {negative_fields}",
                            severity="error"
                        ))
    
    def validate_season_totals(self, player_stats: List[Dict[str, Any]]) -> ValidationSummary:
        """
        Cross-season validation for career totals.
        
        Args:
            player_stats: List of player season statistics
            
        Returns:
            ValidationSummary with all validation results
        """
        summary = ValidationSummary()
        
        try:
            if not player_stats:
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.BUSINESS_LOGIC,
                    rule_name="empty_player_stats",
                    message="Player stats list is empty",
                    severity="error"
                ))
                return summary
            
            # Sort by season/year
            sorted_stats = sorted(player_stats, key=lambda x: x.get('season', ''))
            
            # Validate age progression
            self._validate_age_progression(sorted_stats, summary)
            
            # Validate career totals consistency
            self._validate_career_totals(sorted_stats, summary)
            
            # Check for impossible improvements/declines
            self._validate_performance_trends(sorted_stats, summary)
            
        except Exception as e:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="season_validation_exception",
                message=f"Exception during season validation: {str(e)}",
                severity="error"
            ))
        
        return summary
    
    def _validate_age_progression(self, sorted_stats: List[Dict[str, Any]], summary: ValidationSummary) -> None:
        """Validate age progression is consistent."""
        max_age = self.business_limits['max_player_age']
        min_age = self.business_limits['min_player_age']
        
        for i, stats in enumerate(sorted_stats):
            age = stats.get('age')
            if age is not None:
                if age < min_age or age > max_age:
                    summary.add_result(ValidationResult(
                        is_valid=False,
                        category=ValidationCategory.TEMPORAL,
                        rule_name="unrealistic_age",
                        message=f"Player age ({age}) is unrealistic for WNBA",
                        severity="error",
                        data_value=age,
                        expected_range=(min_age, max_age)
                    ))
                
                # Check age progression between seasons
                if i > 0:
                    prev_age = sorted_stats[i-1].get('age')
                    if prev_age is not None and age < prev_age:
                        summary.add_result(ValidationResult(
                            is_valid=False,
                            category=ValidationCategory.TEMPORAL,
                            rule_name="age_decreased",
                            message=f"Player age decreased from {prev_age} to {age}",
                            severity="error",
                            suggestion="Verify birth dates or season data"
                        ))
    
    def _validate_career_totals(self, sorted_stats: List[Dict[str, Any]], summary: ValidationSummary) -> None:
        """Validate career totals match sum of seasons."""
        # Key stats to validate
        stat_keys = ['games_played', 'minutes', 'pts', 'reb', 'ast', 'stl', 'blk']
        
        for stat_key in stat_keys:
            if all(stat_key in stats for stats in sorted_stats):
                career_total = sum(stats.get(stat_key, 0) for stats in sorted_stats)
                
                # If we have a career total to compare against
                if 'career_total' in sorted_stats[-1]:
                    provided_career = sorted_stats[-1]['career_total'].get(stat_key, 0)
                    if abs(career_total - provided_career) > 1:  # Allow 1-point difference
                        summary.add_result(ValidationResult(
                            is_valid=False,
                            category=ValidationCategory.CONSISTENCY,
                            rule_name="career_total_mismatch",
                            message=f"Career {stat_key} mismatch: calculated {career_total}, provided {provided_career}",
                            severity="error",
                            data_value=(career_total, provided_career),
                            suggestion="Verify season totals or career totals"
                        ))
    
    def _validate_performance_trends(self, sorted_stats: List[Dict[str, Any]], summary: ValidationSummary) -> None:
        """Check for impossible improvement/decline patterns."""
        if len(sorted_stats) < 2:
            return
        
        # Check for dramatic stat improvements that might indicate data errors
        key_stats = ['pts_per_game', 'reb_per_game', 'ast_per_game', 'fg_pct']
        
        for stat_key in key_stats:
            values = []
            for stats in sorted_stats:
                if stat_key in stats and stats[stat_key] is not None:
                    values.append((stats.get('season', ''), stats[stat_key]))
            
            if len(values) >= 2:
                # Check for unrealistic year-over-year changes
                for i in range(1, len(values)):
                    prev_season, prev_value = values[i-1]
                    curr_season, curr_value = values[i]
                    
                    if prev_value > 0:
                        change_percent = ((curr_value - prev_value) / prev_value) * 100
                        
                        # Flag unrealistic improvements/declines
                        if abs(change_percent) > 100:  # More than 100% change
                            summary.add_result(ValidationResult(
                                is_valid=True,  # Not invalid, just suspicious
                                category=ValidationCategory.OUTLIER,
                                rule_name="dramatic_performance_change",
                                message=f"{stat_key} changed by {change_percent:.1f}% from {prev_season} to {curr_season}",
                                severity="info",
                                data_value=(prev_value, curr_value),
                                suggestion="Verify data accuracy or investigate unusual circumstances"
                            ))
    
    def detect_statistical_outliers(self, stats_list: List[Dict[str, Any]]) -> ValidationSummary:
        """
        Identify unusual patterns and statistical outliers.
        
        Args:
            stats_list: List of player statistics to analyze
            
        Returns:
            ValidationSummary with outlier detection results
        """
        summary = ValidationSummary()
        
        try:
            if not stats_list:
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.OUTLIER,
                    rule_name="empty_stats_list",
                    message="Stats list is empty",
                    severity="error"
                ))
                return summary
            
            # Extract numeric values for outlier detection
            numeric_stats = self._extract_numeric_stats(stats_list)
            
            if not numeric_stats:
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.OUTLIER,
                    rule_name="no_numeric_stats",
                    message="No numeric statistics found for outlier detection",
                    severity="error"
                ))
                return summary
            
            # Detect outliers using z-score method
            self._detect_zscore_outliers(numeric_stats, summary)
            
            # Detect unusual streaks
            self._detect_unusual_streaks(stats_list, summary)
            
            # Detect performance inconsistencies
            self._detect_performance_inconsistencies(stats_list, summary)
            
        except Exception as e:
            summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.OUTLIER,
                rule_name="outlier_detection_exception",
                message=f"Exception during outlier detection: {str(e)}",
                severity="error"
            ))
        
        return summary
    
    def _extract_numeric_stats(self, stats_list: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Extract numeric statistics for analysis."""
        numeric_stats = defaultdict(list)
        
        # Common statistical fields
        stat_fields = [
            'pts', 'reb', 'ast', 'stl', 'blk', 'to', 'pf',
            'fg_pct', '3p_pct', 'ft_pct', 'minutes',
            'fg_m', 'fg_a', 'fg_3p_m', 'fg_3p_a', 'ft_m', 'ft_a'
        ]
        
        for stats in stats_list:
            for field in stat_fields:
                if field in stats and isinstance(stats[field], (int, float)):
                    numeric_stats[field].append(float(stats[field]))
        
        return dict(numeric_stats)
    
    def _detect_zscore_outliers(self, numeric_stats: Dict[str, List[float]], summary: ValidationSummary) -> None:
        """Detect outliers using z-score method."""
        z_threshold = self.thresholds['z_score_outlier']
        
        for stat_name, values in numeric_stats.items():
            if len(values) < 3:  # Need at least 3 values for meaningful z-score
                continue
            
            values_array = np.array(values)
            mean_val = np.mean(values_array)
            std_val = np.std(values_array)
            
            if std_val == 0:  # All values are the same
                continue
            
            z_scores = np.abs((values_array - mean_val) / std_val)
            
            # Find outliers
            outlier_indices = np.where(z_scores > z_threshold)[0]
            
            if len(outlier_indices) > 0:
                outlier_values = [values[i] for i in outlier_indices]
                summary.add_result(ValidationResult(
                    is_valid=True,  # Outliers are not invalid, just notable
                    category=ValidationCategory.OUTLIER,
                    rule_name="zscore_outliers",
                    message=f"Found {len(outlier_values)} potential outliers in {stat_name}",
                    severity="info",
                    data_value=outlier_values,
                    suggestion="Review these values for data entry errors or exceptional performance"
                ))
    
    def _detect_unusual_streaks(self, stats_list: List[Dict[str, Any]], summary: ValidationSummary) -> None:
        """Detect unusual performance streaks."""
        if len(stats_list) < 5:
            return
        
        # Look for streaks of identical or very similar values
        for stat_field in ['pts', 'fg_pct', 'minutes']:
            if all(stat_field in stats for stats in stats_list):
                values = [stats[stat_field] for stats in stats_list]
                
                # Check for too many identical values (might indicate copied data)
                value_counts = Counter(values)
                most_common_count = value_counts.most_common(1)[0][1]
                
                if most_common_count > len(values) * 0.8:  # 80% or more identical
                    summary.add_result(ValidationResult(
                        is_valid=True,
                        category=ValidationCategory.OUTLIER,
                        rule_name="identical_values_streak",
                        message=f"Too many identical {stat_field} values ({most_common_count}/{len(values)})",
                        severity="info",
                        data_value=list(set(values)),
                        suggestion="Verify data source for potential copying or aggregation errors"
                    ))
                
                # Check for suspiciously regular patterns
                if self._has_regular_pattern(values):
                    summary.add_result(ValidationResult(
                        is_valid=True,
                        category=ValidationCategory.OUTLIER,
                        rule_name="regular_pattern",
                        message=f"Suspiciously regular pattern detected in {stat_field}",
                        severity="info",
                        data_value=values,
                        suggestion="Check if data was rounded or approximated"
                    ))
    
    def _detect_performance_inconsistencies(self, stats_list: List[Dict[str, Any]], summary: ValidationSummary) -> None:
        """Detect performance inconsistencies within player data."""
        if len(stats_list) < 2:
            return
        
        # Check for drastic changes in related statistics
        for i in range(len(stats_list) - 1):
            current = stats_list[i]
            next_stats = stats_list[i + 1]
            
            # Check points vs minutes relationship
            pts_curr = current.get('pts', 0)
            pts_next = next_stats.get('pts', 0)
            min_curr = current.get('minutes', 0)
            min_next = next_stats.get('minutes', 0)
            
            if min_curr > 0 and min_next > 0:
                ppg_curr = pts_curr / min_curr
                ppg_next = pts_next / min_next
                
                if min_curr > 0 and min_next > 0:
                    ppg_change = abs(ppg_next - ppg_curr) / max(ppg_curr, 0.1)
                    
                    if ppg_change > 2.0:  # More than 200% change in points per minute
                        summary.add_result(ValidationResult(
                            is_valid=True,
                            category=ValidationCategory.OUTLIER,
                            rule_name="dramatic_ppg_change",
                            message=f"Dramatic change in points per minute: {ppg_curr:.2f} to {ppg_next:.2f}",
                            severity="info",
                            data_value=(ppg_curr, ppg_next),
                            suggestion="Verify game circumstances or data accuracy"
                        ))
    
    def _has_regular_pattern(self, values: List[float]) -> bool:
        """Check if values follow a suspiciously regular pattern."""
        if len(values) < 4:
            return False
        
        # Convert to differences between consecutive values
        differences = [values[i+1] - values[i] for i in range(len(values)-1)]
        
        # Check if most differences are very similar (indicating rounding/pattern)
        if len(set(differences)) <= 2:  # Very few unique differences
            return True
        
        return False
    
    def _apply_custom_rules(self, stats: Dict[str, Any], summary: ValidationSummary) -> None:
        """Apply custom validation rules if defined."""
        for rule_name, rule_func in self.config.custom_rules.items():
            try:
                result = rule_func(stats)
                if isinstance(result, ValidationResult):
                    summary.add_result(result)
                elif isinstance(result, bool):
                    summary.add_result(ValidationResult(
                        is_valid=result,
                        category=ValidationCategory.BUSINESS_LOGIC,
                        rule_name=f"custom_{rule_name}",
                        message=f"Custom rule '{rule_name}' {'passed' if result else 'failed'}",
                        severity="error" if not result else "info"
                    ))
            except Exception as e:
                summary.add_result(ValidationResult(
                    is_valid=False,
                    category=ValidationCategory.BUSINESS_LOGIC,
                    rule_name="custom_rule_error",
                    message=f"Custom rule '{rule_name}' failed: {str(e)}",
                    severity="error"
                ))
    
    def generate_validation_report(self, validation_results: Union[ValidationSummary, List[ValidationSummary]]) -> str:
        """
        Generate a detailed validation report.
        
        Args:
            validation_results: Single ValidationSummary or list of summaries
            
        Returns:
            Formatted validation report string
        """
        if isinstance(validation_results, ValidationSummary):
            validation_results = [validation_results]
        
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("WNBA STATISTICS VALIDATION REPORT")
        report_lines.append("=" * 80)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Validation Level: {self.config.level.value}")
        report_lines.append("")
        
        total_checks = sum(summary.total_checks for summary in validation_results)
        total_passed = sum(summary.passed for summary in validation_results)
        total_warnings = sum(summary.warnings for summary in validation_results)
        total_errors = sum(summary.errors for summary in validation_results)
        
        overall_success_rate = (total_passed / total_checks * 100) if total_checks > 0 else 0
        
        report_lines.append("OVERALL SUMMARY:")
        report_lines.append(f"  Total Checks: {total_checks}")
        report_lines.append(f"  Passed: {total_passed}")
        report_lines.append(f"  Warnings: {total_warnings}")
        report_lines.append(f"  Errors: {total_errors}")
        report_lines.append(f"  Success Rate: {overall_success_rate:.1f}%")
        report_lines.append("")
        
        # Detailed results for each summary
        for i, summary in enumerate(validation_results):
            if len(validation_results) > 1:
                report_lines.append(f"VALIDATION SET {i + 1}:")
                report_lines.append("-" * 40)
            
            if summary.total_checks == 0:
                report_lines.append("  No validation checks performed.")
            else:
                report_lines.append(f"  Success Rate: {summary.success_rate:.1f}%")
                report_lines.append("")
                
                # Group results by category
                results_by_category = defaultdict(list)
                for result in summary.results:
                    results_by_category[result.category].append(result)
                
                for category, results in results_by_category.items():
                    report_lines.append(f"  {category.value.upper()} VALIDATION:")
                    
                    for result in results:
                        status = "✓" if result.is_valid else "✗"
                        severity_marker = "!" if result.severity == "warning" else "E" if result.severity == "error" else "I"
                        
                        report_lines.append(f"    {status}[{severity_marker}] {result.rule_name}: {result.message}")
                        
                        if result.data_value is not None:
                            report_lines.append(f"         Data: {result.data_value}")
                        
                        if result.expected_range:
                            report_lines.append(f"         Expected: {result.expected_range[0]} - {result.expected_range[1]}")
                        
                        if result.suggestion:
                            report_lines.append(f"         Suggestion: {result.suggestion}")
                    
                    report_lines.append("")
        
        # Data quality recommendations
        report_lines.append("DATA QUALITY RECOMMENDATIONS:")
        report_lines.append("-" * 40)
        
        if total_errors > 0:
            report_lines.append("• Critical data quality issues found. Review and correct error entries.")
        
        if total_warnings > total_errors:
            report_lines.append("• Several data quality concerns detected. Consider verification.")
        
        if overall_success_rate < 90:
            report_lines.append("• Data quality is below recommended standards (<90% success rate).")
        
        if overall_success_rate >= 95:
            report_lines.append("• Excellent data quality achieved!")
        
        report_lines.append("")
        report_lines.append("=" * 80)
        
        return "\n".join(report_lines)
    
    def suggest_data_corrections(self, stats_dict: Dict[str, Any], summary: ValidationSummary) -> List[Dict[str, Any]]:
        """
        Generate automatic data correction suggestions.
        
        Args:
            stats_dict: Original statistics dictionary
            summary: Validation results summary
            
        Returns:
            List of correction suggestions
        """
        corrections = []
        
        for result in summary.results:
            if not result.is_valid and result.suggestion:
                correction = {
                    "field": result.rule_name,
                    "issue": result.message,
                    "suggestion": result.suggestion,
                    "severity": result.severity,
                    "original_value": result.data_value,
                    "action": self._generate_correction_action(result)
                }
                corrections.append(correction)
        
        return corrections
    
    def _generate_correction_action(self, result: ValidationResult) -> str:
        """Generate specific correction action for a validation result."""
        if "percentage" in result.rule_name and result.data_value and result.data_value > 1.0:
            return f"Convert percentage from {result.data_value} to {result.data_value/100:.3f}"
        
        elif "points" in result.rule_name and "exceed" in result.rule_name:
            return "Recalculate points from field goals and free throws"
        
        elif "negative" in result.rule_name:
            return f"Set {result.rule_name} to 0 or remove negative entry"
        
        elif "minutes" in result.rule_name:
            return "Verify game duration and adjust minutes played"
        
        else:
            return "Manual review and correction required"
    
    def optimize_for_large_datasets(self, stats_lists: List[List[Dict[str, Any]]]) -> ValidationSummary:
        """
        Optimized validation for large datasets.
        
        Args:
            stats_lists: List of statistics lists to validate
            
        Returns:
            Combined validation summary
        """
        if not self.config.enable_performance_optimization:
            # Fall back to sequential validation
            all_summaries = []
            for stats_list in stats_lists:
                all_summaries.extend(self._validate_batch(stats_list))
            return self._combine_summaries(all_summaries)
        
        # Optimized batch processing
        combined_summary = ValidationSummary()
        
        try:
            # Batch process common validations
            self._batch_validate_percentages(stats_lists, combined_summary)
            self._batch_validate_ranges(stats_lists, combined_summary)
            self._batch_validate_consistency(stats_lists, combined_summary)
            
        except Exception as e:
            combined_summary.add_result(ValidationResult(
                is_valid=False,
                category=ValidationCategory.PERFORMANCE,
                rule_name="batch_validation_error",
                message=f"Batch validation failed: {str(e)}",
                severity="error"
            ))
        
        return combined_summary
    
    def _validate_batch(self, stats_list: List[Dict[str, Any]]) -> List[ValidationSummary]:
        """Validate a single batch of statistics."""
        summaries = []
        for stats in stats_list:
            summaries.append(self.validate_player_stats(stats))
        return summaries
    
    def _combine_summaries(self, summaries: List[ValidationSummary]) -> ValidationSummary:
        """Combine multiple validation summaries."""
        combined = ValidationSummary()
        for summary in summaries:
            combined.results.extend(summary.results)
            combined.total_checks += summary.total_checks
            combined.passed += summary.passed
            combined.warnings += summary.warnings
            combined.errors += summary.errors
        return combined
    
    def _batch_validate_percentages(self, stats_lists: List[List[Dict[str, Any]]], summary: ValidationSummary) -> None:
        """Batch validate shooting percentages."""
        percentage_fields = ['fg_pct', '3p_pct', 'ft_pct']
        
        for stats_list in stats_lists:
            for stats in stats_list:
                for field in percentage_fields:
                    if field in stats and stats[field] is not None:
                        value = stats[field]
                        
                        # Handle percentage formats
                        if value > 1.0:
                            value = value / 100.0
                        
                        if not (0.0 <= value <= 1.0):
                            summary.add_result(ValidationResult(
                                is_valid=False,
                                category=ValidationCategory.STATISTICAL,
                                rule_name="batch_percentage_range",
                                message=f"Invalid {field}: {stats[field]}",
                                severity="error",
                                data_value=stats[field]
                            ))
    
    def _batch_validate_ranges(self, stats_lists: List[List[Dict[str, Any]]], summary: ValidationSummary) -> None:
        """Batch validate value ranges."""
        range_limits = {
            'pts': (0, self.thresholds['max_points_per_game']),
            'reb': (0, self.thresholds['max_rebounds_per_game']),
            'ast': (0, self.thresholds['max_assists_per_game']),
            'minutes': (0, self.business_limits['typical_game_duration'])
        }
        
        for stats_list in stats_lists:
            for stats in stats_list:
                for field, (min_val, max_val) in range_limits.items():
                    if field in stats and stats[field] is not None:
                        if stats[field] < min_val or stats[field] > max_val:
                            summary.add_result(ValidationResult(
                                is_valid=False,
                                category=ValidationCategory.STATISTICAL,
                                rule_name="batch_range_violation",
                                message=f"{field} out of range: {stats[field]} (expected {min_val}-{max_val})",
                                severity="warning",
                                data_value=stats[field]
                            ))
    
    def _batch_validate_consistency(self, stats_lists: List[List[Dict[str, Any]]], summary: ValidationSummary) -> None:
        """Batch validate consistency checks."""
        for stats_list in stats_lists:
            for stats in stats_list:
                # Check for impossible stat combinations
                if 'fg_m' in stats and 'fg_a' in stats:
                    if stats['fg_m'] > stats['fg_a']:
                        summary.add_result(ValidationResult(
                            is_valid=False,
                            category=ValidationCategory.CONSISTENCY,
                            rule_name="batch_fgm_exceeds_fga",
                            message=f"Field goals made ({stats['fg_m']}) exceeds attempts ({stats['fg_a']})",
                            severity="error"
                        ))
                
                if 'ft_m' in stats and 'ft_a' in stats:
                    if stats['ft_m'] > stats['ft_a']:
                        summary.add_result(ValidationResult(
                            is_valid=False,
                            category=ValidationCategory.CONSISTENCY,
                            rule_name="batch_ftm_exceeds_fta",
                            message=f"Free throws made ({stats['ft_m']}) exceeds attempts ({stats['ft_a']})",
                            severity="error"
                        ))


# Convenience functions for common use cases
def create_strict_validator() -> DataValidator:
    """Create a validator with strict validation rules."""
    config = ValidationConfig(
        level=ValidationLevel.STRICT,
        enable_business_rules=True,
        enable_outlier_detection=True,
        enable_performance_optimization=True
    )
    return DataValidator(config)


def create_lenient_validator() -> DataValidator:
    """Create a validator with lenient validation rules."""
    config = ValidationConfig(
        level=ValidationLevel.LENIENT,
        enable_business_rules=True,
        enable_outlier_detection=True,
        enable_performance_optimization=True
    )
    return DataValidator(config)


def validate_player_quick(stats_dict: Dict[str, Any]) -> bool:
    """
    Quick validation check for player statistics.
    
    Args:
        stats_dict: Player statistics dictionary
        
    Returns:
        True if basic validation passes, False otherwise
    """
    validator = create_lenient_validator()
    summary = validator.validate_player_stats(stats_dict)
    return summary.errors == 0


def validate_game_quick(game_info: Dict[str, Any]) -> bool:
    """
    Quick validation check for game data.
    
    Args:
        game_info: Game information dictionary
        
    Returns:
        True if basic validation passes, False otherwise
    """
    validator = create_lenient_validator()
    summary = validator.validate_game_data(game_info)
    return summary.errors == 0