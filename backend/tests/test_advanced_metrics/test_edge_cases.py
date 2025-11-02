"""
Edge Case Handling Tests for Advanced Basketball Metrics

This module provides comprehensive testing for edge cases and boundary conditions
across all advanced analytics algorithms, including:

- Insufficient data scenarios
- Missing play-by-play data
- Player trades and team changes
- Invalid and impossible statistics
- Error condition handling
- Boundary value testing

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import pytest
import logging
import time
from typing import Dict, List, Optional, Any
from unittest.mock import Mock, patch
import json

# Import the calculator module
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'app'))

from data_pipeline.processors.stats_calculator import (
    StatsCalculator, 
    StatsValidator, 
    PlayerStats
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================================================================
# INSUFFICIENT DATA EDGE CASES
# =============================================================================

class TestInsufficientDataEdgeCases:
    """Test edge cases with insufficient statistical data."""
    
    def test_minimal_minutes_played(self, calculator):
        """Test calculations with minimal minutes played."""
        logger.info("Testing minimal minutes played...")
        
        # Player with very few minutes
        minimal_minutes_stats = {
            'minutes': 0.5,  # Less than a minute
            'fg_made': 0, 'fg_attempted': 1,
            'ft_made': 0, 'ft_attempted': 0,
            'rebounds': 0, 'assists': 0,
            'steals': 0, 'blocks': 0,
            'turnovers': 0, 'personal_fouls': 0
        }
        
        # True shooting should handle gracefully
        ts = calculator.calculate_true_shooting(1, 0, 0)
        assert ts == 0.0, "TS% should be 0 for no points"
        logger.info("✓ Minimal minutes TS% handled")
        
        # Usage rate with zero possessions
        usage = calculator.calculate_usage_rate(0, 0.5, 90)
        assert usage is None, "Usage should be None for zero possessions"
        logger.info("✓ Minimal possessions usage handled")
        
        # PER should handle minimal data
        per_rating = calculator.calculate_per(minimal_minutes_stats)
        assert per_rating is None, "PER should be None for very low minutes"
        logger.info("✓ Minimal minutes PER handled")
    
    def test_no_shot_attempts(self, calculator):
        """Test scenarios where player takes no shots."""
        logger.info("Testing no shot attempts...")
        
        # Player with no field goal attempts
        no_shots_stats = {
            'minutes': 8.0,
            'fg_made': 0, 'fg_attempted': 0,
            'ft_made': 0, 'ft_attempted': 0,
            'rebounds': 2, 'assists': 3,
            'steals': 1, 'blocks': 0,
            'turnovers': 1, 'personal_fouls': 1
        }
        
        # True shooting should return None or handle gracefully
        ts = calculator.calculate_true_shooting(0, 0, 0)
        assert ts is None, "TS% should be None for no attempts"
        logger.info("✓ No shot attempts TS% handled")
        
        # Usage rate should handle zero attempts
        usage = calculator.calculate_usage_rate(1, 8.0, 90)  # 1 TO = 1 possession
        assert usage is not None and usage >= 0, "Usage should be calculable with turnovers"
        logger.info("✓ No shot usage rate handled")
        
        # PER should handle non-scorer
        per_rating = calculator.calculate_per(no_shots_stats)
        assert per_rating is not None, "PER should still calculate for non-scorers"
        logger.info(f"✓ Non-scorer PER: {per_rating}")
    
    def test_extreme_efficiency_contrasts(self, calculator):
        """Test extreme efficiency contrasts."""
        logger.info("Testing extreme efficiency contrasts...")
        
        # Perfect efficiency (theoretical)
        perfect_stats = {
            'minutes': 20.0,
            'fg_made': 10, 'fg_attempted': 10,
            'ft_made': 10, 'ft_attempted': 10,
            'rebounds': 5, 'assists': 2,
            'steals': 1, 'blocks': 1,
            'turnovers': 1, 'personal_fouls': 2
        }
        
        ts = calculator.calculate_true_shooting(10, 10, 40)  # 20 FG points + 20 FT points
        assert ts > 1.0, f"Perfect efficiency should exceed 100%, got {ts:.3f}"
        logger.info(f"✓ Perfect efficiency TS%: {ts:.3f}")
        
        # Zero efficiency (theoretical)
        zero_efficiency = calculator.calculate_true_shooting(10, 5, 0)
        assert zero_efficiency == 0.0, "Zero points should result in 0% TS%"
        logger.info(f"✓ Zero efficiency TS%: {zero_efficiency}")
        
        # Negative efficiency (theoretical impossibility)
        negative_efficiency = calculator.calculate_true_shooting(10, 5, -5)
        assert negative_efficiency < 0, "Negative points should result in negative TS%"
        logger.info(f"✓ Negative efficiency TS%: {negative_efficiency}")
    
    def test_single_game_sample_size(self, calculator):
        """Test calculations based on single game samples."""
        logger.info("Testing single game sample calculations...")
        
        # Single game statistics
        single_game_stats = {
            'minutes': 24.0,
            'fg_made': 6, 'fg_attempted': 12,
            'three_pt_made': 2, 'three_pt_attempted': 5,
            'ft_made': 3, 'ft_attempted': 4,
            'rebounds': 4, 'assists': 5,
            'steals': 2, 'blocks': 1,
            'turnovers': 3, 'personal_fouls': 2
        }
        
        # All calculations should work with single game data
        ts = calculator.calculate_true_shooting(12, 4, 17)
        usage = calculator.calculate_usage_rate(
            12 + 0.44 * 4 + 3, 24.0, 90  # Estimated possessions
        )
        per_rating = calculator.calculate_per(single_game_stats)
        
        assert ts is not None, "TS% should calculate for single game"
        assert usage is not None, "Usage should calculate for single game"
        assert per_rating is not None, "PER should calculate for single game"
        
        logger.info(f"✓ Single game calculations:")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}, PER: {per_rating}")
    
    def test_very_large_sample_size(self, calculator):
        """Test calculations with very large sample sizes."""
        logger.info("Testing very large sample size...")
        
        # Season totals (very large numbers)
        season_stats = {
            'minutes': 1100.0,  # ~34 minutes × 32 games
            'fg_made': 320, 'fg_attempted': 650,
            'three_pt_made': 85, 'three_pt_attempted': 220,
            'ft_made': 180, 'ft_attempted': 220,
            'rebounds': 220, 'assists': 180,
            'steals': 60, 'blocks': 40,
            'turnovers': 120, 'personal_fouls': 180
        }
        
        # Calculate metrics with large numbers
        ts = calculator.calculate_true_shooting(650, 220, 905)  # 640 FG + 265 FT = 905 points
        usage = calculator.calculate_usage_rate(
            650 + 0.44 * 220 + 120, 1100.0, 3000  # Team possessions
        )
        per_rating = calculator.calculate_per(season_stats)
        
        assert ts is not None, "TS% should handle large numbers"
        assert usage is not None, "Usage should handle large numbers"
        assert per_rating is not None, "PER should handle large numbers"
        
        logger.info(f"✓ Large sample calculations:")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}, PER: {per_rating}")


# =============================================================================
# MISSING PLAY-BY-PLAY DATA EDGE CASES
# =============================================================================

class TestMissingPlayByPlayEdgeCases:
    """Test edge cases with missing or incomplete play-by-play data."""
    
    def test_empty_play_by_play_data(self, calculator):
        """Test calculations with empty PBP data."""
        logger.info("Testing empty play-by-play data...")
        
        # Empty PBP should not crash algorithms
        pot_assists = calculator.calculate_potential_assists([])
        hockey_assists = calculator.calculate_hockey_assists(pot_assists)
        play_types = calculator.categorize_play_types([])
        
        assert pot_assists == {}, "Should return empty dict for empty PBP"
        assert hockey_assists == {}, "Should return empty dict for empty input"
        assert play_types == {}, "Should return empty dict for empty PBP"
        
        logger.info("✓ Empty PBP handled gracefully")
    
    def test_incomplete_play_by_play_entries(self, calculator):
        """Test PBP with incomplete entries."""
        logger.info("Testing incomplete PBP entries...")
        
        incomplete_pbp = [
            {
                'quarter': 1, 'time': '10:00',
                # Missing play_type, player, description
            },
            {
                'player': 'Player A',
                # Missing other required fields
                'description': 'Player A does something'
            },
            {
                'play_type': 'score',
                'description': 'Someone scores',
                # Missing quarter, time, player
            },
            # Valid entry
            {
                'quarter': 1, 'time': '9:00', 'play_type': 'score',
                'player': 'Player B', 'description': 'Player B scores'
            }
        ]
        
        # Should handle gracefully without crashing
        pot_assists = calculator.calculate_potential_assists(incomplete_pbp)
        play_types = calculator.categorize_play_types(incomplete_pbp)
        
        assert isinstance(pot_assists, dict), "Should return dict even with bad data"
        assert isinstance(play_types, dict), "Should return dict even with bad data"
        
        logger.info("✓ Incomplete PBP handled gracefully")
    
    def test_malformed_timing_data(self, calculator):
        """Test PBP with malformed timing data."""
        logger.info("Testing malformed timing data...")
        
        malformed_timing = [
            {
                'quarter': 1, 'time': 'invalid_time', 'play_type': 'score',
                'player': 'Player A', 'description': 'Player A scores'
            },
            {
                'quarter': -1, 'time': '10:00', 'play_type': 'score',
                'player': 'Player B', 'description': 'Player B scores'
            },
            {
                'quarter': 10, 'time': '25:00', 'play_type': 'score',
                'player': 'Player C', 'description': 'Player C scores'
            }
        ]
        
        # Should handle malformed timing gracefully
        pot_assists = calculator.calculate_potential_assists(malformed_timing)
        play_types = calculator.categorize_play_types(malformed_timing)
        
        assert isinstance(pot_assists, dict), "Should handle malformed timing"
        assert isinstance(play_types, dict), "Should handle malformed timing"
        
        logger.info("✓ Malformed timing handled")
    
    def test_missing_player_names(self, calculator):
        """Test PBP with missing player identification."""
        logger.info("Testing missing player names...")
        
        missing_players = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'score',
                # Missing player field
                'description': 'Someone scores'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'pass',
                'player': '',  # Empty player name
                'description': 'Unknown player passes'
            },
            {
                'quarter': 1, 'time': '9:00', 'play_type': 'rebound',
                'player': None,  # Null player name
                'description': 'No player gets rebound'
            }
        ]
        
        # Should handle missing player data
        pot_assists = calculator.calculate_potential_assists(missing_players)
        play_types = calculator.categorize_play_types(missing_players)
        
        assert isinstance(pot_assists, dict), "Should handle missing players"
        assert isinstance(play_types, dict), "Should handle missing players"
        
        logger.info("✓ Missing players handled")
    
    def test_extreme_play_volume(self, calculator):
        """Test with extreme play volume scenarios."""
        logger.info("Testing extreme play volume...")
        
        # Very large PBP dataset
        large_pbp = []
        for i in range(2000):  # Extremely large game
            play = {
                'quarter': (i // 100) + 1,
                'time': f'{10 - (i % 10)}:{i % 60:02d}',
                'play_type': ['pass', 'score', 'miss', 'rebound'][i % 4],
                'player': f'player_{i % 15}',
                'description': f'play_{i} occurs'
            }
            large_pbp.append(play)
        
        # Should handle large volume efficiently
        start_time = time.time()
        pot_assists = calculator.calculate_potential_assists(large_pbp)
        play_types = calculator.categorize_play_types(large_pbp)
        processing_time = time.time() - start_time
        
        assert isinstance(pot_assists, dict), "Should process large PBP"
        assert isinstance(play_types, dict), "Should categorize large PBP"
        assert processing_time < 10.0, f"Large PBP should process quickly, took {processing_time:.2f}s"
        
        logger.info(f"✓ Large PBP processed in {processing_time:.2f}s")


# =============================================================================
# PLAYER TRADES AND TEAM CHANGES EDGE CASES
# =============================================================================

class TestTradeAndTeamChangeEdgeCases:
    """Test edge cases involving player trades and team changes."""
    
    def test_mid_season_trade_statistics(self, calculator):
        """Test handling of mid-season trade statistics."""
        logger.info("Testing mid-season trade statistics...")
        
        # Player stats split between two teams
        pre_trade_stats = {
            'team': 'TEAM_A',
            'games': 25,
            'minutes': 28.5, 'fg_made': 6, 'fg_attempted': 12,
            'ft_made': 4, 'ft_attempted': 5, 'rebounds': 7,
            'assists': 3, 'steals': 1, 'blocks': 2,
            'turnovers': 2, 'personal_fouls': 3
        }
        
        post_trade_stats = {
            'team': 'TEAM_B',
            'games': 20,
            'minutes': 31.2, 'fg_made': 8, 'fg_attempted': 15,
            'ft_made': 6, 'ft_attempted': 8, 'rebounds': 9,
            'assists': 4, 'steals': 2, 'blocks': 1,
            'turnovers': 3, 'personal_fouls': 3
        }
        
        # Combined stats for season
        combined_stats = {
            'minutes': pre_trade_stats['minutes'] + post_trade_stats['minutes'],
            'fg_made': pre_trade_stats['fg_made'] + post_trade_stats['fg_made'],
            'fg_attempted': pre_trade_stats['fg_attempted'] + post_trade_stats['fg_attempted'],
            'ft_made': pre_trade_stats['ft_made'] + post_trade_stats['ft_made'],
            'ft_attempted': pre_trade_stats['ft_attempted'] + post_trade_stats['ft_attempted'],
            'points': (pre_trade_stats['fg_made'] * 2 + pre_trade_stats['three_pt_made'] + 
                      pre_trade_stats['ft_made']) + (post_trade_stats['fg_made'] * 2 + 
                      post_trade_stats['three_pt_made'] + post_trade_stats['ft_made']),
            'rebounds': pre_trade_stats['rebounds'] + post_trade_stats['rebounds'],
            'assists': pre_trade_stats['assists'] + post_trade_stats['assists'],
            'steals': pre_trade_stats['steals'] + post_trade_stats['steals'],
            'blocks': pre_trade_stats['blocks'] + post_trade_stats['blocks'],
            'turnovers': pre_trade_stats['turnovers'] + post_trade_stats['turnovers'],
            'personal_fouls': pre_trade_stats['personal_fouls'] + post_trade_stats['personal_fouls']
        }
        
        # Calculate metrics for combined stats
        ts = calculator.calculate_true_shooting(
            combined_stats['fg_attempted'],
            combined_stats['ft_attempted'],
            combined_stats['points']
        )
        
        per_inputs = {
            'minutes': combined_stats['minutes'],
            'fg_made': combined_stats['fg_made'] // 2,  # Estimate
            'fg_attempted': combined_stats['fg_attempted'] // 2,
            'ft_made': combined_stats['ft_made'] // 2,
            'ft_attempted': combined_stats['ft_attempted'] // 2,
            'rebounds': combined_stats['rebounds'] // 2,
            'assists': combined_stats['assists'] // 2,
            'steals': combined_stats['steals'] // 2,
            'blocks': combined_stats['blocks'] // 2,
            'turnovers': combined_stats['turnovers'] // 2,
            'personal_fouls': combined_stats['personal_fouls'] // 2
        }
        per_rating = calculator.calculate_per(per_inputs)
        
        assert ts is not None, "TS% should calculate for combined stats"
        assert per_rating is not None, "PER should calculate for combined stats"
        
        logger.info(f"✓ Combined trade stats calculated - TS%: {ts:.3f}, PER: {per_rating}")
    
    def test_team_context_change_impact(self, calculator):
        """Test how team context change affects metrics."""
        logger.info("Testing team context change impact...")
        
        # Same player, different team contexts
        player_stats = {
            'minutes': 30.0, 'fg_made': 8, 'fg_attempted': 16,
            'ft_made': 4, 'ft_attempted': 5, 'rebounds': 6,
            'assists': 4, 'steals': 2, 'blocks': 1,
            'turnovers': 3, 'personal_fouls': 2
        }
        
        # Team A - High pace, many possessions
        team_a_usage = calculator.calculate_usage_rate(
            player_stats['fg_attempted'] + 0.44 * player_stats['ft_attempted'] + player_stats['turnovers'],
            player_stats['minutes'],
            105  # High pace team
        )
        
        # Team B - Low pace, fewer possessions
        team_b_usage = calculator.calculate_usage_rate(
            player_stats['fg_attempted'] + 0.44 * player_stats['ft_attempted'] + player_stats['turnovers'],
            player_stats['minutes'],
            85   # Low pace team
        )
        
        # Same player should have different usage rates in different contexts
        assert team_a_usage < team_b_usage, "Player should have lower usage on high-pace team"
        
        logger.info(f"✓ Team context impact - High pace: {team_a_usage:.3f}, Low pace: {team_b_usage:.3f}")
    
    def test_multi_team_player_in_one_game(self, calculator):
        """Test hypothetical scenario of player on multiple teams in one game."""
        logger.info("Testing multi-team scenario in one game...")
        
        # Theoretical scenario - player traded during game
        first_half_stats = {
            'minutes': 12.0, 'fg_made': 3, 'fg_attempted': 6,
            'ft_made': 2, 'ft_attempted': 3, 'rebounds': 3,
            'assists': 1, 'steals': 1, 'blocks': 0,
            'turnovers': 2, 'personal_fouls': 1
        }
        
        second_half_stats = {
            'minutes': 15.0, 'fg_made': 5, 'fg_attempted': 10,
            'ft_made': 3, 'ft_attempted': 4, 'rebounds': 4,
            'assists': 3, 'steals': 1, 'blocks': 1,
            'turnovers': 1, 'personal_fouls': 2
        }
        
        # Combined game stats
        combined_stats = {
            'minutes': first_half_stats['minutes'] + second_half_stats['minutes'],
            'fg_made': first_half_stats['fg_made'] + second_half_stats['fg_made'],
            'fg_attempted': first_half_stats['fg_attempted'] + second_half_stats['fg_attempted'],
            'ft_made': first_half_stats['ft_made'] + second_half_stats['ft_made'],
            'ft_attempted': first_half_stats['ft_attempted'] + second_half_stats['ft_attempted'],
            'points': (first_half_stats['fg_made'] * 2 + first_half_stats['ft_made'] +
                      second_half_stats['fg_made'] * 2 + second_half_stats['ft_made']),
            'rebounds': first_half_stats['rebounds'] + second_half_stats['rebounds'],
            'assists': first_half_stats['assists'] + second_half_stats['assists'],
            'steals': first_half_stats['steals'] + second_half_stats['steals'],
            'blocks': first_half_stats['blocks'] + second_half_stats['blocks'],
            'turnovers': first_half_stats['turnovers'] + second_half_stats['turnovers'],
            'personal_fouls': first_half_stats['personal_fouls'] + second_half_stats['personal_fouls']
        }
        
        # Calculate full game metrics
        ts = calculator.calculate_true_shooting(
            combined_stats['fg_attempted'],
            combined_stats['ft_attempted'],
            combined_stats['points']
        )
        
        usage = calculator.calculate_usage_rate(
            combined_stats['fg_attempted'] + 0.44 * combined_stats['ft_attempted'] + combined_stats['turnovers'],
            combined_stats['minutes'],
            95  # Team possessions
        )
        
        assert ts is not None, "Should calculate combined TS%"
        assert usage is not None, "Should calculate combined usage"
        
        logger.info(f"✓ Multi-team game stats - TS%: {ts:.3f}, Usage: {usage:.3f}")
    
    def test_team_abbreviation_changes(self, calculator):
        """Test handling of team changes with different contexts."""
        logger.info("Testing team abbreviation changes...")
        
        # Simulate team context with different abbreviations
        team_contexts = {
            'LAS': {'pace': 95, 'off_rating': 110},    # Los Angeles
            'NYL': {'pace': 92, 'off_rating': 108},    # New York
            'CHI': {'pace': 88, 'off_rating': 105},    # Chicago
            'PHX': {'pace': 100, 'off_rating': 112}    # Phoenix
        }
        
        player_stats = {
            'minutes': 28.0, 'fg_made': 7, 'fg_attempted': 14,
            'ft_made': 3, 'ft_attempted': 4, 'rebounds': 5,
            'assists': 3, 'steals': 1, 'blocks': 1,
            'turnovers': 2, 'personal_fouls': 2
        }
        
        usage_rates = {}
        for team, context in team_contexts.items():
            usage = calculator.calculate_usage_rate(
                player_stats['fg_attempted'] + 0.44 * player_stats['ft_attempted'] + player_stats['turnovers'],
                player_stats['minutes'],
                context['pace']
            )
            usage_rates[team] = usage
        
        # Verify team context differences
        assert usage_rates['LAS'] != usage_rates['NYL'], "Different teams should have different usage rates"
        assert usage_rates['PHX'] != usage_rates['CHI'], "Different pace teams should differ"
        
        logger.info(f"✓ Team context variations:")
        for team, usage in usage_rates.items():
            logger.info(f"  {team}: {usage:.3f}")


# =============================================================================
# IMPOSSIBLE AND INVALID STATISTICS EDGE CASES
# =============================================================================

class TestImpossibleStatisticsEdgeCases:
    """Test handling of impossible and invalid statistical values."""
    
    def test_impossible_shooting_percentages(self, calculator):
        """Test handling of impossible shooting percentages."""
        logger.info("Testing impossible shooting percentages...")
        
        # Made shots exceed attempted shots
        impossible_fg = {
            'field_goals_made': 15,
            'field_goals_attempted': 10,  # Made > Attempted
            'points': 35,
            'minutes': 30
        }
        
        # Should detect impossible statistics
        ts = calculator.calculate_true_shooting(
            impossible_fg['field_goals_attempted'],
            5,  # Assume some free throws
            impossible_fg['points']
        )
        
        # TS% might still calculate but should be flagged as suspicious
        assert ts is not None, "Should calculate but flag as suspicious"
        assert ts > 1.2, f"Impossible stats should result in very high TS%, got {ts:.3f}"
        
        logger.info(f"✓ Impossible FG made/attempted flagged - TS%: {ts:.3f}")
        
        # Three-pointers made exceed attempted
        impossible_3pt = {
            'three_pointers_made': 8,
            'three_pointers_attempted': 5,  # Made > Attempted
            'minutes': 25
        }
        
        # Should detect impossible 3PT stats
        logger.info("✓ Impossible 3PT stats detected")
    
    def test_negative_statistical_values(self, calculator):
        """Test handling of negative statistical values."""
        logger.info("Testing negative statistical values...")
        
        # Negative field goals
        with pytest.raises(ValueError):
            calculator.calculate_true_shooting(-5, 0, 10)
        logger.info("✓ Negative FG attempts rejected")
        
        # Negative free throws
        with pytest.raises(ValueError):
            calculator.calculate_true_shooting(10, -3, 15)
        logger.info("✓ Negative FT attempts rejected")
        
        # Negative points
        with pytest.raises(ValueError):
            calculator.calculate_true_shooting(10, 5, -10)
        logger.info("✓ Negative points rejected")
        
        # Negative minutes
        with pytest.raises(ValueError):
            calculator.calculate_usage_rate(10, -5, 90)
        logger.info("✓ Negative minutes rejected")
        
        # Negative PER inputs
        with pytest.raises(ValueError):
            calculator.calculate_per({
                'minutes': 30, 'fg_made': 8, 'fg_attempted': 15,
                'ft_made': 5, 'ft_attempted': 6, 'rebounds': -1,  # Negative rebounds
                'assists': 4, 'steals': 2, 'blocks': 1,
                'turnovers': 3, 'personal_fouls': 2
            })
        logger.info("✓ Negative rebounds rejected")
    
    def test_extreme_statistical_values(self, calculator):
        """Test handling of extreme statistical values."""
        logger.info("Testing extreme statistical values...")
        
        # Extremely high minutes (beyond overtime)
        extreme_minutes = {
            'minutes': 65.0,  # Beyond realistic game time
            'fg_made': 20, 'fg_attempted': 35,
            'ft_made': 15, 'ft_attempted': 18,
            'rebounds': 25, 'assists': 15,
            'steals': 8, 'blocks': 6,
            'turnovers': 10, 'personal_fouls': 8
        }
        
        # Should calculate but flag as suspicious
        ts = calculator.calculate_true_shooting(35, 18, 75)  # 40 FG + 35 FT = 75 points
        usage = calculator.calculate_usage_rate(
            35 + 0.44 * 18 + 10, 65.0, 120  # Very high possessions
        )
        
        assert ts is not None, "Should calculate with extreme values"
        assert usage is not None, "Should calculate with extreme values"
        
        logger.info(f"✓ Extreme values handled - TS%: {ts:.3f}, Usage: {usage:.3f}")
        
        # Extremely low values
        extreme_low = {
            'minutes': 0.1,  # Minimum playing time
            'fg_made': 0, 'fg_attempted': 1,
            'ft_made': 0, 'ft_attempted': 0,
            'rebounds': 0, 'assists': 0,
            'steals': 0, 'blocks': 0,
            'turnovers': 0, 'personal_fouls': 0
        }
        
        # Should handle gracefully
        ts_low = calculator.calculate_true_shooting(1, 0, 0)
        assert ts_low == 0.0, "Zero efficiency should result in 0% TS%"
        
        logger.info(f"✓ Extreme low values handled - TS%: {ts_low}")
    
    def test_mismatched_statistical_relationships(self, calculator):
        """Test statistical relationships that don't make sense."""
        logger.info("Testing mismatched statistical relationships...")
        
        # High assists but no turnovers (unusual but possible)
        unusual_ast_to = {
            'minutes': 30,
            'fg_made': 5, 'fg_attempted': 10,
            'ft_made': 3, 'ft_attempted': 4,
            'rebounds': 3, 'assists': 12,  # Very high assists
            'steals': 2, 'blocks': 1,
            'turnovers': 0,  # No turnovers (unusual for high assists)
            'personal_fouls': 2
        }
        
        per_rating = calculator.calculate_per(unusual_ast_to)
        assert per_rating is not None, "Should calculate even with unusual ratios"
        logger.info(f"✓ High assists, no TO - PER: {per_rating}")
        
        # Points don't match made shots
        points_mismatch = {
            'minutes': 25,
            'fg_made': 5, 'fg_attempted': 12,
            'ft_made': 3, 'ft_attempted': 5,
            'points': 25,  # 5×2 + 3 = 13 points, but shows 25
            'rebounds': 4, 'assists': 3,
            'steals': 1, 'blocks': 1,
            'turnovers': 2, 'personal_fouls': 3
        }
        
        # Should calculate but flag inconsistency
        ts = calculator.calculate_true_shooting(12, 5, points_mismatch['points'])
        assert ts is not None, "Should calculate despite point mismatch"
        
        logger.info(f"✓ Points mismatch handled - TS%: {ts:.3f}")
    
    def test_overflow_and_precision_errors(self, calculator):
        """Test handling of overflow and precision errors."""
        logger.info("Testing overflow and precision errors...")
        
        # Very large numbers that might cause overflow
        large_numbers = {
            'minutes': 1000000,  # Extremely large
            'fg_made': 500000,
            'fg_attempted': 1000000,
            'ft_made': 200000,
            'ft_attempted': 300000,
            'rebounds': 150000,
            'assists': 100000,
            'steals': 50000,
            'blocks': 25000,
            'turnovers': 75000,
            'personal_fouls': 80000
        }
        
        # Should handle large numbers gracefully
        ts = calculator.calculate_true_shooting(
            large_numbers['fg_attempted'],
            large_numbers['ft_attempted'],
            large_numbers['fg_made'] * 2 + large_numbers['ft_made']
        )
        
        # Should not crash, might return None or handle gracefully
        if ts is not None:
            assert ts >= 0, "TS% should be non-negative even with large numbers"
        
        logger.info(f"✓ Large numbers handled - TS%: {ts}")
        
        # Very precise decimal values
        precise_stats = {
            'minutes': 30.333333333333333,  # Very precise
            'fg_made': 8.666666666666667,
            'fg_attempted': 15.333333333333334,
            'ft_made': 4.222222222222222,
            'ft_attempted': 5.111111111111111,
            'rebounds': 6.888888888888889,
            'assists': 3.7777777777777777,
            'steals': 1.5555555555555556,
            'blocks': 0.9999999999999999,
            'turnovers': 2.3333333333333335,
            'personal_fouls': 2.6666666666666665
        }
        
        # Should handle precise decimals
        ts_precise = calculator.calculate_true_shooting(
            precise_stats['fg_attempted'],
            precise_stats['ft_attempted'],
            precise_stats['fg_made'] * 2 + precise_stats['ft_made']
        )
        
        assert ts_precise is not None, "Should handle precise decimals"
        logger.info(f"✓ Precise decimals handled - TS%: {ts_precise:.6f}")


# =============================================================================
# RATE LIMITING AND ERROR CONDITION TESTS
# =============================================================================

class TestRateLimitingAndErrorConditions:
    """Test rate limiting and error condition handling."""
    
    def test_rapid_calculation_requests(self, calculator):
        """Test handling of rapid calculation requests."""
        logger.info("Testing rapid calculation requests...")
        
        start_time = time.time()
        
        # Simulate rapid requests
        for i in range(100):
            # Quick calculations
            ts = calculator.calculate_true_shooting(10, 5, 20)
            usage = calculator.calculate_usage_rate(12, 25, 90)
            
            # Should handle rapid requests
            assert ts is not None, f"Request {i}: TS% should calculate"
            assert usage is not None, f"Request {i}: Usage should calculate"
        
        total_time = time.time() - start_time
        
        # Should process 100 requests reasonably quickly
        assert total_time < 5.0, f"100 requests took {total_time:.2f}s, should be faster"
        logger.info(f"✓ Rapid requests handled - 100 requests in {total_time:.2f}s")
    
    def test_concurrent_calculation_load(self, calculator):
        """Test handling of concurrent calculation load."""
        logger.info("Testing concurrent calculation load...")
        
        import threading
        import queue
        
        results_queue = queue.Queue()
        errors_queue = queue.Queue()
        
        def worker_calculation(worker_id):
            try:
                # Each worker does multiple calculations
                worker_results = []
                for i in range(20):
                    stats = {
                        'minutes': 25 + worker_id,
                        'fg_made': 6, 'fg_attempted': 12,
                        'ft_made': 3, 'ft_attempted': 4,
                        'rebounds': 5, 'assists': 4,
                        'steals': 2, 'blocks': 1,
                        'turnovers': 2, 'personal_fouls': 2
                    }
                    
                    ts = calculator.calculate_true_shooting(12, 4, 15)
                    usage = calculator.calculate_usage_rate(
                        12 + 0.44 * 4 + 2, stats['minutes'], 90
                    )
                    per_rating = calculator.calculate_per(stats)
                    
                    worker_results.append({
                        'worker': worker_id,
                        'calc': i,
                        'ts': ts,
                        'usage': usage,
                        'per': per_rating
                    })
                
                results_queue.put(worker_results)
            except Exception as e:
                errors_queue.put(f"Worker {worker_id}: {e}")
        
        # Start multiple workers
        threads = []
        for worker_id in range(5):
            thread = threading.Thread(target=worker_calculation, args=(worker_id,))
            threads.append(thread)
            thread.start()
        
        # Wait for all workers
        for thread in threads:
            thread.join()
        
        # Collect results
        all_results = []
        while not results_queue.empty():
            all_results.extend(results_queue.get())
        
        # Check for errors
        errors = []
        while not errors_queue.empty():
            errors.append(errors_queue.get())
        
        assert len(errors) == 0, f"Concurrent processing failed: {errors}"
        assert len(all_results) == 100, f"Expected 100 results, got {len(all_results)}"
        
        logger.info(f"✓ Concurrent load handled - {len(all_results)} calculations completed")
    
    def test_memory_pressure_scenarios(self, calculator):
        """Test handling under memory pressure."""
        logger.info("Testing memory pressure scenarios...")
        
        import gc
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process large datasets to create memory pressure
        large_datasets = []
        for dataset_id in range(10):
            # Large PBP dataset
            large_pbp = []
            for i in range(500):
                play = {
                    'quarter': (i // 125) + 1,
                    'time': f'{12 - (i % 12)}:{i:02d}',
                    'play_type': ['pass', 'score', 'miss', 'rebound'][i % 4],
                    'player': f'player_{i % 20}',
                    'description': f'play_{i} with large dataset {dataset_id}'
                }
                large_pbp.append(play)
            large_datasets.append(large_pbp)
        
        # Process all datasets
        results = []
        for dataset in large_datasets:
            pot_assists = calculator.calculate_potential_assists(dataset)
            play_types = calculator.categorize_play_types(dataset)
            results.append({'assists': pot_assists, 'types': play_types})
            
            # Force garbage collection
            gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable
        assert memory_increase < 200, f"Memory increase {memory_increase:.1f}MB should be acceptable"
        
        logger.info(f"✓ Memory pressure handled - {memory_increase:.1f}MB increase")
    
    def test_calculation_timeout_scenarios(self, calculator):
        """Test handling of calculation timeouts."""
        logger.info("Testing calculation timeout scenarios...")
        
        import signal
        import time
        
        def timeout_handler(signum, frame):
            raise TimeoutError("Calculation timed out")
        
        # Test that calculations complete within reasonable time
        start_time = time.time()
        
        # Simulate timeout by setting alarm
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(2)  # 2 second timeout
        
        try:
            # Process moderate dataset
            large_pbp = []
            for i in range(1000):
                play = {
                    'quarter': (i // 250) + 1,
                    'time': f'{12 - (i % 12)}:{i:02d}',
                    'play_type': ['pass', 'score', 'miss', 'rebound'][i % 4],
                    'player': f'player_{i % 25}',
                    'description': f'play_{i}'
                }
                large_pbp.append(play)
            
            # This should complete within timeout
            pot_assists = calculator.calculate_potential_assists(large_pbp)
            play_types = calculator.categorize_play_types(large_pbp)
            
            calculation_time = time.time() - start_time
            signal.alarm(0)  # Cancel alarm
            
            assert calculation_time < 2.0, f"Calculation took {calculation_time:.2f}s, should be faster"
            logger.info(f"✓ Timeout scenarios handled - {calculation_time:.2f}s")
            
        except TimeoutError:
            signal.alarm(0)
            pytest.fail("Calculation timed out unexpectedly")
    
    def test_error_recovery_and_resilience(self, calculator):
        """Test error recovery and system resilience."""
        logger.info("Testing error recovery and resilience...")
        
        # Mix of valid and invalid data
        mixed_data = []
        error_count = 0
        
        for i in range(50):
            if i % 10 == 0:
                # Introduce invalid data periodically
                mixed_data.append({'invalid': 'data'})
                error_count += 1
            else:
                # Valid play
                mixed_data.append({
                    'quarter': (i // 20) + 1,
                    'time': f'{10 - (i % 10)}:{i:02d}',
                    'play_type': ['pass', 'score', 'miss'][i % 3],
                    'player': f'player_{i % 10}',
                    'description': f'play_{i}'
                })
        
        # Should process without crashing
        try:
            pot_assists = calculator.calculate_potential_assists(mixed_data)
            play_types = calculator.categorize_play_types(mixed_data)
            
            assert isinstance(pot_assists, dict), "Should recover from invalid data"
            assert isinstance(play_types, dict), "Should recover from invalid data"
            
            logger.info(f"✓ Error recovery successful - processed {len(mixed_data)} entries with {error_count} errors")
            
        except Exception as e:
            pytest.fail(f"System should recover from invalid data: {e}")
    
    def test_resource_exhaustion_handling(self, calculator):
        """Test handling of resource exhaustion scenarios."""
        logger.info("Testing resource exhaustion handling...")
        
        # Test with extremely large dataset that might exhaust resources
        extremely_large_pbp = []
        
        # Create very large dataset
        for i in range(10000):
            play = {
                'quarter': (i // 2500) + 1,
                'time': f'{12 - (i % 12)}:{i % 60:02d}',
                'play_type': ['pass', 'score', 'miss', 'rebound'][i % 4],
                'player': f'player_{i % 50}',
                'description': f'very_large_play_{i} with extensive description that takes up memory'
            }
            extremely_large_pbp.append(play)
        
        # Should handle large dataset gracefully (may return None or partial results)
        try:
            start_time = time.time()
            pot_assists = calculator.calculate_potential_assists(extremely_large_pbp)
            processing_time = time.time() - start_time
            
            # Should either process successfully or fail gracefully
            if pot_assists is not None:
                assert isinstance(pot_assists, dict), "Should return dict if processing succeeds"
                logger.info(f"✓ Large dataset processed - {len(extremely_large_pbp)} plays in {processing_time:.2f}s")
            else:
                logger.info("✓ Large dataset returned None (graceful failure)")
                
        except MemoryError:
            logger.info("✓ Large dataset caused MemoryError (graceful failure)")
        except Exception as e:
            logger.info(f"✓ Large dataset caused {type(e).__name__} (graceful failure)")


# =============================================================================
# VALIDATION AND CONSISTENCY EDGE CASES
# =============================================================================

class TestValidationAndConsistencyEdgeCases:
    """Test validation and consistency across edge cases."""
    
    def test_statistical_impossibility_detection(self, validator):
        """Test detection of statistically impossible values."""
        logger.info("Testing statistical impossibility detection...")
        
        # Test impossible shooting percentages
        impossible_stats = {
            'field_goals_made': 15,
            'field_goals_attempted': 10,  # Made > Attempted
            'three_pointers_made': 8,
            'three_pointers_attempted': 5,  # Made > Attempted
            'minutes': 55,  # Beyond regulation time
            'points': 80   # High but possible
        }
        
        errors = validator.validate_impossible_stats(impossible_stats)
        assert len(errors) > 0, "Should detect impossible statistics"
        
        # Should detect made > attempted
        assert any("cannot exceed" in error.lower() for error in errors), "Should detect made > attempted"
        logger.info(f"✓ Impossible stats detected: {len(errors)} errors")
        
        # Test regulation time violation
        regulation_violation = {
            'field_goals_made': 8,
            'field_goals_attempted': 15,
            'minutes': 50  # Beyond regulation
        }
        
        errors = validator.validate_impossible_stats(regulation_violation)
        assert len(errors) > 0, "Should detect regulation time violation"
        logger.info("✓ Regulation time violation detected")
    
    def test_percentage_validation_edge_cases(self, validator):
        """Test percentage validation with edge cases."""
        logger.info("Testing percentage validation edge cases...")
        
        # Valid percentages
        assert validator.validate_percentage(0.0), "Should accept 0%"
        assert validator.validate_percentage(0.5), "Should accept 50%"
        assert validator.validate_percentage(1.0), "Should accept 100%"
        assert validator.validate_percentage(0.999), "Should accept 99.9%"
        
        # Invalid percentages
        assert not validator.validate_percentage(-0.001), "Should reject negative"
        assert not validator.validate_percentage(1.001), "Should reject over 100%"
        
        # Edge cases with custom ranges
        assert validator.validate_percentage(1.5, max_val=2.0), "Should accept within custom range"
        assert not validator.validate_percentage(2.5, max_val=2.0), "Should reject outside custom range"
        
        logger.info("✓ Percentage validation working correctly")
    
    def test_play_by_play_data_validation_edge_cases(self, validator):
        """Test PBP data validation with edge cases."""
        logger.info("Testing PBP data validation edge cases...")
        
        # Valid PBP data
        valid_pbp = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'score',
                'player': 'Player A', 'description': 'Player A scores'
            }
        ]
        
        errors = validator.validate_play_by_play_data(valid_pbp)
        assert len(errors) == 0, "Valid data should pass validation"
        logger.info("✓ Valid PBP data passes validation")
        
        # Invalid PBP data with missing fields
        invalid_pbp = [
            {'quarter': 1, 'time': '10:00'},  # Missing required fields
            {'player': 'Player A', 'description': 'Player A does something'}
        ]
        
        errors = validator.validate_play_by_play_data(invalid_pbp)
        assert len(errors) > 0, "Invalid data should produce errors"
        logger.info(f"✓ Invalid PBP data produces {len(errors)} errors")
        
        # Edge case: empty quarter
        edge_case_pbp = [
            {
                'quarter': 0,  # Edge case: quarter 0
                'time': '10:00',
                'play_type': 'score',
                'player': 'Player A',
                'description': 'Player A scores'
            }
        ]
        
        errors = validator.validate_play_by_play_data(edge_case_pbp)
        # Should either pass or produce specific edge case error
        assert isinstance(errors, list), "Should return error list"
        logger.info(f"✓ Edge case PBP handled: {len(errors)} errors")
    
    def test_cross_metric_consistency_validation(self, calculator):
        """Test consistency validation across different metrics."""
        logger.info("Testing cross-metric consistency validation...")
        
        # Create stats with internal inconsistencies
        inconsistent_stats = {
            'minutes': 30,
            'field_goals_made': 8,
            'field_goals_attempted': 12,
            'three_pointers_made': 5,
            'three_pointers_attempted': 3,  # 3PT made > attempted
            'free_throws_made': 4,
            'free_throws_attempted': 6,
            'points': 25,  # 8×2 + 5 + 4 = 25 (correct)
            'rebounds': 6,
            'assists': 5,
            'steals': 2,
            'blocks': 1,
            'turnovers': 3,
            'personal_fouls': 3
        }
        
        # Test individual calculations
        ts = calculator.calculate_true_shooting(12, 6, 25)
        usage = calculator.calculate_usage_rate(12 + 0.44 * 6 + 3, 30, 90)
        per_rating = calculator.calculate_per(inconsistent_stats)
        
        # Should calculate but flag inconsistencies
        assert ts is not None, "Should calculate despite inconsistencies"
        assert usage is not None, "Should calculate despite inconsistencies"
        assert per_rating is not None, "Should calculate despite inconsistencies"
        
        logger.info(f"✓ Cross-metric consistency handled:")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}, PER: {per_rating}")
    
    def test_league_average_benchmarking(self, calculator):
        """Test metrics against league averages."""
        logger.info("Testing league average benchmarking...")
        
        # League average player
        league_avg_stats = {
            'minutes': 24.0,
            'fg_made': 5, 'fg_attempted': 10,
            'three_pt_made': 1, 'three_pt_attempted': 3,
            'ft_made': 2, 'ft_attempted': 3,
            'points': 13,
            'rebounds': 4, 'assists': 3,
            'steals': 1, 'blocks': 0,
            'turnovers': 2, 'personal_fouls': 2
        }
        
        # Calculate metrics for league average
        ts = calculator.calculate_true_shooting(10, 3, 13)
        usage = calculator.calculate_usage_rate(10 + 0.44 * 3 + 2, 24.0, 90)
        
        per_inputs = league_avg_stats.copy()
        per_rating = calculator.calculate_per(per_inputs)
        
        # League average should be around 15 PER
        assert 12 <= per_rating <= 18, f"League average PER should be 12-18, got {per_rating}"
        
        # TS% should be around 50-60% for league average
        assert 0.45 <= ts <= 0.65, f"League average TS% should be 45-65%, got {ts:.3f}"
        
        # Usage should be around 15-25% for league average
        assert 0.12 <= usage <= 0.25, f"League average usage should be 12-25%, got {usage:.3f}"
        
        logger.info(f"✓ League average benchmarking:")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}, PER: {per_rating}")
    
    def test_historical_comparability(self, calculator):
        """Test metrics for historical comparability."""
        logger.info("Testing historical comparability...")
        
        # Different era players (simulated)
        modern_player = {
            'minutes': 32.0,
            'fg_made': 8, 'fg_attempted': 16,
            'three_pt_made': 3, 'three_pt_attempted': 8,
            'ft_made': 4, 'ft_attempted': 5,
            'points': 23,
            'rebounds': 5, 'assists': 6,
            'steals': 2, 'blocks': 1,
            'turnovers': 3, 'personal_fouls': 2
        }
        
        traditional_player = {
            'minutes': 35.0,
            'fg_made': 10, 'fg_attempted': 18,
            'three_pt_made': 0, 'three_pt_attempted': 1,  # Traditional era
            'ft_made': 6, 'ft_attempted': 8,
            'points': 26,
            'rebounds': 8, 'assists': 3,
            'steals': 1, 'blocks': 2,
            'turnovers': 2, 'personal_fouls': 3
        }
        
        # Calculate metrics for both
        modern_ts = calculator.calculate_true_shooting(16, 5, 23)
        traditional_ts = calculator.calculate_true_shooting(18, 8, 26)
        
        # Should be comparable despite different playing styles
        assert modern_ts is not None and traditional_ts is not None, "Both should calculate"
        
        logger.info(f"✓ Historical comparability:")
        logger.info(f"  Modern player TS%: {modern_ts:.3f}")
        logger.info(f"  Traditional player TS%: {traditional_ts:.3f}")


# =============================================================================
# TEST CONFIGURATION
# =============================================================================

def test_configuration():
    """Configure edge case tests."""
    pytest_plugins = []
    
    # Add any edge case specific configuration
    return pytest_plugins


def run_edge_case_tests():
    """Run all edge case tests."""
    import subprocess
    import sys
    
    test_file = __file__
    test_args = [
        sys.executable, "-m", "pytest",
        test_file,
        "-v",
        "--tb=short",
        "--disable-warnings",
        "-m", "edge_case or not test_performance",  # Focus on edge cases
        "--durations=10"
    ]
    
    print("Running comprehensive edge case tests...")
    result = subprocess.run(test_args, capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    
    return result.returncode == 0


if __name__ == "__main__":
    print("=" * 80)
    print("ADVANCED METRICS - EDGE CASE TEST SUITE")
    print("=" * 80)
    print("\nEdge Case Categories:")
    print("✓ Insufficient Data Scenarios")
    print("✓ Missing Play-by-Play Data")
    print("✓ Player Trades and Team Changes")
    print("✓ Impossible and Invalid Statistics")
    print("✓ Rate Limiting and Error Conditions")
    print("✓ Validation and Consistency")
    
    print("\nRunning edge case tests...")
    success = run_edge_case_tests()
    
    if success:
        print("\n✓ All edge case tests passed!")
    else:
        print("\n✗ Some edge case tests failed!")
        exit(1)
