"""
Comprehensive Test Suite for WNBA Statistics Calculator

This module contains comprehensive test coverage for all calculator functions,
including edge cases, performance tests, and integration scenarios.

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import pytest
import asyncio
import logging
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from unittest.mock import Mock, patch
import math
from collections import defaultdict

# Import the calculator module
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'app'))

from data_pipeline.processors.stats_calculator import (
    StatsCalculator, 
    StatsValidator, 
    PlayerStats
)

# Configure logging for tests
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Fixtures with realistic WNBA statistical data
@pytest.fixture
def elite_player_stats():
    """Elite WNBA player statistical line."""
    return PlayerStats(
        minutes=35.0,
        field_goals_made=12,
        field_goals_attempted=20,
        three_pointers_made=4,
        three_pointers_attempted=8,
        free_throws_made=7,
        free_throws_attempted=8,
        points=35,
        rebounds=8,
        assists=6,
        turnovers=3,
        steals=2,
        blocks=1,
        personal_fouls=2
    )


@pytest.fixture
def role_player_stats():
    """Role player statistical line."""
    return PlayerStats(
        minutes=25.0,
        field_goals_made=4,
        field_goals_attempted=8,
        three_pointers_made=1,
        three_pointers_attempted=3,
        free_throws_made=2,
        free_throws_attempted=3,
        points=16,
        rebounds=4,
        assists=3,
        turnovers=2,
        steals=1,
        blocks=0,
        personal_fouls=3
    )


@pytest.fixture
def center_player_stats():
    """Center player statistical line."""
    return PlayerStats(
        minutes=30.0,
        field_goals_made=8,
        field_goals_attempted=14,
        three_pointers_made=0,
        three_pointers_attempted=1,
        free_throws_made=6,
        free_throws_attempted=8,
        points=22,
        rebounds=12,
        assists=2,
        turnovers=3,
        steals=1,
        blocks=3,
        personal_fouls=4
    )


@pytest.fixture
def point_guard_stats():
    """Point guard statistical line."""
    return PlayerStats(
        minutes=32.0,
        field_goals_made=6,
        field_goals_attempted=12,
        three_pointers_made=2,
        three_pointers_attempted=5,
        free_throws_made=4,
        free_throws_attempted=5,
        points=18,
        rebounds=3,
        assists=10,
        turnovers=4,
        steals=2,
        blocks=0,
        personal_fouls=2
    )


@pytest.fixture
def calculator():
    """Create a StatsCalculator instance for testing."""
    return StatsCalculator()


@pytest.fixture
def validator():
    """Create a StatsValidator instance for testing."""
    return StatsValidator()


@pytest.fixture
def realistic_pbp_data():
    """Realistic play-by-play data for testing."""
    return [
        {
            'quarter': 1, 'time': '11:30', 'play_type': 'pass', 
            'player': 'Sue Bird', 'description': 'Sue Bird passes to Breanna Stewart'
        },
        {
            'quarter': 1, 'time': '11:25', 'play_type': 'miss', 
            'player': 'Breanna Stewart', 'description': 'Breanna Stewart missed three'
        },
        {
            'quarter': 1, 'time': '10:45', 'play_type': 'pass', 
            'player': 'Diana Taurasi', 'description': 'Diana Taurasi passes to Brittney Griner'
        },
        {
            'quarter': 1, 'time': '10:40', 'play_type': 'score', 
            'player': 'Brittney Griner', 'description': 'Brittney Griner made layup'
        },
        {
            'quarter': 1, 'time': '9:30', 'play_type': 'fast_break', 
            'player': 'A\'ja Wilson', 'description': 'A\'ja Wilson beats her defender in transition for easy layup'
        },
        {
            'quarter': 1, 'time': '8:45', 'play_type': 'pick_roll', 
            'player': 'Chelsea Gray', 'description': 'Chelsea Gray picks and rolls to the rim'
        },
        {
            'quarter': 1, 'time': '7:30', 'play_type': 'post', 
            'player': 'Breanna Stewart', 'description': 'Breanna Stewart backs down defender in the post'
        }
    ]


@pytest.fixture
def large_dataset():
    """Generate large dataset for performance testing."""
    import random
    
    stats_list = []
    for i in range(1000):
        stats = PlayerStats(
            minutes=random.uniform(10.0, 40.0),
            field_goals_made=random.randint(0, 15),
            field_goals_attempted=random.randint(1, 25),
            three_pointers_made=random.randint(0, 8),
            three_pointers_attempted=random.randint(0, 12),
            free_throws_made=random.randint(0, 10),
            free_throws_attempted=random.randint(0, 12),
            points=random.randint(0, 40),
            rebounds=random.randint(0, 15),
            assists=random.randint(0, 12),
            turnovers=random.randint(0, 8),
            steals=random.randint(0, 5),
            blocks=random.randint(0, 4),
            personal_fouls=random.randint(0, 6)
        )
        stats_list.append(stats)
    
    return stats_list


# Test Data Generators for Reproducible Tests
class TestDataGenerator:
    """Generate reproducible test data for consistent testing."""
    
    @staticmethod
    def generate_player_stats(multiplier: float = 1.0) -> PlayerStats:
        """Generate player stats with optional multiplier."""
        return PlayerStats(
            minutes=20.0 * multiplier,
            field_goals_made=int(6 * multiplier),
            field_goals_attempted=int(12 * multiplier),
            three_pointers_made=int(2 * multiplier),
            three_pointers_attempted=int(5 * multiplier),
            free_throws_made=int(3 * multiplier),
            free_throws_attempted=int(4 * multiplier),
            points=int(17 * multiplier),
            rebounds=int(4 * multiplier),
            assists=int(5 * multiplier),
            turnovers=int(2 * multiplier),
            steals=int(1 * multiplier),
            blocks=int(1 * multiplier),
            personal_fouls=int(2 * multiplier)
        )
    
    @staticmethod
    def generate_pbp_data(num_plays: int = 10) -> List[Dict]:
        """Generate consistent play-by-play data."""
        players = ['Player A', 'Player B', 'Player C', 'Player D']
        play_types = ['pass', 'score', 'miss', 'rebound', 'steal']
        
        data = []
        for i in range(num_plays):
            play = {
                'quarter': (i // 5) + 1,
                'time': f'{12 - i}:{i:02d}',
                'play_type': play_types[i % len(play_types)],
                'player': players[i % len(players)],
                'description': f'{players[i % len(players)]} performs action {i}'
            }
            data.append(play)
        
        return data


# Core Test Classes
class TestTrueShooting:
    """Test True Shooting Percentage calculations."""
    
    def test_calculate_true_shooting_basic(self, calculator):
        """Test basic true shooting calculation."""
        logger.info("Testing basic true shooting calculation...")
        
        # Test elite shooter
        ts = calculator.calculate_true_shooting(
            fg_attempts=15, ft_attempts=8, points=35
        )
        expected = 35 / (2 * (15 + 0.44 * 8))  # Should be around 0.826
        assert abs(ts - expected) < 0.01, f"Expected {expected:.3f}, got {ts}"
        logger.info(f"✓ Elite shooter TS%: {ts:.3f}")
        
        # Test average player
        ts = calculator.calculate_true_shooting(
            fg_attempts=12, ft_attempts=4, points=20
        )
        expected = 20 / (2 * (12 + 0.44 * 4))  # Should be around 0.662
        assert abs(ts - expected) < 0.01, f"Expected {expected:.3f}, got {ts}"
        logger.info(f"✓ Average player TS%: {ts:.3f}")
    
    def test_calculate_true_shooting_edge_cases(self, calculator):
        """Test edge cases for true shooting."""
        logger.info("Testing true shooting edge cases...")
        
        # No attempts
        ts = calculator.calculate_true_shooting(0, 0, 0)
        assert ts is None, "Should return None for no attempts"
        logger.info("✓ No attempts case handled correctly")
        
        # Only field goal attempts
        ts = calculator.calculate_true_shooting(10, 0, 20)
        expected = 20 / (2 * 10)  # 1.0 (perfect shooting from field)
        assert abs(ts - expected) < 0.01, f"Expected {expected:.3f}, got {ts}"
        logger.info(f"✓ Field goals only: {ts:.3f}")
        
        # Only free throw attempts
        ts = calculator.calculate_true_shooting(0, 10, 10)
        expected = 10 / (2 * 0.44 * 10)  # ~1.136 (would be 1.136 if all FTs made)
        assert ts is not None, "Should calculate with only FTs"
        logger.info(f"✓ Free throws only: {ts:.3f}")
        
        # Negative values (should raise error)
        with pytest.raises(ValueError):
            calculator.calculate_true_shooting(-5, 0, 10)
        logger.info("✓ Negative values properly rejected")
    
    def test_calculate_true_shooting_realistic_data(self, calculator):
        """Test with realistic WNBA data."""
        logger.info("Testing with realistic WNBA data...")
        
        # Diana Taurasi type stats (high volume scorer)
        ts = calculator.calculate_true_shooting(
            fg_attempts=18, ft_attempts=6, points=32
        )
        assert 0.5 <= ts <= 0.8, f"TS% {ts:.3f} should be reasonable for elite scorer"
        logger.info(f"✓ Elite scorer TS%: {ts:.3f}")
        
        # Brittney Griner type stats (center with high efficiency)
        ts = calculator.calculate_true_shooting(
            fg_attempts=12, ft_attempts=8, points=24
        )
        assert 0.6 <= ts <= 0.9, f"TS% {ts:.3f} should be high for efficient center"
        logger.info(f"✓ Efficient center TS%: {ts:.3f}")
        
        # Sue Bird type stats (point guard with moderate efficiency)
        ts = calculator.calculate_true_shooting(
            fg_attempts=8, ft_attempts=2, points=12
        )
        assert 0.4 <= ts <= 0.7, f"TS% {ts:.3f} should be reasonable for PG"
        logger.info(f"✓ Point guard TS%: {ts:.3f}")


class TestUsageRate:
    """Test Usage Rate calculations."""
    
    def test_calculate_usage_rate_basic(self, calculator):
        """Test basic usage rate calculation."""
        logger.info("Testing basic usage rate calculation...")
        
        # Star player usage
        usage = calculator.calculate_usage_rate(
            possessions=25.0, minutes=32.0, team_possessions=95.0, team_minutes=240.0
        )
        expected = (25.0 / 95.0) * (32.0 / (240.0 / 5))
        assert abs(usage - expected) < 0.01, f"Expected {expected:.3f}, got {usage}"
        assert usage <= 0.5, "Usage rate should be capped at reasonable maximum"
        logger.info(f"✓ Star player usage: {usage:.3f}")
        
        # Role player usage
        usage = calculator.calculate_usage_rate(
            possessions=12.0, minutes=28.0, team_possessions=95.0, team_minutes=240.0
        )
        expected = (12.0 / 95.0) * (28.0 / 48.0)
        assert abs(usage - expected) < 0.01, f"Expected {expected:.3f}, got {usage}"
        logger.info(f"✓ Role player usage: {usage:.3f}")
    
    def test_calculate_usage_rate_edge_cases(self, calculator):
        """Test edge cases for usage rate."""
        logger.info("Testing usage rate edge cases...")
        
        # Zero minutes (should raise error)
        with pytest.raises(ValueError):
            calculator.calculate_usage_rate(
                possessions=10.0, minutes=0.0, team_possessions=100.0
            )
        logger.info("✓ Zero minutes properly rejected")
        
        # Zero team possessions (should raise error)
        with pytest.raises(ValueError):
            calculator.calculate_usage_rate(
                possessions=10.0, minutes=20.0, team_possessions=0.0
            )
        logger.info("✓ Zero team possessions properly rejected")
        
        # Very high usage (should be capped)
        usage = calculator.calculate_usage_rate(
            possessions=50.0, minutes=35.0, team_possessions=80.0
        )
        assert usage <= 0.5, "Usage rate should be capped at 50%"
        logger.info(f"✓ High usage capped at: {usage:.3f}")
    
    def test_calculate_usage_rate_realistic_data(self, calculator):
        """Test with realistic WNBA usage patterns."""
        logger.info("Testing with realistic usage patterns...")
        
        # High usage star (A'ja Wilson type)
        usage = calculator.calculate_usage_rate(
            possessions=28.0, minutes=34.0, team_possessions=92.0
        )
        assert 0.20 <= usage <= 0.35, f"Star player usage {usage:.3f} should be 20-35%"
        logger.info(f"✓ High usage star: {usage:.3f}")
        
        # Low usage role player
        usage = calculator.calculate_usage_rate(
            possessions=8.0, minutes=22.0, team_possessions=92.0
        )
        assert 0.05 <= usage <= 0.15, f"Role player usage {usage:.3f} should be 5-15%"
        logger.info(f"✓ Low usage role player: {usage:.3f}")


class TestAssistRate:
    """Test Assist Rate calculations."""
    
    def test_calculate_assist_rate_basic(self, calculator):
        """Test basic assist rate calculation."""
        logger.info("Testing basic assist rate calculation...")
        
        # Point guard
        ast_rate = calculator.calculate_assist_rate(
            assists=8, turnovers=3, field_goals=12,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is not None and ast_rate > 0, f"Assist rate should be positive, got {ast_rate}"
        logger.info(f"✓ Point guard assist rate: {ast_rate:.3f}")
        
        # Center
        ast_rate = calculator.calculate_assist_rate(
            assists=2, turnovers=2, field_goals=8,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is not None and ast_rate >= 0, f"Assist rate should be non-negative, got {ast_rate}"
        logger.info(f"✓ Center assist rate: {ast_rate:.3f}")
    
    def test_calculate_assist_rate_edge_cases(self, calculator):
        """Test edge cases for assist rate."""
        logger.info("Testing assist rate edge cases...")
        
        # Zero team field goals attempted
        ast_rate = calculator.calculate_assist_rate(
            assists=5, turnovers=2, field_goals=8,
            team_field_goals_made=0, team_field_goals_attempted=0
        )
        assert ast_rate is None, "Should return None for zero team FG attempts"
        logger.info("✓ Zero team FG attempts handled correctly")
        
        # Zero team field goals made
        ast_rate = calculator.calculate_assist_rate(
            assists=5, turnovers=2, field_goals=8,
            team_field_goals_made=0, team_field_goals_attempted=80
        )
        assert ast_rate is None, "Should return None for zero team FG made"
        logger.info("✓ Zero team FG made handled correctly")
        
        # Zero player possessions
        ast_rate = calculator.calculate_assist_rate(
            assists=0, turnovers=0, field_goals=0,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is None, "Should return None for zero possessions"
        logger.info("✓ Zero possessions handled correctly")


class TestReboundRate:
    """Test Rebound Rate calculations."""
    
    def test_calculate_rebound_rate_basic(self, calculator):
        """Test basic rebound rate calculation."""
        logger.info("Testing basic rebound rate calculation...")
        
        # Elite rebounder
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=12, offensive_rebounds=4,
            team_rebounds=45, opponent_rebounds=38
        )
        
        assert reb_rates['defensive_rate'] is not None, "Defensive rebound rate should be calculated"
        assert reb_rates['offensive_rate'] is not None, "Offensive rebound rate should be calculated"
        assert 0 <= reb_rates['defensive_rate'] <= 1.0, "DRB% should be between 0 and 100%"
        assert 0 <= reb_rates['offensive_rate'] <= 1.0, "ORB% should be between 0 and 100%"
        logger.info(f"✓ Elite rebounder - DRB%: {reb_rates['defensive_rate']:.3f}, ORB%: {reb_rates['offensive_rate']:.3f}")
    
    def test_calculate_rebound_rate_edge_cases(self, calculator):
        """Test edge cases for rebound rate."""
        logger.info("Testing rebound rate edge cases...")
        
        # Zero opponent rebounds (defensive rate should be None)
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=5, offensive_rebounds=2,
            team_rebounds=40, opponent_rebounds=0
        )
        assert reb_rates['defensive_rate'] is None, "Should return None when no opponent rebounds"
        assert reb_rates['offensive_rate'] is not None, "Offensive rate should still be calculated"
        logger.info("✓ Zero opponent rebounds handled correctly")
        
        # Zero minutes (should return None)
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=5, offensive_rebounds=2,
            team_rebounds=40, opponent_rebounds=35, minutes=0.0
        )
        assert reb_rates['defensive_rate'] is None, "Should return None for zero minutes"
        assert reb_rates['offensive_rate'] is None, "Should return None for zero minutes"
        logger.info("✓ Zero minutes handled correctly")
        
        # Negative values (should raise error)
        with pytest.raises(ValueError):
            calculator.calculate_rebound_rate(
                defensive_rebounds=-1, offensive_rebounds=2,
                team_rebounds=40, opponent_rebounds=35
            )
        logger.info("✓ Negative values properly rejected")


class TestPlayerEfficiencyRating:
    """Test Player Efficiency Rating (PER) calculations."""
    
    def test_calculate_per_basic(self, calculator):
        """Test basic PER calculation."""
        logger.info("Testing basic PER calculation...")
        
        # Star player
        per_inputs = {
            'minutes': 35, 'fg_made': 12, 'fg_attempted': 20,
            'three_pt_made': 3, 'three_pt_attempted': 8,
            'ft_made': 7, 'ft_attempted': 8,
            'rebounds': 8, 'assists': 6, 'steals': 2,
            'blocks': 1, 'turnovers': 3, 'personal_fouls': 2
        }
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None and per_rating > 8, f"Star player PER should be > 8, got {per_rating}"
        logger.info(f"✓ Star player PER: {per_rating}")
        
        # Role player
        per_inputs.update({
            'minutes': 25, 'fg_made': 4, 'fg_attempted': 8,
            'three_pt_made': 1, 'three_pt_attempted': 3,
            'ft_made': 2, 'ft_attempted': 3,
            'rebounds': 3, 'assists': 2, 'steals': 1,
            'blocks': 0, 'turnovers': 1, 'personal_fouls': 2
        })
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None, f"Role player PER should be calculated, got {per_rating}"
        logger.info(f"✓ Role player PER: {per_rating}")
    
    def test_calculate_per_edge_cases(self, calculator):
        """Test edge cases for PER calculation."""
        logger.info("Testing PER edge cases...")
        
        # Zero minutes
        per_inputs = {
            'minutes': 0, 'fg_made': 5, 'fg_attempted': 10,
            'ft_made': 3, 'ft_attempted': 4,
            'rebounds': 3, 'assists': 2, 'steals': 1,
            'blocks': 0, 'turnovers': 1, 'personal_fouls': 2
        }
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is None, "Should return None for zero minutes"
        logger.info("✓ Zero minutes handled correctly")
        
        # Missing required fields
        incomplete_inputs = {'minutes': 30, 'fg_made': 8}  # Missing other required fields
        
        with pytest.raises(ValueError):
            calculator.calculate_per(incomplete_inputs)
        logger.info("✓ Missing fields properly rejected")
        
        # Negative values (should raise error)
        with pytest.raises(ValueError):
            calculator.calculate_per({
                'minutes': 30, 'fg_made': -1, 'fg_attempted': 10,
                'ft_made': 3, 'ft_attempted': 4, 'rebounds': 5,
                'assists': 3, 'steals': 1, 'blocks': 1,
                'turnovers': 2, 'personal_fouls': 2
            })
        logger.info("✓ Negative values properly rejected")


class TestBoxPlusMinus:
    """Test Box Plus/Minus calculations."""
    
    def test_calculate_box_plus_minus_basic(self, calculator):
        """Test basic BPM calculation."""
        logger.info("Testing basic BPM calculation...")
        
        # Impact player
        advanced_stats = {
            'minutes': 32, 'points': 22, 'rebounds': 7, 'assists': 8,
            'steals': 3, 'blocks': 1, 'turnovers': 3,
            'field_goals_attempted': 16, 'three_pointers_attempted': 6
        }
        
        bpm = calculator.calculate_box_plus_minus(advanced_stats)
        assert bpm is not None, f"BPM should be calculated, got {bpm}"
        logger.info(f"✓ Impact player BPM: {bpm}")
    
    def test_calculate_box_plus_minus_edge_cases(self, calculator):
        """Test edge cases for BPM calculation."""
        logger.info("Testing BPM edge cases...")
        
        # Zero minutes
        advanced_stats = {
            'minutes': 0, 'points': 10, 'rebounds': 5, 'assists': 3,
            'steals': 1, 'blocks': 0, 'turnovers': 1,
            'field_goals_attempted': 8, 'three_pointers_attempted': 2
        }
        
        bmp = calculator.calculate_box_plus_minus(advanced_stats)
        assert bmp is None, "Should return None for zero minutes"
        logger.info("✓ Zero minutes handled correctly")
        
        # Missing required fields
        incomplete_stats = {'minutes': 30, 'points': 15}  # Missing other required fields
        
        with pytest.raises(ValueError):
            calculator.calculate_box_plus_minus(incomplete_stats)
        logger.info("✓ Missing fields properly rejected")


class TestPotentialAssists:
    """Test Potential Assists calculations."""
    
    def test_calculate_potential_assists_basic(self, calculator, realistic_pbp_data):
        """Test basic potential assists calculation."""
        logger.info("Testing basic potential assists calculation...")
        
        pot_assists = calculator.calculate_potential_assists(realistic_pbp_data)
        assert isinstance(pot_assists, dict), "Should return a dictionary"
        logger.info(f"✓ Potential assists calculated: {pot_assists}")
        
        if pot_assists:
            logger.info(f"  Found potential assists for: {list(pot_assists.keys())}")
        else:
            logger.info("  No potential assists detected (may be due to pattern matching)")
    
    def test_calculate_potential_assists_edge_cases(self, calculator):
        """Test edge cases for potential assists."""
        logger.info("Testing potential assists edge cases...")
        
        # Empty play-by-play data
        pot_assists = calculator.calculate_potential_assists([])
        assert pot_assists == {}, "Should return empty dict for empty PBP data"
        logger.info("✓ Empty PBP data handled correctly")
        
        # Invalid play-by-play data (missing fields)
        invalid_data = [
            {'quarter': 1, 'time': '10:00'},  # Missing required fields
            {'player': 'Player A', 'description': 'Player A passes to Player B'}
        ]
        
        pot_assists = calculator.calculate_potential_assists(invalid_data)
        assert isinstance(pot_assists, dict), "Should handle invalid data gracefully"
        logger.info("✓ Invalid PBP data handled gracefully")
    
    def test_calculate_potential_assists_patterns(self, calculator):
        """Test specific pattern matching for potential assists."""
        logger.info("Testing specific pattern matching...")
        
        # Create data with clear pass-and-shot pattern
        pbp_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'pass',
                'player': 'Player A', 'description': 'Player A passes to Player B'
            },
            {
                'quarter': 1, 'time': '9:55', 'play_type': 'miss',
                'player': 'Player B', 'description': 'Player B missed shot'
            }
        ]
        
        pot_assists = calculator.calculate_potential_assists(pbp_data)
        # This test mainly verifies the function runs without error
        # Pattern matching accuracy depends on specific PBP format
        assert isinstance(pot_assists, dict), "Should process pattern data"
        logger.info(f"✓ Pattern matching processed: {pot_assists}")


class TestHockeyAssists:
    """Test Hockey Assists calculations."""
    
    def test_calculate_hockey_assists_basic(self, calculator):
        """Test basic hockey assists calculation."""
        logger.info("Testing basic hockey assists calculation...")
        
        pot_assists = {'Player A': 8, 'Player B': 12, 'Player C': 4}
        hockey_assists = calculator.calculate_hockey_assists(pot_assists)
        
        expected_hockey = {'Player A': 2, 'Player B': 3, 'Player C': 1}  # 25% of potential assists
        assert hockey_assists == expected_hockey, f"Expected {expected_hockey}, got {hockey_assists}"
        logger.info(f"✓ Hockey assists calculated: {hockey_assists}")
    
    def test_calculate_hockey_assists_edge_cases(self, calculator):
        """Test edge cases for hockey assists."""
        logger.info("Testing hockey assists edge cases...")
        
        # Empty potential assists
        hockey_assists = calculator.calculate_hockey_assists({})
        assert hockey_assists == {}, "Should return empty dict for empty input"
        logger.info("✓ Empty input handled correctly")
        
        # Zero potential assists
        hockey_assists = calculator.calculate_hockey_assists({'Player A': 0})
        expected = {'Player A': 0}
        assert hockey_assists == expected, f"Expected {expected}, got {hockey_assists}"
        logger.info("✓ Zero potential assists handled correctly")


class TestPlayTypeCategorization:
    """Test Play Type Categorization."""
    
    def test_categorize_play_types_basic(self, calculator, realistic_pbp_data):
        """Test basic play type categorization."""
        logger.info("Testing basic play type categorization...")
        
        categories = calculator.categorize_play_types(realistic_pbp_data)
        
        assert 'transition' in categories, "Should have transition plays"
        assert 'pick_and_roll' in categories, "Should have pick-and-roll plays"
        assert 'post_up' in categories, "Should have post-up plays"
        logger.info(f"✓ Play types categorized: {list(categories.keys())}")
        
        # Verify structure of returned data
        for category, players in categories.items():
            assert isinstance(players, dict), f"{category} should contain player stats"
            for player, stats in players.items():
                assert 'plays' in stats, f"Player {player} should have plays count"
                assert 'points' in stats, f"Player {player} should have points"
                assert 'efficiency' in stats, f"Player {player} should have efficiency"
    
    def test_categorize_play_types_edge_cases(self, calculator):
        """Test edge cases for play type categorization."""
        logger.info("Testing play type categorization edge cases...")
        
        # Empty play-by-play data
        categories = calculator.categorize_play_types([])
        assert categories == {}, "Should return empty dict for empty data"
        logger.info("✓ Empty data handled correctly")
        
        # Invalid play data
        invalid_data = [
            {'invalid': 'data'},
            {'player': 'Player A'}  # Missing description
        ]
        
        categories = calculator.categorize_play_types(invalid_data)
        assert isinstance(categories, dict), "Should handle invalid data gracefully"
        logger.info("✓ Invalid data handled gracefully")


class TestValidation:
    """Test Statistical Validation."""
    
    def test_validate_impossible_stats(self, validator):
        """Test impossible statistics detection."""
        logger.info("Testing impossible statistics validation...")
        
        # Test impossible stats (made > attempted)
        impossible_stats = {
            'field_goals_made': 15,  # More made than attempted
            'field_goals_attempted': 10,
            'points': 50,
            'minutes': 55  # Overtime minutes
        }
        
        errors = validator.validate_impossible_stats(impossible_stats)
        assert len(errors) > 0, f"Should detect impossible stats, got errors: {errors}"
        assert any("cannot exceed" in error.lower() for error in errors), "Should detect made > attempted"
        logger.info(f"✓ Validation caught impossible stats: {errors}")
    
    def test_validate_percentage(self, validator):
        """Test percentage validation."""
        logger.info("Testing percentage validation...")
        
        # Valid percentage
        assert validator.validate_percentage(0.5), "Should accept valid percentage"
        assert validator.validate_percentage(0.0), "Should accept 0%"
        assert validator.validate_percentage(1.0), "Should accept 100%"
        
        # Invalid percentages
        assert not validator.validate_percentage(-0.1), "Should reject negative percentage"
        assert not validator.validate_percentage(1.1), "Should reject percentage > 1"
        
        logger.info("✓ Percentage validation working correctly")
    
    def test_validate_play_by_play_data(self, validator):
        """Test play-by-play data validation."""
        logger.info("Testing PBP data validation...")
        
        # Valid PBP data
        valid_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'score',
                'player': 'Player A', 'description': 'Player A scores'
            }
        ]
        
        errors = validator.validate_play_by_play_data(valid_data)
        assert len(errors) == 0, f"Valid data should pass validation: {errors}"
        logger.info("✓ Valid PBP data passes validation")
        
        # Invalid PBP data (missing fields)
        invalid_data = [
            {'quarter': 1, 'time': '10:00'},  # Missing required fields
            {'player': 'Player A', 'description': 'Player A does something'}
        ]
        
        errors = validator.validate_play_by_play_data(invalid_data)
        assert len(errors) > 0, "Invalid data should produce validation errors"
        logger.info(f"✓ Invalid PBP data produces errors: {len(errors)} errors")


class TestPerformance:
    """Performance tests for large datasets."""
    
    def test_batch_processing_performance(self, calculator, large_dataset, benchmark):
        """Test batch processing performance with large dataset."""
        logger.info("Testing batch processing performance...")
        
        def batch_process():
            return calculator.batch_process_players(large_dataset)
        
        result = benchmark.pedantic(batch_process, rounds=5, iterations=1)
        assert len(result) == len(large_dataset), "Should process all players"
        logger.info(f"✓ Batch processed {len(large_dataset)} players successfully")
    
    def test_single_calculation_performance(self, calculator, benchmark):
        """Test performance of individual calculations."""
        logger.info("Testing individual calculation performance...")
        
        def calculate_single_per():
            per_inputs = {
                'minutes': 30, 'fg_made': 8, 'fg_attempted': 16,
                'ft_made': 5, 'ft_attempted': 6, 'rebounds': 6,
                'assists': 4, 'steals': 2, 'blocks': 1,
                'turnovers': 3, 'personal_fouls': 2
            }
            return calculator.calculate_per(per_inputs)
        
        result = benchmark.pedantic(calculate_single_per, rounds=10, iterations=10)
        assert result is not None, "PER calculation should succeed"
        logger.info(f"✓ Single PER calculation completed: {result}")


class TestIntegration:
    """Integration tests between calculator functions."""
    
    def test_integration_true_shooting_usage(self, calculator, elite_player_stats):
        """Test integration between true shooting and usage rate."""
        logger.info("Testing integration: TS% + Usage Rate...")
        
        # Calculate true shooting
        ts = calculator.calculate_true_shooting(
            elite_player_stats.field_goals_attempted,
            elite_player_stats.free_throws_attempted,
            elite_player_stats.points
        )
        
        # Calculate usage rate (estimated possessions)
        possessions = (elite_player_stats.field_goals_attempted + 
                      0.44 * elite_player_stats.free_throws_attempted + 
                      elite_player_stats.turnovers)
        
        usage = calculator.calculate_usage_rate(
            possessions, elite_player_stats.minutes, 95.0  # Assume 95 team possessions
        )
        
        # Verify both calculations are reasonable
        assert 0.4 <= ts <= 0.8, f"TS% {ts:.3f} should be reasonable"
        assert 0.1 <= usage <= 0.4, f"Usage {usage:.3f} should be reasonable for star player"
        logger.info(f"✓ Integrated metrics - TS%: {ts:.3f}, Usage: {usage:.3f}")
    
    def test_integration_per_bpm(self, calculator, elite_player_stats):
        """Test integration between PER and BPM."""
        logger.info("Testing integration: PER + BPM...")
        
        # Prepare inputs for both calculations
        per_inputs = {
            'minutes': elite_player_stats.minutes,
            'fg_made': elite_player_stats.field_goals_made,
            'fg_attempted': elite_player_stats.field_goals_attempted,
            'ft_made': elite_player_stats.free_throws_made,
            'ft_attempted': elite_player_stats.free_throws_attempted,
            'rebounds': elite_player_stats.rebounds,
            'assists': elite_player_stats.assists,
            'steals': elite_player_stats.steals,
            'blocks': elite_player_stats.blocks,
            'turnovers': elite_player_stats.turnovers,
            'personal_fouls': elite_player_stats.personal_fouls
        }
        
        advanced_stats = {
            'minutes': elite_player_stats.minutes,
            'points': elite_player_stats.points,
            'rebounds': elite_player_stats.rebounds,
            'assists': elite_player_stats.assists,
            'steals': elite_player_stats.steals,
            'blocks': elite_player_stats.blocks,
            'turnovers': elite_player_stats.turnovers,
            'field_goals_attempted': elite_player_stats.field_goals_attempted,
            'three_pointers_attempted': elite_player_stats.three_pointers_attempted
        }
        
        # Calculate both metrics
        per_rating = calculator.calculate_per(per_inputs)
        bpm = calculator.calculate_box_plus_minus(advanced_stats)
        
        # Both should be reasonable for elite player
        assert per_rating > 15, f"Star player PER {per_rating} should be above league average (15)"
        assert bpm > 0, f"Star player BPM {bpm} should be positive"
        logger.info(f"✓ Integrated metrics - PER: {per_rating}, BPM: {bpm}")
    
    def test_integration_assist_hockey_assists(self, calculator, realistic_pbp_data):
        """Test integration between potential assists and hockey assists."""
        logger.info("Testing integration: Potential Assists + Hockey Assists...")
        
        # Calculate potential assists
        pot_assists = calculator.calculate_potential_assists(realistic_pbp_data)
        
        # Calculate hockey assists based on potential assists
        hockey_assists = calculator.calculate_hockey_assists(pot_assists)
        
        # Verify relationship: hockey assists should be roughly 25% of potential assists
        for player in pot_assists:
            expected_hockey = pot_assists[player] * 0.25
            actual_hockey = hockey_assists.get(player, 0)
            assert abs(actual_hockey - expected_hockey) < 1, f"Hockey assists should be ~25% of potential"
        
        logger.info(f"✓ Integrated metrics - Potential: {pot_assists}, Hockey: {hockey_assists}")


class TestAsyncSupport:
    """Test async functionality where applicable."""
    
    @pytest.mark.asyncio
    async def test_async_batch_processing(self, calculator, large_dataset):
        """Test async batch processing simulation."""
        logger.info("Testing async batch processing...")
        
        # Simulate async batch processing
        async def async_batch_process():
            # In a real implementation, this might involve async database calls
            results = []
            for chunk in [large_dataset[i:i+100] for i in range(0, len(large_dataset), 100)]:
                chunk_results = calculator.batch_process_players(chunk)
                results.extend(chunk_results)
                await asyncio.sleep(0.01)  # Simulate async operation
            return results
        
        start_time = time.time()
        results = await async_batch_process()
        end_time = time.time()
        
        assert len(results) == len(large_dataset), f"Should process all {len(large_dataset)} players"
        logger.info(f"✓ Async processed {len(results)} players in {end_time - start_time:.2f}s")


class TestCoverage:
    """Test coverage analysis and edge case validation."""
    
    def test_comprehensive_edge_cases(self, calculator):
        """Test comprehensive edge case coverage."""
        logger.info("Testing comprehensive edge cases...")
        
        edge_cases = [
            # (description, test_function, expected_result)
            ("Negative attempts", 
             lambda: calculator.calculate_true_shooting(-5, 0, 10), 
             ValueError),
            
            ("Zero team possessions", 
             lambda: calculator.calculate_usage_rate(10, 20, 0), 
             ValueError),
            
            ("Zero minutes PER", 
             lambda: calculator.calculate_per({
                 'minutes': 0, 'fg_made': 5, 'fg_attempted': 10,
                 'ft_made': 3, 'ft_attempted': 4, 'rebounds': 3,
                 'assists': 2, 'steals': 1, 'blocks': 0,
                 'turnovers': 1, 'personal_fouls': 2
             }), 
             None),
            
            ("Missing BPM fields", 
             lambda: calculator.calculate_box_plus_minus({'minutes': 30}), 
             ValueError),
        ]
        
        for description, test_func, expected in edge_cases:
            try:
                result = test_func()
                if expected == ValueError:
                    assert False, f"{description} should raise ValueError"
                elif expected is None:
                    assert result is None, f"{description} should return None"
                else:
                    assert result == expected, f"{description} failed"
                logger.info(f"✓ {description}: Handled correctly")
            except (ValueError, TypeError) as e:
                if expected in [ValueError, None]:
                    logger.info(f"✓ {description}: Properly handled - {e}")
                else:
                    raise


# Pytest Configuration and Test Runner
def pytest_configure(config):
    """Configure pytest settings."""
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "async_test: mark test as async test"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers."""
    for item in items:
        # Add performance marker to tests with 'performance' in name
        if "performance" in item.name.lower():
            item.add_marker(pytest.mark.performance)
        
        # Add integration marker to tests with 'integration' in name
        if "integration" in item.name.lower():
            item.add_marker(pytest.mark.integration)
        
        # Add async marker to tests with 'async' in name
        if "async" in item.name.lower():
            item.add_marker(pytest.mark.async_test)


# Main test runner
if __name__ == "__main__":
    # Run tests directly if module is executed
    import pytest
    import sys
    
    # Configure test arguments
    test_args = [
        __file__,
        "-v",  # Verbose output
        "--tb=short",  # Shorter traceback format
        "--strict-markers",  # Fail on undefined markers
        "--disable-warnings",  # Disable warnings for cleaner output
        "--durations=10",  # Show 10 slowest tests
    ]
    
    # Add coverage reporting if available
    try:
        import coverage
        test_args.extend([
            "--cov=data_pipeline.processors.stats_calculator",
            "--cov-report=term-missing",
            "--cov-report=html:htmlcov",
            "--cov-fail-under=80"
        ])
    except ImportError:
        print("Coverage not available - install pytest-cov for coverage reports")
    
    # Run tests
    exit_code = pytest.main(test_args)
    sys.exit(exit_code)


# Test execution summary
def print_test_summary():
    """Print comprehensive test summary."""
    print("\n" + "="*80)
    print("WNBA STATISTICS CALCULATOR - COMPREHENSIVE TEST SUMMARY")
    print("="*80)
    print("\nTest Categories Covered:")
    print("✓ True Shooting Percentage (TS%)")
    print("✓ Usage Rate (USG%)")
    print("✓ Assist Rate (AST%)")
    print("✓ Rebound Rate (DRB%/ORB%)")
    print("✓ Player Efficiency Rating (PER)")
    print("✓ Box Plus/Minus (BPM)")
    print("✓ Potential Assists")
    print("✓ Hockey Assists (Secondary Assists)")
    print("✓ Play Type Categorization")
    print("✓ Statistical Validation")
    print("✓ Performance Testing")
    print("✓ Integration Testing")
    print("✓ Edge Case Coverage")
    print("✓ Async Support")
    
    print("\nTest Data:")
    print("✓ Realistic WNBA Statistical Fixtures")
    print("✓ Edge Case Scenarios")
    print("✓ Large Dataset Performance Tests")
    print("✓ Invalid Data Handling")
    
    print("\nFeatures:")
    print("✓ Comprehensive Logging")
    print("✓ Pytest with Async Support")
    print("✓ Test Data Generators")
    print("✓ Coverage Reporting")
    print("✓ Performance Benchmarking")
    print("✓ Integration Test Scenarios")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    print_test_summary()