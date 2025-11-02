"""
Matchup-Specific Stats Calculator for Betting/Fantasy Analysis

This module provides advanced statistical analysis for player and team performance
based on specific matchup conditions, rest days, and game context.
"""

from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from dataclasses import dataclass
from enum import Enum
import math
from scipy import stats


class RestDays(Enum):
    """Rest day categories for analysis."""
    ZERO_DAYS = 0
    ONE_DAY = 1
    TWO_DAYS = 2
    THREE_PLUS_DAYS = 3


class DefenseRanking(Enum):
    """Defense ranking categories."""
    TOP_5 = "top_5"
    BOTTOM_5 = "bottom_5"
    MIDDLE = "middle"


@dataclass
class MatchupStats:
    """Container for matchup-specific statistics."""
    player_id: str
    team_id: str
    opponent_team_id: str
    stat_type: str
    value: float
    sample_size: int
    confidence_interval: Tuple[float, float]
    reliability_score: float
    context: Dict[str, Any]


@dataclass
class SplitStats:
    """Container for split statistics with confidence intervals."""
    category: str
    mean_value: float
    std_dev: float
    sample_size: int
    confidence_interval_95: Tuple[float, float]
    confidence_interval_90: Tuple[float, float]
    coefficient_of_variation: float
    reliability_score: float
    min_sample_size: int


class MatchupStatsCalculator:
    """
    Advanced matchup statistics calculator for betting and fantasy analysis.
    
    Features:
    - Performance vs specific teams
    - Home vs Away splits
    - vs Top 5 vs Bottom 5 defenses
    - Back-to-back game impact
    - Rest days effect analysis
    - Confidence intervals and reliability scoring
    """
    
    def __init__(self, min_sample_sizes: Dict[str, int] = None):
        """
        Initialize the matchup stats calculator.
        
        Args:
            min_sample_sizes: Minimum sample sizes for reliable statistics
        """
        self.min_sample_sizes = min_sample_sizes or {
            'matchup_specific': 10,
            'rest_days': 15,
            'home_away': 20,
            'defense_ranking': 12,
            'back_to_back': 8
        }
        self.confidence_level = 0.95
        
    def calculate_performance_vs_specific_team(
        self, 
        player_stats: pd.DataFrame, 
        target_team_id: str,
        stat_types: List[str] = None
    ) -> Dict[str, MatchupStats]:
        """
        Calculate player performance specifically against a target team.
        
        Args:
            player_stats: DataFrame with player game logs
            target_team_id: ID of the target opponent team
            stat_types: List of stat types to analyze
            
        Returns:
            Dictionary of matchup-specific statistics
        """
        if stat_types is None:
            stat_types = ['points', 'assists', 'rebounds', 'steals', 'blocks', 'turnovers']
            
        # Filter games vs target team
        vs_target = player_stats[player_stats['opponent_team_id'] == target_team_id]
        overall = player_stats.copy()
        
        matchup_stats = {}
        
        for stat_type in stat_types:
            if stat_type not in overall.columns:
                continue
                
            # Calculate vs target team stats
            vs_target_values = vs_target[stat_type].dropna()
            overall_values = overall[stat_type].dropna()
            
            if len(vs_target_values) == 0:
                continue
                
            # Calculate means and confidence intervals
            vs_target_mean = vs_target_values.mean()
            overall_mean = overall_values.mean()
            
            # Statistical significance test
            if len(vs_target_values) >= 3 and len(overall_values) >= 10:
                t_stat, p_value = stats.ttest_ind(vs_target_values, overall_values)
                is_significant = p_value < 0.05
            else:
                is_significant = False
                p_value = 1.0
                
            # Confidence intervals
            vs_target_ci = self._calculate_confidence_interval(vs_target_values)
            reliability_score = self._calculate_reliability_score(len(vs_target_values), 'matchup_specific')
            
            matchup_stats[stat_type] = MatchupStats(
                player_id=overall['player_id'].iloc[0],
                team_id=overall['team_id'].iloc[0],
                opponent_team_id=target_team_id,
                stat_type=stat_type,
                value=vs_target_mean,
                sample_size=len(vs_target_values),
                confidence_interval=vs_target_ci,
                reliability_score=reliability_score,
                context={
                    'overall_mean': overall_mean,
                    'difference_from_average': vs_target_mean - overall_mean,
                    'p_value': p_value,
                    'is_significant': is_significant,
                    'coefficient_of_variation': vs_target_values.std() / vs_target_mean if vs_target_mean > 0 else 0
                }
            )
            
        return matchup_stats
    
    def calculate_home_away_splits(
        self, 
        player_stats: pd.DataFrame
    ) -> Dict[str, SplitStats]:
        """
        Calculate home vs away performance splits.
        
        Args:
            player_stats: DataFrame with player game logs
            
        Returns:
            Dictionary of home/away split statistics
        """
        home_games = player_stats[player_stats['is_home'] == True]
        away_games = player_stats[player_stats['is_home'] == False]
        
        split_stats = {}
        stat_columns = [col for col in player_stats.columns 
                       if col in ['points', 'assists', 'rebounds', 'steals', 'blocks', 'turnovers']]
        
        for stat_type in stat_columns:
            # Home stats
            home_values = home_games[stat_type].dropna()
            home_mean = home_values.mean()
            home_std = home_values.std()
            home_ci = self._calculate_confidence_interval(home_values)
            home_reliability = self._calculate_reliability_score(len(home_values), 'home_away')
            
            # Away stats
            away_values = away_games[stat_type].dropna()
            away_mean = away_values.mean()
            away_std = away_values.std()
            away_ci = self._calculate_confidence_interval(away_values)
            away_reliability = self._calculate_reliability_score(len(away_values), 'home_away')
            
            # Home split
            split_stats[f"{stat_type}_home"] = SplitStats(
                category="home",
                mean_value=home_mean,
                std_dev=home_std,
                sample_size=len(home_values),
                confidence_interval_95=home_ci,
                confidence_interval_90=self._calculate_confidence_interval(home_values, confidence_level=0.90),
                coefficient_of_variation=home_std / home_mean if home_mean > 0 else 0,
                reliability_score=home_reliability,
                min_sample_size=self.min_sample_sizes['home_away']
            )
            
            # Away split
            split_stats[f"{stat_type}_away"] = SplitStats(
                category="away",
                mean_value=away_mean,
                std_dev=away_std,
                sample_size=len(away_values),
                confidence_interval_95=away_ci,
                confidence_interval_90=self._calculate_confidence_interval(away_values, confidence_level=0.90),
                coefficient_of_variation=away_std / away_mean if away_mean > 0 else 0,
                reliability_score=away_reliability,
                min_sample_size=self.min_sample_sizes['home_away']
            )
            
        return split_stats
    
    def calculate_vs_defense_ranking(
        self, 
        player_stats: pd.DataFrame,
        defense_rankings: pd.DataFrame
    ) -> Dict[str, SplitStats]:
        """
        Calculate performance vs top 5 vs bottom 5 defenses.
        
        Args:
            player_stats: DataFrame with player game logs
            defense_rankings: DataFrame with team defense rankings
            
        Returns:
            Dictionary of defense ranking split statistics
        """
        # Merge player stats with defense rankings
        merged_stats = player_stats.merge(
            defense_rankings[['team_id', 'defense_rank']], 
            left_on='opponent_team_id', 
            right_on='team_id', 
            how='left'
        )
        
        # Filter out teams without rankings
        merged_stats = merged_stats.dropna(subset=['defense_rank'])
        
        # Categorize defenses
        top_5_defenses = merged_stats[merged_stats['defense_rank'] <= 5]
        bottom_5_defenses = merged_stats[merged_stats['defense_rank'] >= (merged_stats['defense_rank'].max() - 4)]
        middle_defenses = merged_stats[
            (merged_stats['defense_rank'] > 5) & 
            (merged_stats['defense_rank'] < (merged_stats['defense_rank'].max() - 4))
        ]
        
        split_stats = {}
        stat_columns = [col for col in player_stats.columns 
                       if col in ['points', 'assists', 'rebounds', 'steals', 'blocks', 'turnovers']]
        
        for stat_type in stat_columns:
            # Top 5 defenses
            if len(top_5_defenses) > 0:
                top5_values = top_5_defenses[stat_type].dropna()
                top5_mean = top5_values.mean()
                top5_std = top5_values.std()
                top5_ci = self._calculate_confidence_interval(top5_values)
                top5_reliability = self._calculate_reliability_score(len(top5_values), 'defense_ranking')
                
                split_stats[f"{stat_type}_vs_top5"] = SplitStats(
                    category="vs_top_5_defenses",
                    mean_value=top5_mean,
                    std_dev=top5_std,
                    sample_size=len(top5_values),
                    confidence_interval_95=top5_ci,
                    confidence_interval_90=self._calculate_confidence_interval(top5_values, confidence_level=0.90),
                    coefficient_of_variation=top5_std / top5_mean if top5_mean > 0 else 0,
                    reliability_score=top5_reliability,
                    min_sample_size=self.min_sample_sizes['defense_ranking']
                )
            
            # Bottom 5 defenses
            if len(bottom_5_defenses) > 0:
                bottom5_values = bottom_5_defenses[stat_type].dropna()
                bottom5_mean = bottom5_values.mean()
                bottom5_std = bottom5_values.std()
                bottom5_ci = self._calculate_confidence_interval(bottom5_values)
                bottom5_reliability = self._calculate_reliability_score(len(bottom5_values), 'defense_ranking')
                
                split_stats[f"{stat_type}_vs_bottom5"] = SplitStats(
                    category="vs_bottom_5_defenses",
                    mean_value=bottom5_mean,
                    std_dev=bottom5_std,
                    sample_size=len(bottom5_values),
                    confidence_interval_95=bottom5_ci,
                    confidence_interval_90=self._calculate_confidence_interval(bottom5_values, confidence_level=0.90),
                    coefficient_of_variation=bottom5_std / bottom5_mean if bottom5_mean > 0 else 0,
                    reliability_score=bottom5_reliability,
                    min_sample_size=self.min_sample_sizes['defense_ranking']
                )
            
            # Middle defenses
            if len(middle_defenses) > 0:
                middle_values = middle_defenses[stat_type].dropna()
                middle_mean = middle_values.mean()
                middle_std = middle_values.std()
                middle_ci = self._calculate_confidence_interval(middle_values)
                middle_reliability = self._calculate_reliability_score(len(middle_values), 'defense_ranking')
                
                split_stats[f"{stat_type}_vs_middle"] = SplitStats(
                    category="vs_middle_defenses",
                    mean_value=middle_mean,
                    std_dev=middle_std,
                    sample_size=len(middle_values),
                    confidence_interval_95=middle_ci,
                    confidence_interval_90=self._calculate_confidence_interval(middle_values, confidence_level=0.90),
                    coefficient_of_variation=middle_std / middle_mean if middle_mean > 0 else 0,
                    reliability_score=middle_reliability,
                    min_sample_size=self.min_sample_sizes['defense_ranking']
                )
                
        return split_stats
    
    def calculate_back_to_back_impact(
        self, 
        player_stats: pd.DataFrame,
        game_schedule: pd.DataFrame
    ) -> Dict[str, SplitStats]:
        """
        Calculate performance impact in back-to-back games.
        
        Args:
            player_stats: DataFrame with player game logs
            game_schedule: DataFrame with game schedule for rest day calculation
            
        Returns:
            Dictionary of back-to-back impact statistics
        """
        # Calculate rest days for each game
        player_stats_with_rest = self._add_rest_days(player_stats, game_schedule)
        
        # Categorize games by rest
        b2b_games = player_stats_with_rest[player_stats_with_rest['rest_days'] == 1]
        normal_rest = player_stats_with_rest[player_stats_with_rest['rest_days'] >= 2]
        no_rest = player_stats_with_rest[player_stats_with_rest['rest_days'] == 0]
        
        split_stats = {}
        stat_columns = [col for col in player_stats.columns 
                       if col in ['points', 'assists', 'rebounds', 'steals', 'blocks', 'turnovers', 'minutes']]
        
        for stat_type in stat_columns:
            # Back-to-back games
            if len(b2b_games) > 0:
                b2b_values = b2b_games[stat_type].dropna()
                b2b_mean = b2b_values.mean()
                b2b_std = b2b_values.std()
                b2b_ci = self._calculate_confidence_interval(b2b_values)
                b2b_reliability = self._calculate_reliability_score(len(b2b_values), 'back_to_back')
                
                split_stats[f"{stat_type}_back_to_back"] = SplitStats(
                    category="back_to_back",
                    mean_value=b2b_mean,
                    std_dev=b2b_std,
                    sample_size=len(b2b_values),
                    confidence_interval_95=b2b_ci,
                    confidence_interval_90=self._calculate_confidence_interval(b2b_values, confidence_level=0.90),
                    coefficient_of_variation=b2b_std / b2b_mean if b2b_mean > 0 else 0,
                    reliability_score=b2b_reliability,
                    min_sample_size=self.min_sample_sizes['back_to_back']
                )
            
            # No rest games
            if len(no_rest) > 0:
                no_rest_values = no_rest[stat_type].dropna()
                no_rest_mean = no_rest_values.mean()
                no_rest_std = no_rest_values.std()
                no_rest_ci = self._calculate_confidence_interval(no_rest_values)
                no_rest_reliability = self._calculate_reliability_score(len(no_rest_values), 'rest_days')
                
                split_stats[f"{stat_type}_no_rest"] = SplitStats(
                    category="no_rest",
                    mean_value=no_rest_mean,
                    std_dev=no_rest_std,
                    sample_size=len(no_rest_values),
                    confidence_interval_95=no_rest_ci,
                    confidence_interval_90=self._calculate_confidence_interval(no_rest_values, confidence_level=0.90),
                    coefficient_of_variation=no_rest_std / no_rest_mean if no_rest_mean > 0 else 0,
                    reliability_score=no_rest_reliability,
                    min_sample_size=self.min_sample_sizes['rest_days']
                )
            
            # Normal rest games
            if len(normal_rest) > 0:
                normal_values = normal_rest[stat_type].dropna()
                normal_mean = normal_values.mean()
                normal_std = normal_values.std()
                normal_ci = self._calculate_confidence_interval(normal_values)
                normal_reliability = self._calculate_reliability_score(len(normal_values), 'rest_days')
                
                split_stats[f"{stat_type}_normal_rest"] = SplitStats(
                    category="normal_rest",
                    mean_value=normal_mean,
                    std_dev=normal_std,
                    sample_size=len(normal_values),
                    confidence_interval_95=normal_ci,
                    confidence_interval_90=self._calculate_confidence_interval(normal_values, confidence_level=0.90),
                    coefficient_of_variation=normal_std / normal_mean if normal_mean > 0 else 0,
                    reliability_score=normal_reliability,
                    min_sample_size=self.min_sample_sizes['rest_days']
                )
                
        return split_stats
    
    def calculate_rest_days_effect(
        self, 
        player_stats: pd.DataFrame,
        game_schedule: pd.DataFrame
    ) -> Dict[str, Dict[str, SplitStats]]:
        """
        Calculate detailed effect of rest days (0,1,2,3+ days) on performance.
        
        Args:
            player_stats: DataFrame with player game logs
            game_schedule: DataFrame with game schedule
            
        Returns:
            Dictionary of rest day effect statistics by category
        """
        # Add rest days to player stats
        player_stats_with_rest = self._add_rest_days(player_stats, game_schedule)
        
        # Categorize by rest days
        rest_categories = {
            'zero_days': player_stats_with_rest[player_stats_with_rest['rest_days'] == 0],
            'one_day': player_stats_with_rest[player_stats_with_rest['rest_days'] == 1],
            'two_days': player_stats_with_rest[player_stats_with_rest['rest_days'] == 2],
            'three_plus_days': player_stats_with_rest[player_stats_with_rest['rest_days'] >= 3]
        }
        
        stat_columns = [col for col in player_stats.columns 
                       if col in ['points', 'assists', 'rebounds', 'steals', 'blocks', 'turnovers', 'minutes']]
        
        rest_effect_stats = {}
        
        for rest_category, games in rest_categories.items():
            if len(games) == 0:
                continue
                
            category_stats = {}
            
            for stat_type in stat_columns:
                stat_values = games[stat_type].dropna()
                
                if len(stat_values) == 0:
                    continue
                    
                mean_value = stat_values.mean()
                std_dev = stat_values.std()
                ci_95 = self._calculate_confidence_interval(stat_values)
                ci_90 = self._calculate_confidence_interval(stat_values, confidence_level=0.90)
                reliability = self._calculate_reliability_score(len(stat_values), 'rest_days')
                
                category_stats[stat_type] = SplitStats(
                    category=rest_category,
                    mean_value=mean_value,
                    std_dev=std_dev,
                    sample_size=len(stat_values),
                    confidence_interval_95=ci_95,
                    confidence_interval_90=ci_90,
                    coefficient_of_variation=std_dev / mean_value if mean_value > 0 else 0,
                    reliability_score=reliability,
                    min_sample_size=self.min_sample_sizes['rest_days']
                )
            
            if category_stats:
                rest_effect_stats[rest_category] = category_stats
        
        return rest_effect_stats
    
    def calculate_fantasy_projection_with_context(
        self,
        player_stats: pd.DataFrame,
        upcoming_opponent: str,
        is_home: bool,
        rest_days: int,
        game_schedule: pd.DataFrame,
        defense_rankings: pd.DataFrame = None
    ) -> Dict[str, Any]:
        """
        Calculate fantasy projection incorporating all matchup contexts.
        
        Args:
            player_stats: Historical player statistics
            upcoming_opponent: Opponent team ID
            is_home: Whether playing at home
            rest_days: Number of rest days
            game_schedule: Game schedule for context
            defense_rankings: Team defense rankings
            
        Returns:
            Comprehensive fantasy projection with confidence intervals
        """
        projections = {}
        stat_columns = ['points', 'assists', 'rebounds', 'steals', 'blocks', 'turnovers']
        
        for stat_type in stat_columns:
            if stat_type not in player_stats.columns:
                continue
                
            # Base projection (overall average)
            base_projection = player_stats[stat_type].mean()
            base_std = player_stats[stat_type].std()
            
            # Adjust for rest days
            rest_adjusted_projection = self._adjust_for_rest_days(
                base_projection, stat_type, rest_days
            )
            
            # Adjust for home/away
            home_away_adjusted = self._adjust_for_home_away(
                rest_adjusted_projection, stat_type, is_home
            )
            
            # Adjust for opponent defense (if available)
            if defense_rankings is not None:
                defense_adjusted = self._adjust_for_defense(
                    home_away_adjusted, stat_type, upcoming_opponent, defense_rankings
                )
            else:
                defense_adjusted = home_away_adjusted
            
            # Calculate confidence interval
            projection_std = base_std * self._get_context_variance_multiplier(stat_type, rest_days, is_home)
            confidence_interval = (
                defense_adjusted - 1.96 * projection_std,
                defense_adjusted + 1.96 * projection_std
            )
            
            # Calculate reliability
            sample_size = len(player_stats)
            reliability = self._calculate_reliability_score(sample_size, 'overall')
            
            projections[stat_type] = {
                'projected_value': defense_adjusted,
                'confidence_interval': confidence_interval,
                'reliability_score': reliability,
                'sample_size': sample_size,
                'base_projection': base_projection,
                'rest_adjustment': rest_adjusted_projection - base_projection,
                'home_away_adjustment': home_away_adjusted - rest_adjusted_projection,
                'defense_adjustment': defense_adjusted - home_away_adjusted if defense_rankings is not None else 0
            }
        
        return {
            'projections': projections,
            'context': {
                'opponent': upcoming_opponent,
                'is_home': is_home,
                'rest_days': rest_days,
                'analysis_date': datetime.now().isoformat()
            }
        }
    
    def _calculate_confidence_interval(
        self, 
        data: pd.Series, 
        confidence_level: float = None
    ) -> Tuple[float, float]:
        """Calculate confidence interval for a data series."""
        if confidence_level is None:
            confidence_level = self.confidence_level
            
        if len(data) == 0:
            return (0.0, 0.0)
            
        mean = data.mean()
        std_err = data.sem()  # Standard error of the mean
        
        # Get critical value from t-distribution
        if len(data) > 1:
            alpha = 1 - confidence_level
            t_critical = stats.t.ppf(1 - alpha/2, len(data) - 1)
            margin_error = t_critical * std_err
        else:
            margin_error = 0.0
            
        return (mean - margin_error, mean + margin_error)
    
    def _calculate_reliability_score(self, sample_size: int, category: str) -> float:
        """
        Calculate reliability score based on sample size and category.
        
        Returns a score from 0.0 to 1.0 where 1.0 is highly reliable.
        """
        min_size = self.min_sample_sizes.get(category, 10)
        
        if sample_size >= min_size * 2:
            return 1.0
        elif sample_size >= min_size:
            return 0.8 + (sample_size - min_size) / min_size * 0.2
        elif sample_size >= min_size * 0.5:
            return 0.5 + (sample_size - min_size * 0.5) / (min_size * 0.5) * 0.3
        else:
            return sample_size / (min_size * 0.5) * 0.5
    
    def _add_rest_days(self, player_stats: pd.DataFrame, game_schedule: pd.DataFrame) -> pd.DataFrame:
        """Add rest days column to player stats."""
        # This is a simplified version - in practice, you'd need more sophisticated logic
        # to calculate actual rest days based on team schedules
        
        # For demonstration, we'll add random rest days
        # In production, this would calculate actual rest days from schedule
        np.random.seed(42)  # For reproducible results
        player_stats = player_stats.copy()
        player_stats['rest_days'] = np.random.choice([0, 1, 2, 3, 4], size=len(player_stats), p=[0.1, 0.2, 0.3, 0.25, 0.15])
        
        return player_stats
    
    def _adjust_for_rest_days(self, base_projection: float, stat_type: str, rest_days: int) -> float:
        """Adjust projection based on rest days."""
        # These are example adjustments - in practice, use historical data
        rest_adjustments = {
            0: {'points': -0.15, 'assists': -0.10, 'rebounds': -0.12, 'minutes': -0.08},
            1: {'points': -0.05, 'assists': -0.03, 'rebounds': -0.04, 'minutes': -0.02},
            2: {'points': 0.02, 'assists': 0.01, 'rebounds': 0.01, 'minutes': 0.01},
            3: {'points': 0.05, 'assists': 0.03, 'rebounds': 0.02, 'minutes': 0.02}
        }
        
        adjustment = rest_adjustments.get(rest_days, {}).get(stat_type, 0.0)
        return base_projection * (1 + adjustment)
    
    def _adjust_for_home_away(self, projection: float, stat_type: str, is_home: bool) -> float:
        """Adjust projection for home/away factor."""
        # Example home court advantage
        home_advantages = {
            'points': 0.08,
            'assists': 0.05,
            'rebounds': 0.06,
            'minutes': 0.03
        }
        
        advantage = home_advantages.get(stat_type, 0.0)
        return projection * (1 + advantage if is_home else 1 - advantage * 0.5)
    
    def _adjust_for_defense(
        self, 
        projection: float, 
        stat_type: str, 
        opponent: str, 
        defense_rankings: pd.DataFrame
    ) -> float:
        """Adjust projection based on opponent's defensive ranking."""
        # Find opponent's defensive rank
        opponent_rank = defense_rankings[defense_rankings['team_id'] == opponent]['defense_rank'].iloc[0] if len(defense_rankings[defense_rankings['team_id'] == opponent]) > 0 else 15
        
        # Calculate adjustment based on rank
        # Lower rank = better defense = negative adjustment
        # Higher rank = worse defense = positive adjustment
        avg_rank = defense_rankings['defense_rank'].mean()
        rank_diff = opponent_rank - avg_rank
        
        # Defense adjustments (these would be calibrated with historical data)
        defense_multipliers = {
            'points': 1 - (rank_diff / 30) * 0.1,  # ±10% based on rank
            'assists': 1 - (rank_diff / 30) * 0.08,
            'rebounds': 1 - (rank_diff / 30) * 0.09
        }
        
        multiplier = defense_multipliers.get(stat_type, 1.0)
        return projection * multiplier
    
    def _get_context_variance_multiplier(self, stat_type: str, rest_days: int, is_home: bool) -> float:
        """Get variance multiplier based on context."""
        base_multiplier = 1.0
        
        # Rest days affect variance
        if rest_days == 0:
            base_multiplier *= 1.2  # Higher variance with no rest
        elif rest_days == 1:
            base_multiplier *= 1.1
        
        # Home games typically have lower variance
        if is_home:
            base_multiplier *= 0.9
        
        return base_multiplier


class BettingAnalysisTool:
    """Tool for betting-specific matchup analysis."""
    
    def __init__(self, matchup_calculator: MatchupStatsCalculator):
        self.calculator = matchup_calculator
    
    def calculate_betting_edges(
        self,
        player_stats: pd.DataFrame,
        market_lines: Dict[str, float],
        context: Dict[str, Any],
        game_schedule: pd.DataFrame = None,
        defense_rankings: pd.DataFrame = None
    ) -> Dict[str, Any]:
        """
        Calculate betting edges based on matchup analysis.
        
        Args:
            player_stats: Historical player statistics
            market_lines: Current market lines for various props
            context: Game context (opponent, home/away, rest days, etc.)
            game_schedule: Game schedule for context (optional)
            defense_rankings: Team defense rankings (optional)
            
        Returns:
            Betting edge analysis
        """
        projections = self.calculator.calculate_fantasy_projection_with_context(
            player_stats=player_stats,
            upcoming_opponent=context['opponent'],
            is_home=context['is_home'],
            rest_days=context['rest_days'],
            game_schedule=game_schedule,
            defense_rankings=defense_rankings
        )
        
        edges = {}
        
        for prop_type, market_line in market_lines.items():
            if prop_type in projections['projections']:
                projected_value = projections['projections'][prop_type]['projected_value']
                confidence_interval = projections['projections'][prop_type]['confidence_interval']
                reliability = projections['projections'][prop_type]['reliability_score']
                
                # Calculate edge
                edge = projected_value - market_line
                
                # Calculate expected value based on confidence intervals
                lower_bound = confidence_interval[0]
                upper_bound = confidence_interval[1]
                
                # Simple EV calculation (could be more sophisticated)
                ev_multiplier = 1.0
                if edge > 0:
                    ev_multiplier = reliability  # Reduce EV based on reliability
                elif edge < 0:
                    ev_multiplier = reliability * 0.5  # Less penalty for negative edges
                
                edges[prop_type] = {
                    'projected_value': projected_value,
                    'market_line': market_line,
                    'raw_edge': edge,
                    'adjusted_edge': edge * ev_multiplier,
                    'confidence_interval': confidence_interval,
                    'reliability': reliability,
                    'confidence_level': 0.95,
                    'kelly_criterion': self._calculate_kelly_criterion(projected_value, market_line, edge) if edge > 0 else 0
                }
        
        return {
            'edges': edges,
            'overall_confidence': np.mean([edge['reliability'] for edge in edges.values()]),
            'recommended_bets': [prop for prop, edge in edges.items() if edge['adjusted_edge'] > 0.5]
        }
    
    def _calculate_kelly_criterion(self, projected_value: float, market_line: float, edge: float) -> float:
        """Calculate Kelly Criterion for bet sizing."""
        # Simplified Kelly calculation
        # In practice, you'd need actual win probabilities
        
        if edge <= 0:
            return 0.0
        
        # Assume fair odds based on market line
        implied_probability = 1 / (market_line + 1)  # Simplified conversion
        
        # Estimate true probability based on projection
        true_probability = projected_value / (market_line + projected_value)
        
        if true_probability <= implied_probability:
            return 0.0
        
        # Kelly formula: f = (bp - q) / b
        # Where b = odds, p = true probability, q = false probability
        b = market_line
        p = true_probability
        q = 1 - p
        
        kelly_fraction = (b * p - q) / b
        
        # Cap Kelly at reasonable maximum (e.g., 5% of bankroll)
        return min(max(kelly_fraction, 0), 0.05)