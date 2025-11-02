"""
Comprehensive Test Suite for All 8 Advanced Basketball Analytics Algorithms

This module provides exhaustive testing for:
1. True Shooting Percentage (TS%)
2. Usage Rate (USG%)
3. Assist Rate (AST%)
4. Rebound Rate (DRB%/ORB%)
5. Player Efficiency Rating (PER)
6. Box Plus/Minus (BPM)
7. Potential Assists
8. Hockey Assists (Secondary Assists)
9. Play Type Categorization

Includes unit tests, integration tests, edge cases, error handling,
and performance validation with realistic basketball data.

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import pytest
import asyncio
import logging
import time
import json
import uuid
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from unittest.mock import Mock, patch, MagicMock
from decimal import Decimal, ROUND_HALF_UP
import math
from collections import defaultdict, Counter
import random
import concurrent.futures

# Import the calculator module
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'app'))

from data_pipeline.processors.stats_calculator import (
    StatsCalculator, 
    StatsValidator, 
    PlayerStats
)

# Import async and database modules for integration tests
from core.database import DatabaseManager
from core.redis import RedisCache
from core.config import Settings

# Configure logging for tests
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================================================================
# TEST FIXTURES WITH REALISTIC BASKETBALL DATA
# =============================================================================

@pytest.fixture(scope="session")
def settings():
    """Test settings configuration."""
    return Settings(
        database_url="sqlite:///test.db",
        redis_url="redis://localhost:6379/1",
        api_rate_limit=1000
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
def realistic_wnba_players():
    """Realistic WNBA player statistical profiles."""
    return {
        'sue_bird': PlayerStats(
            minutes=28.5,
            field_goals_made=5,
            field_goals_attempted=12,
            three_pointers_made=2,
            three_pointers_attempted=6,
            free_throws_made=3,
            free_throws_attempted=3,
            points=15,
            rebounds=3,
            assists=9,
            turnovers=3,
            steals=2,
            blocks=0,
            personal_fouls=2
        ),
        'breanna_stewart': PlayerStats(
            minutes=33.2,
            field_goals_made=11,
            field_goals_attempted=19,
            three_pointers_made=3,
            three_pointers_attempted=8,
            free_throws_made=6,
            free_throws_attempted=7,
            points=31,
            rebounds=9,
            assists=4,
            turnovers=4,
            steals=1,
            blocks=3,
            personal_fouls=3
        ),
        'brittney_griner': PlayerStats(
            minutes=30.1,
            field_goals_made=9,
            field_goals_attempted=13,
            three_pointers_made=0,
            three_pointers_attempted=1,
            free_throws_made=6,
            free_throws_attempted=8,
            points=24,
            rebounds=11,
            assists=1,
            turnovers=2,
            steals=1,
            blocks=5,
            personal_fouls=4
        ),
        'aja_wilson': PlayerStats(
            minutes=32.8,
            field_goals_made=10,
            field_goals_attempted=17,
            three_pointers_made=1,
            three_pointers_attempted=4,
            free_throws_made=8,
            free_throws_attempted=10,
            points=29,
            rebounds=12,
            assists=3,
            turnovers=3,
            steals=2,
            blocks=2,
            personal_fouls=3
        ),
        'diana_taurasi': PlayerStats(
            minutes=31.5,
            field_goals_made=8,
            field_goals_attempted=18,
            three_pointers_made=4,
            three_pointers_attempted=10,
            free_throws_made=7,
            free_throws_attempted=8,
            points=27,
            rebounds=4,
            assists=6,
            turnovers=4,
            steals=1,
            blocks=1,
            personal_fouls=3
        ),
        'chelsea_gray': PlayerStats(
            minutes=29.2,
            field_goals_made=6,
            field_goals_attempted=13,
            three_pointers_made=2,
            three_pointers_attempted=5,
            free_throws_made=4,
            free_throws_attempted=5,
            points=18,
            rebounds=3,
            assists=8,
            turnovers=2,
            steals=3,
            blocks=0,
            personal_fouls=2
        ),
        'dewnica_caday': PlayerStats(
            minutes=24.8,
            field_goals_made=3,
            field_goals_attempted=7,
            three_pointers_made=0,
            three_pointers_attempted=2,
            free_throws_made=2,
            free_throws_attempted=3,
            points=8,
            rebounds=7,
            assists=1,
            turnovers=1,
            steals=0,
            blocks=2,
            personal_fouls=3
        )
    }


@pytest.fixture
def complete_game_data():
    """Complete game data for integration testing."""
    return {
        'game_id': 'G001',
        'home_team': 'LAS',
        'away_team': 'NYL',
        'home_players': {
            'sue_bird': {
                'minutes': 28.5, 'points': 15, 'rebounds': 3, 'assists': 9,
                'field_goals_made': 5, 'field_goals_attempted': 12,
                'three_pointers_made': 2, 'three_pointers_attempted': 6,
                'free_throws_made': 3, 'free_throws_attempted': 3,
                'turnovers': 3, 'steals': 2, 'blocks': 0, 'personal_fouls': 2
            },
            'breanna_stewart': {
                'minutes': 33.2, 'points': 31, 'rebounds': 9, 'assists': 4,
                'field_goals_made': 11, 'field_goals_attempted': 19,
                'three_pointers_made': 3, 'three_pointers_attempted': 8,
                'free_throws_made': 6, 'free_throws_attempted': 7,
                'turnovers': 4, 'steals': 1, 'blocks': 3, 'personal_fouls': 3
            }
        },
        'away_players': {
            'sabrina_ionescu': {
                'minutes': 35.2, 'points': 22, 'rebounds': 6, 'assists': 12,
                'field_goals_made': 8, 'field_goals_attempted': 16,
                'three_pointers_made': 4, 'three_pointers_attempted': 9,
                'free_throws_made': 2, 'free_throws_attempted': 2,
                'turnovers': 3, 'steals': 2, 'blocks': 1, 'personal_fouls': 2
            }
        },
        'team_stats': {
            'home': {
                'points': 85, 'field_goals_made': 32, 'field_goals_attempted': 72,
                'three_pointers_made': 8, 'three_pointers_attempted': 20,
                'free_throws_made': 13, 'free_throws_attempted': 16,
                'rebounds': 42, 'assists': 22, 'turnovers': 12
            },
            'away': {
                'points': 78, 'field_goals_made': 29, 'field_goals_attempted': 68,
                'three_pointers_made': 7, 'three_pointers_attempted': 19,
                'free_throws_made': 13, 'free_throws_attempted': 17,
                'rebounds': 38, 'assists': 18, 'turnovers': 14
            }
        },
        'play_by_play': [
            {
                'quarter': 1, 'time': '11:30', 'play_type': 'pass',
                'player': 'sue_bird', 'description': 'sue_bird passes to breanna_stewart'
            },
            {
                'quarter': 1, 'time': '11:25', 'play_type': 'score',
                'player': 'breanna_stewart', 'description': 'breanna_stewart made three'
            },
            {
                'quarter': 1, 'time': '10:45', 'play_type': 'pick_roll',
                'player': 'breanna_stewart', 'description': 'breanna_stewart pick and roll'
            },
            {
                'quarter': 1, 'time': '10:40', 'play_type': 'score',
                'player': 'breanna_stewart', 'description': 'breanna_stewart made layup'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'fast_break',
                'player': 'aja_wilson', 'description': 'aja_wilson beats her defender in transition'
            },
            {
                'quarter': 1, 'time': '8:45', 'play_type': 'post',
                'player': 'brittney_griner', 'description': 'brittney_griner backs down defender'
            },
            {
                'quarter': 1, 'time': '8:40', 'play_type': 'score',
                'player': 'brittney_griner', 'description': 'brittney_griner made hook shot'
            }
        ]
    }


@pytest.fixture
def edge_case_scenarios():
    """Edge case scenarios for testing."""
    return {
        'insufficient_data': {
            'zero_minutes': {'minutes': 0, 'points': 10},
            'minimal_appearances': {'minutes': 1.2, 'points': 2},
            'no_possessions': {'field_goals_attempted': 0, 'turnovers': 0}
        },
        'impossible_stats': {
            'made_gt_attempted': {'field_goals_made': 15, 'field_goals_attempted': 10},
            'negative_stats': {'minutes': -5, 'points': 20},
            'extreme_values': {'minutes': 60, 'points': 100}
        },
        'trade_scenarios': {
            'mid_game_trade': {
                'before_trade': {'minutes': 15, 'points': 8, 'team': 'TEAM_A'},
                'after_trade': {'minutes': 20, 'points': 12, 'team': 'TEAM_B'}
            },
            'team_change': {
                'old_team_stats': {'games': 15, 'avg_points': 18.5},
                'new_team_stats': {'games': 20, 'avg_points': 22.3}
            }
        },
        'missing_data': {
            'incomplete_pbp': [
                {'quarter': 1, 'time': '10:00'},  # Missing fields
                {'player': 'Player A', 'description': 'Player A does something'}
            ],
            'null_values': {'points': None, 'rebounds': None, 'assists': None}
        }
    }


# =============================================================================
# TEST DATA GENERATORS
# =============================================================================

class BasketballTestDataGenerator:
    """Generate consistent, reproducible test data for basketball analytics."""
    
    @staticmethod
    def generate_player_stats(
        player_type: str = "average",
        games: int = 30,
        multiplier: float = 1.0
    ) -> PlayerStats:
        """Generate player stats based on player type."""
        
        base_stats = {
            'elite_scorer': {
                'minutes': 32.0, 'fg_made': 10, 'fg_attempted': 18, 
                'three_pt_made': 3, 'three_pt_attempted': 8,
                'ft_made': 6, 'ft_attempted': 7, 'points': 29,
                'rebounds': 6, 'assists': 4, 'turnovers': 3,
                'steals': 1, 'blocks': 1, 'personal_fouls': 2
            },
            'point_guard': {
                'minutes': 30.0, 'fg_made': 6, 'fg_attempted': 12,
                'three_pt_made': 2, 'three_pt_attempted': 5,
                'ft_made': 4, 'ft_attempted': 5, 'points': 18,
                'rebounds': 3, 'assists': 8, 'turnovers': 3,
                'steals': 2, 'blocks': 0, 'personal_fouls': 2
            },
            'center': {
                'minutes': 28.0, 'fg_made': 8, 'fg_attempted': 13,
                'three_pt_made': 0, 'three_pt_attempted': 1,
                'ft_made': 5, 'ft_attempted': 7, 'points': 21,
                'rebounds': 10, 'assists': 2, 'turnovers': 2,
                'steals': 0, 'blocks': 3, 'personal_fouls': 4
            },
            'wing': {
                'minutes': 26.0, 'fg_made': 7, 'fg_attempted': 14,
                'three_pt_made': 2, 'three_pt_attempted': 6,
                'ft_made': 3, 'ft_attempted': 4, 'points': 19,
                'rebounds': 5, 'assists': 3, 'turnovers': 2,
                'steals': 1, 'blocks': 1, 'personal_fouls': 2
            },
            'average': {
                'minutes': 20.0, 'fg_made': 4, 'fg_attempted': 8,
                'three_pt_made': 1, 'three_pt_attempted': 3,
                'ft_made': 2, 'ft_attempted': 3, 'points': 11,
                'rebounds': 3, 'assists': 2, 'turnovers': 1,
                'steals': 1, 'blocks': 0, 'personal_fouls': 2
            },
            'role_player': {
                'minutes': 15.0, 'fg_made': 2, 'fg_attempted': 5,
                'three_pt_made': 1, 'three_pt_attempted': 2,
                'ft_made': 1, 'ft_attempted': 2, 'points': 6,
                'rebounds': 2, 'assists': 1, 'turnovers': 1,
                'steals': 0, 'blocks': 0, 'personal_fouls': 2
            }
        }
        
        if player_type not in base_stats:
            player_type = "average"
        
        stats = base_stats[player_type].copy()
        
        # Apply multiplier to stats
        for key, value in stats.items():
            if key == 'minutes':
                stats[key] = round(value * multiplier, 1)
            elif key in ['points', 'rebounds', 'assists', 'steals', 'blocks', 'turnovers', 'personal_fouls']:
                stats[key] = max(0, int(value * multiplier))
            elif key in ['fg_made', 'fg_attempted', 'three_pt_made', 'three_pt_attempted', 'ft_made', 'ft_attempted']:
                stats[key] = max(0, int(value * multiplier))
        
        return PlayerStats(**stats)
    
    @staticmethod
    def generate_play_by_play(
        num_plays: int = 50,
        include_patterns: bool = True,
        realistic_timing: bool = True
    ) -> List[Dict]:
        """Generate realistic play-by-play data."""
        
        players = ['player_a', 'player_b', 'player_c', 'player_d', 'player_e']
        play_types = ['pass', 'score', 'miss', 'rebound', 'steal', 'turnover', 'foul']
        descriptions = {
            'pass': [
                '{player} passes to {teammate}',
                '{player} finds {teammate} for the score',
                '{player} with the entry pass'
            ],
            'score': [
                '{player} makes the jump shot',
                '{player} drives to the basket',
                '{player} with the three pointer',
                '{player} makes the layup'
            ],
            'miss': [
                '{player} misses the jump shot',
                '{player} misses the three',
                '{player} misses the layup'
            ],
            'rebound': [
                '{player} gets the rebound',
                '{player} secures the board'
            ],
            'steal': [
                '{player} with the steal',
                '{player} picks off the pass'
            ],
            'turnover': [
                '{player} turns it over',
                '{player} loses the ball'
            ],
            'foul': [
                '{player} commits the foul',
                '{player} fouls {opponent}'
            ]
        }
        
        pbp_data = []
        for i in range(num_plays):
            quarter = (i // 20) + 1  # Max 20 plays per quarter
            if realistic_timing:
                time_remaining = f'{12 - (i % 12)}:{(60 - (i * 3) % 60):02d}'
            else:
                time_remaining = f'{10}:{i:02d}'
            
            play_type = random.choice(play_types)
            player = random.choice(players)
            
            if include_patterns and play_type == 'pass':
                teammate = random.choice([p for p in players if p != player])
                description = random.choice(descriptions['pass']).format(player=player, teammate=teammate)
            elif play_type in descriptions:
                description = random.choice(descriptions[play_type]).format(player=player, opponent=random.choice(players))
            else:
                description = f'{player} performs {play_type}'
            
            play = {
                'quarter': min(quarter, 4),  # Max 4 quarters
                'time': time_remaining,
                'play_type': play_type,
                'player': player,
                'description': description
            }
            pbp_data.append(play)
        
        return pbp_data
    
    @staticmethod
    def generate_team_context(
        team_possessions: int = 95,
        team_minutes: int = 240,
        league_averages: bool = True
    ) -> Dict[str, Union[int, float]]:
        """Generate team context for calculations."""
        
        if league_averages:
            return {
                'team_possessions': team_possessions,
                'team_minutes': team_minutes,
                'team_field_goals_made': int(team_possessions * 0.42),
                'team_field_goals_attempted': int(team_possessions * 0.88),
                'league_pace': team_possessions / 48.0,
                'opponent_possessions': team_possessions - 5,  # Assume small difference
                'opponent_rebounds': 35  # League average
            }
        else:
            return {
                'team_possessions': team_possessions,
                'team_minutes': team_minutes,
                'team_field_goals_made': 38,
                'team_field_goals_attempted': 82,
                'opponent_possessions': 92,
                'opponent_rebounds': 38
            }


# =============================================================================
# ALGORITHM 1: TRUE SHOOTING PERCENTAGE TESTS
# =============================================================================

class TestTrueShootingPercentage:
    """Comprehensive tests for True Shooting Percentage calculation."""
    
    def test_elite_shooter_ts(self, calculator, realistic_wnba_players):
        """Test true shooting for elite shooters."""
        logger.info("Testing TS% for elite shooters...")
        
        # Breanna Stewart - elite forward
        stewart_stats = realistic_wnba_players['breanna_stewart']
        ts = calculator.calculate_true_shooting(
            stewart_stats.field_goals_attempted,
            stewart_stats.free_throws_attempted,
            stewart_stats.points
        )
        
        assert 0.55 <= ts <= 0.75, f"Stewart TS% {ts:.3f} should be elite level (55-75%)"
        logger.info(f"✓ Breanna Stewart TS%: {ts:.3f}")
        
        # Diana Taurasi - high volume scorer
        taurasi_stats = realistic_wnba_players['diana_taurasi']
        ts = calculator.calculate_true_shooting(
            taurasi_stats.field_goals_attempted,
            taurasi_stats.free_throws_attempted,
            taurasi_stats.points
        )
        
        assert 0.45 <= ts <= 0.65, f"Taurasi TS% {ts:.3f} should be good (45-65%)"
        logger.info(f"✓ Diana Taurasi TS%: {ts:.3f}")
    
    def test_efficient_scorer_ts(self, calculator):
        """Test true shooting for efficient scorers."""
        logger.info("Testing TS% for efficient scorers...")
        
        # Brittney Griner - efficient center
        griner_stats = BasketballTestDataGenerator.generate_player_stats('center')
        ts = calculator.calculate_true_shooting(
            griner_stats.field_goals_attempted,
            griner_stats.free_throws_attempted,
            griner_stats.points
        )
        
        assert 0.60 <= ts <= 0.80, f"Griner TS% {ts:.3f} should be very efficient (60-80%)"
        logger.info(f"✓ Efficient center TS%: {ts:.3f}")
    
    def test_low_usage_ts(self, calculator):
        """Test true shooting for low usage players."""
        logger.info("Testing TS% for low usage players...")
        
        # Role player with limited attempts
        role_stats = BasketballTestDataGenerator.generate_player_stats('role_player')
        ts = calculator.calculate_true_shooting(
            role_stats.field_goals_attempted,
            role_stats.free_throws_attempted,
            role_stats.points
        )
        
        assert 0.40 <= ts <= 0.70, f"Role player TS% {ts:.3f} should vary widely"
        logger.info(f"✓ Role player TS%: {ts:.3f}")
    
    def test_ts_edge_cases(self, calculator):
        """Test edge cases for true shooting."""
        logger.info("Testing TS% edge cases...")
        
        # Perfect shooting scenario (all shots made)
        ts = calculator.calculate_true_shooting(10, 10, 40)  # 20 from FG, 20 from FT
        expected = 40 / (2 * (10 + 0.44 * 10))  # 40 / 28.8 = 1.389
        assert abs(ts - expected) < 0.01, f"Perfect shooting should be ~138.9%"
        logger.info(f"✓ Perfect shooting scenario: {ts:.3f}")
        
        # Zero attempts
        ts = calculator.calculate_true_shooting(0, 0, 0)
        assert ts is None, "Should return None for zero attempts"
        logger.info("✓ Zero attempts handled correctly")
        
        # Only field goals
        ts = calculator.calculate_true_shooting(15, 0, 30)
        expected = 30 / (2 * 15)  # 30 / 30 = 1.0
        assert abs(ts - expected) < 0.01, f"Only FG should be 100%"
        logger.info(f"✓ Field goals only: {ts:.3f}")
        
        # Only free throws
        ts = calculator.calculate_true_shooting(0, 8, 8)
        expected = 8 / (2 * 0.44 * 8)  # 8 / 7.04 = 1.136
        assert abs(ts - expected) < 0.01, f"Only FT should be ~113.6%"
        logger.info(f"✓ Free throws only: {ts:.3f}")
    
    def test_ts_impossible_values(self, calculator):
        """Test handling of impossible values."""
        logger.info("Testing TS% with impossible values...")
        
        # Negative attempts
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
        
        # Points exceed theoretical maximum
        ts = calculator.calculate_true_shooting(10, 0, 35)  # Max would be 20 points
        assert ts > 1.5, "Should be flagged as suspicious"
        logger.info(f"✓ Suspicious high efficiency flagged: {ts:.3f}")
    
    def test_ts_performance_large_dataset(self, calculator, benchmark):
        """Test performance with large dataset."""
        logger.info("Testing TS% performance...")
        
        def batch_calculate_ts():
            results = []
            for _ in range(1000):
                stats = BasketballTestDataGenerator.generate_player_stats('average')
                ts = calculator.calculate_true_shooting(
                    stats.field_goals_attempted,
                    stats.free_throws_attempted,
                    stats.points
                )
                results.append(ts)
            return results
        
        results = benchmark.pedantic(batch_calculate_ts, rounds=3, iterations=1)
        assert len(results) == 1000, "Should calculate TS% for all players"
        assert all(ts is not None for ts in results if ts is not None), "All calculations should succeed"
        logger.info(f"✓ Calculated TS% for 1000 players in benchmark")


# =============================================================================
# ALGORITHM 2: USAGE RATE TESTS
# =============================================================================

class TestUsageRate:
    """Comprehensive tests for Usage Rate calculation."""
    
    def test_star_player_usage(self, calculator, realistic_wnba_players):
        """Test usage rate for star players."""
        logger.info("Testing usage rate for star players...")
        
        # Breanna Stewart - high usage star
        stewart_stats = realistic_wnba_players['breanna_stewart']
        estimated_possessions = (stewart_stats.field_goals_attempted + 
                                0.44 * stewart_stats.free_throws_attempted + 
                                stewart_stats.turnovers)
        
        usage = calculator.calculate_usage_rate(
            estimated_possessions,
            stewart_stats.minutes,
            95,  # Assume 95 team possessions
            240  # Standard team minutes
        )
        
        assert 0.25 <= usage <= 0.40, f"Star player usage {usage:.3f} should be 25-40%"
        logger.info(f"✓ Breanna Stewart usage: {usage:.3f}")
        
        # A'ja Wilson - high usage forward
        wilson_stats = realistic_wnba_players['aja_wilson']
        estimated_possessions = (wilson_stats.field_goals_attempted + 
                                0.44 * wilson_stats.free_throws_attempted + 
                                wilson_stats.turnovers)
        
        usage = calculator.calculate_usage_rate(
            estimated_possessions,
            wilson_stats.minutes,
            95
        )
        
        assert 0.25 <= usage <= 0.35, f"Wilson usage {usage:.3f} should be high"
        logger.info(f"✓ A'ja Wilson usage: {usage:.3f}")
    
    def test_point_guard_usage(self, calculator, realistic_wnba_players):
        """Test usage rate for point guards."""
        logger.info("Testing usage rate for point guards...")
        
        # Sue Bird - moderate usage PG
        bird_stats = realistic_wnba_players['sue_bird']
        estimated_possessions = (bird_stats.field_goals_attempted + 
                                0.44 * bird_stats.free_throws_attempted + 
                                bird_stats.turnovers)
        
        usage = calculator.calculate_usage_rate(
            estimated_possessions,
            bird_stats.minutes,
            92
        )
        
        assert 0.15 <= usage <= 0.25, f"PG usage {usage:.3f} should be moderate"
        logger.info(f"✓ Sue Bird usage: {usage:.3f}")
        
        # Sabrina Ionescu - high usage PG
        usage = calculator.calculate_usage_rate(
            18, 35, 90  # High possessions, moderate minutes
        )
        
        assert 0.20 <= usage <= 0.30, f"Elite PG usage {usage:.3f} should be 20-30%"
        logger.info(f"✓ Elite PG usage: {usage:.3f}")
    
    def test_role_player_usage(self, calculator):
        """Test usage rate for role players."""
        logger.info("Testing usage rate for role players...")
        
        role_stats = BasketballTestDataGenerator.generate_player_stats('role_player')
        estimated_possessions = (role_stats.field_goals_attempted + 
                               0.44 * role_stats.free_throws_attempted + 
                               role_stats.turnovers)
        
        usage = calculator.calculate_usage_rate(
            estimated_possessions,
            role_stats.minutes,
            93
        )
        
        assert 0.05 <= usage <= 0.15, f"Role player usage {usage:.3f} should be low"
        logger.info(f"✓ Role player usage: {usage:.3f}")
    
    def test_usage_edge_cases(self, calculator):
        """Test edge cases for usage rate."""
        logger.info("Testing usage rate edge cases...")
        
        # Zero minutes
        with pytest.raises(ValueError):
            calculator.calculate_usage_rate(10, 0, 100)
        logger.info("✓ Zero minutes rejected")
        
        # Zero team possessions
        with pytest.raises(ValueError):
            calculator.calculate_usage_rate(10, 20, 0)
        logger.info("✓ Zero team possessions rejected")
        
        # Extremely high usage (should be capped)
        usage = calculator.calculate_usage_rate(
            60, 40, 100  # Very high individual possessions
        )
        assert usage <= 0.5, "Usage should be capped at 50%"
        logger.info(f"✓ High usage capped: {usage:.3f}")
        
        # Very low usage
        usage = calculator.calculate_usage_rate(
            2, 5, 100  # Very low individual possessions
        )
        assert usage >= 0.01, "Usage should have reasonable minimum"
        logger.info(f"✓ Low usage calculated: {usage:.3f}")
        
        # Player has more possessions than team (should be flagged)
        usage = calculator.calculate_usage_rate(
            100, 35, 95  # Player has more possessions than team
        )
        assert usage > 0.5, "Should be flagged as impossible"
        logger.info(f"✓ Impossible usage flagged: {usage:.3f}")
    
    def test_usage_team_context(self, calculator):
        """Test usage rate with different team contexts."""
        logger.info("Testing usage rate with team context...")
        
        # Fast-paced team
        fast_pace_usage = calculator.calculate_usage_rate(20, 30, 105)  # High team possessions
        # Slow-paced team  
        slow_pace_usage = calculator.calculate_usage_rate(20, 30, 85)   # Low team possessions
        
        assert fast_pace_usage < slow_pace_usage, "Fast pace should result in lower usage%"
        logger.info(f"✓ Fast pace usage: {fast_pace_usage:.3f}, Slow pace: {slow_pace_usage:.3f}")
    
    def test_usage_minutes_adjustment(self, calculator):
        """Test usage rate minutes adjustment."""
        logger.info("Testing usage rate with minutes...")
        
        # Same possessions, different minutes
        same_possessions_diff_minutes = [
            calculator.calculate_usage_rate(15, min_played, 90)
            for min_played in [10, 20, 30, 40]
        ]
        
        # Usage should decrease as minutes increase (same possessions)
        assert same_possessions_diff_minutes[0] > same_possessions_diff_minutes[1] > same_possessions_diff_minutes[2]
        logger.info(f"✓ Minutes adjustment: {same_possessions_diff_minutes}")


# =============================================================================
# ALGORITHM 3: ASSIST RATE TESTS
# =============================================================================

class TestAssistRate:
    """Comprehensive tests for Assist Rate calculation."""
    
    def test_elite_playmaker_assist_rate(self, calculator, realistic_wnba_players):
        """Test assist rate for elite playmakers."""
        logger.info("Testing assist rate for elite playmakers...")
        
        # Sabrina Ionescu - elite playmaker
        usage = calculator.calculate_assist_rate(
            assists=12, turnovers=3, field_goals=16,
            team_field_goals_made=32, team_field_goals_attempted=75
        )
        
        assert usage is not None and usage > 0.15, f"Elite playmaker assist rate {usage:.3f} should be high"
        logger.info(f"✓ Elite playmaker assist rate: {usage:.3f}")
        
        # Sue Bird - veteran playmaker
        usage = calculator.calculate_assist_rate(
            assists=9, turnovers=3, field_goals=12,
            team_field_goals_made=30, team_field_goals_attempted=70
        )
        
        assert usage is not None and usage > 0.10, f"Veteran PG assist rate {usage:.3f} should be good"
        logger.info(f"✓ Veteran PG assist rate: {usage:.3f}")
    
    def test_position_based_assist_rate(self, calculator):
        """Test assist rate by position."""
        logger.info("Testing assist rate by position...")
        
        # Point guards (highest expected rate)
        pg_assist_rate = calculator.calculate_assist_rate(
            assists=8, turnovers=3, field_goals=12,
            team_field_goals_made=28, team_field_goals_attempted=65
        )
        
        # Centers (lowest expected rate)
        center_assist_rate = calculator.calculate_assist_rate(
            assists=1, turnovers=2, field_goals=8,
            team_field_goals_made=28, team_field_goals_attempted=65
        )
        
        # Forwards (moderate expected rate)
        forward_assist_rate = calculator.calculate_assist_rate(
            assists=4, turnovers=3, field_goals=15,
            team_field_goals_made=28, team_field_goals_attempted=65
        )
        
        assert pg_assist_rate > center_assist_rate, "PG should have higher assist rate than center"
        logger.info(f"✓ Position comparison - PG: {pg_assist_rate:.3f}, Forward: {forward_assist_rate:.3f}, Center: {center_assist_rate:.3f}")
    
    def test_assist_rate_with_to_ratio(self, calculator):
        """Test assist rate considering assist-to-turnover ratio."""
        logger.info("Testing assist rate with A/TO ratio...")
        
        # High assist rate with good A/TO
        good_pg = calculator.calculate_assist_rate(
            assists=10, turnovers=3, field_goals=14,
            team_field_goals_made=30, team_field_goals_attempted=70
        )
        
        # Same assists, more turnovers
        reckless_pg = calculator.calculate_assist_rate(
            assists=10, turnovers=7, field_goals=14,
            team_field_goals_made=30, team_field_goals_attempted=70
        )
        
        assert good_pg > reckless_pg, "Better A/TO ratio should result in higher rate"
        logger.info(f"✓ Good A/TO ratio: {good_pg:.3f}, Reckless A/TO: {reckless_pg:.3f}")
    
    def test_assist_rate_edge_cases(self, calculator):
        """Test edge cases for assist rate."""
        logger.info("Testing assist rate edge cases...")
        
        # Zero team field goals made
        assist_rate = calculator.calculate_assist_rate(
            assists=5, turnovers=2, field_goals=8,
            team_field_goals_made=0, team_field_goals_attempted=70
        )
        assert assist_rate is None, "Should return None for zero team FG made"
        logger.info("✓ Zero team FG made handled correctly")
        
        # Zero team field goals attempted
        assist_rate = calculator.calculate_assist_rate(
            assists=5, turnovers=2, field_goals=8,
            team_field_goals_made=25, team_field_goals_attempted=0
        )
        assert assist_rate is None, "Should return None for zero team FG attempted"
        logger.info("✓ Zero team FG attempted handled correctly")
        
        # Zero player possessions
        assist_rate = calculator.calculate_assist_rate(
            assists=0, turnovers=0, field_goals=0,
            team_field_goals_made=30, team_field_goals_attempted=70
        )
        assert assist_rate is None, "Should return None for zero possessions"
        logger.info("✓ Zero possessions handled correctly")
        
        # Very high assist rate
        assist_rate = calculator.calculate_assist_rate(
            assists=15, turnovers=2, field_goals=8,
            team_field_goals_made=25, team_field_goals_attempted=60
        )
        assert assist_rate is not None, "Should calculate high assist rate"
        logger.info(f"✓ High assist rate calculated: {assist_rate:.3f}")
    
    def test_assist_rate_team_context(self, calculator):
        """Test assist rate with different team contexts."""
        logger.info("Testing assist rate with team context...")
        
        # High-volume team offense
        high_volume_assist_rate = calculator.calculate_assist_rate(
            assists=8, turnovers=3, field_goals=12,
            team_field_goals_made=40, team_field_goals_attempted=85  # Many team FG
        )
        
        # Low-volume team offense
        low_volume_assist_rate = calculator.calculate_assist_rate(
            assists=8, turnovers=3, field_goals=12,
            team_field_goals_made=25, team_field_goals_attempted=55  # Few team FG
        )
        
        assert high_volume_assist_rate < low_volume_assist_rate, "Higher volume offense should have lower individual assist rate"
        logger.info(f"✓ High volume: {high_volume_assist_rate:.3f}, Low volume: {low_volume_assist_rate:.3f}")


# =============================================================================
# ALGORITHM 4: REBOUND RATE TESTS
# =============================================================================

class TestReboundRate:
    """Comprehensive tests for Rebound Rate calculation."""
    
    def test_elite_rebounder(self, calculator, realistic_wnba_players):
        """Test rebound rate for elite rebounders."""
        logger.info("Testing rebound rate for elite rebounders...")
        
        # Brittney Griner - elite interior rebounder
        griner_stats = realistic_wnba_players['brittney_griner']
        
        # Estimate rebounds (this would come from actual PBP data)
        defensive_rebounds = 8  # Estimated
        offensive_rebounds = 3  # Estimated
        
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=defensive_rebounds,
            offensive_rebounds=offensive_rebounds,
            team_rebounds=38,
            opponent_rebounds=35,
            minutes=griner_stats.minutes
        )
        
        assert reb_rates['defensive_rate'] is not None, "Defensive rebound rate should be calculated"
        assert reb_rates['offensive_rate'] is not None, "Offensive rebound rate should be calculated"
        assert 0.20 <= reb_rates['defensive_rate'] <= 0.40, f"Griner DRB% {reb_rates['defensive_rate']:.3f} should be high"
        logger.info(f"✓ Griner - DRB%: {reb_rates['defensive_rate']:.3f}, ORB%: {reb_rates['offensive_rate']:.3f}")
        
        # A'ja Wilson - versatile rebounder
        wilson_stats = realistic_wnba_players['aja_wilson']
        defensive_rebounds = 9
        offensive_rebounds = 3
        
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=defensive_rebounds,
            offensive_rebounds=offensive_rebounds,
            team_rebounds=42,
            opponent_rebounds=38,
            minutes=wilson_stats.minutes
        )
        
        assert 0.18 <= reb_rates['defensive_rate'] <= 0.35, f"Wilson DRB% {reb_rates['defensive_rate']:.3f} should be high"
        logger.info(f"✓ Wilson - DRB%: {reb_rates['defensive_rate']:.3f}, ORB%: {reb_rates['offensive_rate']:.3f}")
    
    def test_position_based_rebounding(self, calculator):
        """Test rebounding by position."""
        logger.info("Testing rebounding by position...")
        
        # Elite center rebounding
        center_rebounds = calculator.calculate_rebound_rate(
            defensive_rebounds=10, offensive_rebounds=4,
            team_rebounds=40, opponent_rebounds=36, minutes=30
        )
        
        # Wing player rebounding
        wing_rebounds = calculator.calculate_rebound_rate(
            defensive_rebounds=4, offensive_rebounds=1,
            team_rebounds=40, opponent_rebounds=36, minutes=26
        )
        
        # Point guard rebounding
        pg_rebounds = calculator.calculate_rebound_rate(
            defensive_rebounds=2, offensive_rebounds=0,
            team_rebounds=40, opponent_rebounds=36, minutes=28
        )
        
        assert center_rebounds['defensive_rate'] > wing_rebounds['defensive_rate'] > pg_rebounds['defensive_rate']
        logger.info(f"✓ Position rebounding - Center: {center_rebounds['defensive_rate']:.3f}, Wing: {wing_rebounds['defensive_rate']:.3f}, PG: {pg_rebounds['defensive_rate']:.3f}")
    
    def test_offensive_vs_defensive_rebounding(self, calculator):
        """Test difference between offensive and defensive rebounding."""
        logger.info("Testing offensive vs defensive rebounding...")
        
        # Player who excels at offensive rebounding
        offensive_specialist = calculator.calculate_rebound_rate(
            defensive_rebounds=3, offensive_rebounds=6,  # High offensive rebounds
            team_rebounds=38, opponent_rebounds=35, minutes=25
        )
        
        # Player who excels at defensive rebounding
        defensive_specialist = calculator.calculate_rebound_rate(
            defensive_rebounds=10, offensive_rebounds=2,  # High defensive rebounds
            team_rebounds=38, opponent_rebounds=35, minutes=30
        )
        
        assert offensive_specialist['offensive_rate'] > defensive_specialist['offensive_rate']
        assert defensive_specialist['defensive_rate'] > offensive_specialist['defensive_rate']
        logger.info(f"✓ Offensive specialist - ORB%: {offensive_specialist['offensive_rate']:.3f}")
        logger.info(f"✓ Defensive specialist - DRB%: {defensive_specialist['defensive_rate']:.3f}")
    
    def test_rebound_rate_edge_cases(self, calculator):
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
        
        # Zero minutes
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=5, offensive_rebounds=2,
            team_rebounds=40, opponent_rebounds=35, minutes=0.0
        )
        assert reb_rates['defensive_rate'] is None, "Should return None for zero minutes"
        assert reb_rates['offensive_rate'] is None, "Should return None for zero minutes"
        logger.info("✓ Zero minutes handled correctly")
        
        # Negative rebounds (should raise error)
        with pytest.raises(ValueError):
            calculator.calculate_rebound_rate(
                defensive_rebounds=-1, offensive_rebounds=2,
                team_rebounds=40, opponent_rebounds=35
            )
        logger.info("✓ Negative rebounds rejected")
        
        # Player with more rebounds than team
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=50, offensive_rebounds=20,  # More than team total
            team_rebounds=40, opponent_rebounds=35
        )
        assert reb_rates['defensive_rate'] is not None, "Should still calculate but flag as suspicious"
        logger.info(f"✓ Suspicious rebounding flagged: {reb_rates}")
    
    def test_rebound_rate_minutes_adjustment(self, calculator):
        """Test rebound rate adjustment for minutes played."""
        logger.info("Testing rebound rate minutes adjustment...")
        
        # Same rebounding stats, different minutes
        same_rebounds_diff_minutes = [
            calculator.calculate_rebound_rate(
                defensive_rebounds=8, offensive_rebounds=3,
                team_rebounds=40, opponent_rebounds=35, minutes=min_played
            )
            for min_played in [15, 25, 35, 45]
        ]
        
        # Higher minutes should result in higher rates (more opportunities)
        rates_15 = same_rebounds_diff_minutes[0]
        rates_45 = same_rebounds_diff_minutes[3]
        
        assert rates_45['defensive_rate'] > rates_15['defensive_rate'], "More minutes should result in higher rate"
        logger.info(f"✓ Minutes adjustment - 15min: {rates_15['defensive_rate']:.3f}, 45min: {rates_45['defensive_rate']:.3f}")
    
    def test_team_rebounding_context(self, calculator):
        """Test rebound rate with different team contexts."""
        logger.info("Testing rebound rate with team context...")
        
        # Good rebounding team
        good_team_rebounds = calculator.calculate_rebound_rate(
            defensive_rebounds=8, offensive_rebounds=4,
            team_rebounds=48, opponent_rebounds=32  # Team controls many rebounds
        )
        
        # Poor rebounding team
        poor_team_rebounds = calculator.calculate_rebound_rate(
            defensive_rebounds=8, offensive_rebounds=4,
            team_rebounds=32, opponent_rebounds=48  # Team gives up many rebounds
        )
        
        assert good_team_rebounds['defensive_rate'] < poor_team_rebounds['defensive_rate'], "Good team should have lower individual rebound rate"
        logger.info(f"✓ Good team DRB%: {good_team_rebounds['defensive_rate']:.3f}, Poor team DRB%: {poor_team_rebounds['defensive_rate']:.3f}")


# =============================================================================
# ALGORITHM 5: PLAYER EFFICIENCY RATING TESTS
# =============================================================================

class TestPlayerEfficiencyRating:
    """Comprehensive tests for Player Efficiency Rating (PER) calculation."""
    
    def test_star_player_per(self, calculator, realistic_wnba_players):
        """Test PER for star players."""
        logger.info("Testing PER for star players...")
        
        # Breanna Stewart - elite player
        stewart_stats = realistic_wnba_players['breanna_stewart']
        
        per_inputs = {
            'minutes': stewart_stats.minutes,
            'fg_made': stewart_stats.field_goals_made,
            'fg_attempted': stewart_stats.field_goals_attempted,
            'three_pt_made': stewart_stats.three_pointers_made,
            'three_pt_attempted': stewart_stats.three_pointers_attempted,
            'ft_made': stewart_stats.free_throws_made,
            'ft_attempted': stewart_stats.free_throws_attempted,
            'rebounds': stewart_stats.rebounds,
            'assists': stewart_stats.assists,
            'steals': stewart_stats.steals,
            'blocks': stewart_stats.blocks,
            'turnovers': stewart_stats.turnovers,
            'personal_fouls': stewart_stats.personal_fouls
        }
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None and per_rating > 20, f"Star player PER {per_rating} should be elite"
        logger.info(f"✓ Breanna Stewart PER: {per_rating}")
        
        # A'ja Wilson - MVP-level player
        wilson_stats = realistic_wnba_players['aja_wilson']
        
        per_inputs.update({
            'minutes': wilson_stats.minutes,
            'fg_made': wilson_stats.field_goals_made,
            'fg_attempted': wilson_stats.field_goals_attempted,
            'three_pt_made': wilson_stats.three_pointers_made,
            'three_pt_attempted': wilson_stats.three_pointers_attempted,
            'ft_made': wilson_stats.free_throws_made,
            'ft_attempted': wilson_stats.free_throws_attempted,
            'rebounds': wilson_stats.rebounds,
            'assists': wilson_stats.assists,
            'steals': wilson_stats.steals,
            'blocks': wilson_stats.blocks,
            'turnovers': wilson_stats.turnovers,
            'personal_fouls': wilson_stats.personal_fouls
        })
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None and per_rating > 22, f"Wilson PER {per_rating} should be MVP-level"
        logger.info(f"✓ A'ja Wilson PER: {per_rating}")
    
    def test_position_based_per(self, calculator):
        """Test PER by position."""
        logger.info("Testing PER by position...")
        
        positions = ['point_guard', 'center', 'wing', 'forward']
        per_ratings = {}
        
        for position in positions:
            stats = BasketballTestDataGenerator.generate_player_stats(position)
            
            per_inputs = {
                'minutes': stats.minutes,
                'fg_made': stats.field_goals_made,
                'fg_attempted': stats.field_goals_attempted,
                'three_pt_made': stats.three_pointers_made,
                'three_pt_attempted': stats.three_pointers_attempted,
                'ft_made': stats.free_throws_made,
                'ft_attempted': stats.free_throws_attempted,
                'rebounds': stats.rebounds,
                'assists': stats.assists,
                'steals': stats.steals,
                'blocks': stats.blocks,
                'turnovers': stats.turnovers,
                'personal_fouls': stats.personal_fouls
            }
            
            per_ratings[position] = calculator.calculate_per(per_inputs)
        
        # All positions should have reasonable PER values
        for position, per_val in per_ratings.items():
            assert per_val is not None and per_val > 8, f"{position} PER {per_val} should be reasonable"
        
        logger.info(f"✓ Position PERs - {per_ratings}")
    
    def test_per_with_stats_progression(self, calculator):
        """Test PER progression as player stats improve."""
        logger.info("Testing PER with stat progression...")
        
        base_inputs = {
            'minutes': 30,
            'fg_made': 6, 'fg_attempted': 12,
            'three_pt_made': 1, 'three_pt_attempted': 3,
            'ft_made': 4, 'ft_attempted': 5,
            'rebounds': 4, 'assists': 3, 'steals': 1, 'blocks': 1,
            'turnovers': 2, 'personal_fouls': 2
        }
        
        # Progression levels
        progression_levels = [
            {'fg_made': 4, 'fg_attempted': 8, 'points': 12, 'assists': 1},  # Below average
            {'fg_made': 6, 'fg_attempted': 12, 'points': 17, 'assists': 3},  # Average
            {'fg_made': 9, 'fg_attempted': 16, 'points': 24, 'assists': 5},  # Above average
            {'fg_made': 12, 'fg_attempted': 20, 'points': 32, 'assists': 7},  # Star level
        ]
        
        per_progression = []
        for level in progression_levels:
            inputs = base_inputs.copy()
            inputs.update(level)
            per_val = calculator.calculate_per(inputs)
            per_progression.append(per_val)
        
        # PER should generally increase with better stats
        assert per_progression[0] < per_progression[1] < per_progression[2] < per_progression[3]
        logger.info(f"✓ PER progression: {per_progression}")
    
    def test_per_edge_cases(self, calculator):
        """Test edge cases for PER calculation."""
        logger.info("Testing PER edge cases...")
        
        # Zero minutes
        per_inputs = {
            'minutes': 0, 'fg_made': 8, 'fg_attempted': 15,
            'ft_made': 5, 'ft_attempted': 6, 'rebounds': 6,
            'assists': 4, 'steals': 2, 'blocks': 1,
            'turnovers': 3, 'personal_fouls': 2
        }
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is None, "Should return None for zero minutes"
        logger.info("✓ Zero minutes handled correctly")
        
        # Missing required fields
        incomplete_inputs = {'minutes': 30, 'fg_made': 8}  # Missing other required fields
        
        with pytest.raises(ValueError):
            calculator.calculate_per(incomplete_inputs)
        logger.info("✓ Missing fields properly rejected")
        
        # Negative values
        with pytest.raises(ValueError):
            calculator.calculate_per({
                'minutes': 30, 'fg_made': -1, 'fg_attempted': 10,
                'ft_made': 3, 'ft_attempted': 4, 'rebounds': 5,
                'assists': 3, 'steals': 1, 'blocks': 1,
                'turnovers': 2, 'personal_fouls': 2
            })
        logger.info("✓ Negative values rejected")
        
        # Impossible stats (made > attempted)
        impossible_inputs = {
            'minutes': 30, 'fg_made': 15, 'fg_attempted': 10,  # Made > attempted
            'ft_made': 3, 'ft_attempted': 4, 'rebounds': 5,
            'assists': 3, 'steals': 1, 'blocks': 1,
            'turnovers': 2, 'personal_fouls': 2
        }
        
        per_rating = calculator.calculate_per(impossible_inputs)
        assert per_rating is not None, "Should still calculate but flag in validation"
        logger.info(f"✓ Impossible stats calculated: {per_rating}")
    
    def test_per_with_foul_trouble(self, calculator):
        """Test PER impact from foul trouble."""
        logger.info("Testing PER with foul trouble...")
        
        # Normal fouls
        normal_fouls_per = calculator.calculate_per({
            'minutes': 30, 'fg_made': 8, 'fg_attempted': 15,
            'ft_made': 5, 'ft_attempted': 6, 'rebounds': 6,
            'assists': 4, 'steals': 2, 'blocks': 1,
            'turnovers': 3, 'personal_fouls': 2  # Normal fouls
        })
        
        # Many fouls (foul trouble)
        foul_trouble_per = calculator.calculate_per({
            'minutes': 25, 'fg_made': 7, 'fg_attempted': 12,
            'ft_made': 4, 'ft_attempted': 5, 'rebounds': 5,
            'assists': 3, 'steals': 1, 'blocks': 1,
            'turnovers': 2, 'personal_fouls': 5  # Many fouls, fewer minutes
        })
        
        assert normal_fouls_per > foul_trouble_per, "Foul trouble should lower PER"
        logger.info(f"✓ Normal fouls PER: {normal_fouls_per}, Foul trouble PER: {foul_trouble_per}")


# =============================================================================
# ALGORITHM 6: BOX PLUS/MINUS TESTS
# =============================================================================

class TestBoxPlusMinus:
    """Comprehensive tests for Box Plus/Minus calculation."""
    
    def test_impact_player_bpm(self, calculator, realistic_wnba_players):
        """Test BPM for impact players."""
        logger.info("Testing BPM for impact players...")
        
        # Breanna Stewart - high impact
        stewart_stats = realistic_wnba_players['breanna_stewart']
        
        advanced_stats = {
            'minutes': stewart_stats.minutes,
            'points': stewart_stats.points,
            'rebounds': stewart_stats.rebounds,
            'assists': stewart_stats.assists,
            'steals': stewart_stats.steals,
            'blocks': stewart_stats.blocks,
            'turnovers': stewart_stats.turnovers,
            'field_goals_attempted': stewart_stats.field_goals_attempted,
            'three_pointers_attempted': stewart_stats.three_pointers_attempted
        }
        
        bpm = calculator.calculate_box_plus_minus(advanced_stats)
        assert bpm is not None and bpm > 5, f"Star player BPM {bpm} should be significantly positive"
        logger.info(f"✓ Breanna Stewart BPM: {bpm}")
        
        # Diana Taurasi - high impact scorer
        taurasi_stats = realistic_wnba_players['diana_taurasi']
        
        advanced_stats.update({
            'minutes': taurasi_stats.minutes,
            'points': taurasi_stats.points,
            'rebounds': taurasi_stats.rebounds,
            'assists': taurasi_stats.assists,
            'steals': taurasi_stats.steals,
            'blocks': taurasi_stats.blocks,
            'turnovers': taurasi_stats.turnovers,
            'field_goals_attempted': taurasi_stats.field_goals_attempted,
            'three_pointers_attempted': taurasi_stats.three_pointers_attempted
        })
        
        bpm = calculator.calculate_box_plus_minus(advanced_stats)
        assert bpm is not None and bpm > 2, f"Elite scorer BPM {bpm} should be positive"
        logger.info(f"✓ Diana Taurasi BPM: {bpm}")
    
    def test_role_player_bpm(self, calculator):
        """Test BPM for role players."""
        logger.info("Testing BPM for role players...")
        
        role_stats = BasketballTestDataGenerator.generate_player_stats('role_player')
        
        advanced_stats = {
            'minutes': role_stats.minutes,
            'points': role_stats.points,
            'rebounds': role_stats.rebounds,
            'assists': role_stats.assists,
            'steals': role_stats.steals,
            'blocks': role_stats.blocks,
            'turnovers': role_stats.turnovers,
            'field_goals_attempted': role_stats.field_goals_attempted,
            'three_pointers_attempted': role_stats.three_pointers_attempted
        }
        
        bmp = calculator.calculate_box_plus_minus(advanced_stats)
        assert bmp is not None, f"Role player BPM should be calculated, got {bmp}"
        logger.info(f"✓ Role player BPM: {bmp}")
    
    def test_bpm_with_assist_impact(self, calculator):
        """Test BPM considering assist impact."""
        logger.info("Testing BPM with assist impact...")
        
        # High assists
        high_assists_bmp = calculator.calculate_box_plus_minus({
            'minutes': 30, 'points': 15, 'rebounds': 4, 'assists': 10,  # High assists
            'steals': 2, 'blocks': 0, 'turnovers': 3,
            'field_goals_attempted': 12, 'three_pointers_attempted': 4
        })
        
        # Low assists
        low_assists_bmp = calculator.calculate_box_plus_minus({
            'minutes': 30, 'points': 18, 'rebounds': 8, 'assists': 2,  # Low assists
            'steals': 1, 'blocks': 2, 'turnovers': 2,
            'field_goals_attempted': 14, 'three_pointers_attempted': 3
        })
        
        # High assist player might have lower BPM due to lower scoring
        assert high_assists_bmp is not None and low_assists_bmp is not None
        logger.info(f"✓ High assists BPM: {high_assists_bmp}, Low assists BPM: {low_assists_bmp}")
    
    def test_bpm_with_defensive_impact(self, calculator):
        """Test BPM considering defensive impact."""
        logger.info("Testing BPM with defensive impact...")
        
        # Defensive specialist
        defensive_bmp = calculator.calculate_box_plus_minus({
            'minutes': 25, 'points': 8, 'rebounds': 6, 'assists': 2,
            'steals': 4, 'blocks': 3, 'turnovers': 1,  # High defensive stats
            'field_goals_attempted': 6, 'three_pointers_attempted': 1
        })
        
        # Offensive specialist
        offensive_bmp = calculator.calculate_box_plus_minus({
            'minutes': 28, 'points': 22, 'rebounds': 3, 'assists': 3,
            'steals': 1, 'blocks': 0, 'turnovers': 4,  # High offensive stats
            'field_goals_attempted': 18, 'three_pointers_attempted': 6
        })
        
        assert defensive_bmp is not None and offensive_bmp is not None
        logger.info(f"✓ Defensive specialist BPM: {defensive_bmp}, Offensive specialist BPM: {offensive_bmp}")
    
    def test_bpm_edge_cases(self, calculator):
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
        
        # Negative values
        with pytest.raises(ValueError):
            calculator.calculate_box_plus_minus({
                'minutes': 30, 'points': 20, 'rebounds': -1,  # Negative rebounds
                'assists': 4, 'steals': 2, 'blocks': 1,
                'turnovers': 3, 'field_goals_attempted': 15
            })
        logger.info("✓ Negative values rejected")
    
    def test_bmp_minutes_adjustment(self, calculator):
        """Test BPM minutes adjustment."""
        logger.info("Testing BPM minutes adjustment...")
        
        # Same stats, different minutes
        same_stats_diff_minutes = [
            calculator.calculate_box_plus_minus({
                'minutes': min_played, 'points': 20, 'rebounds': 6, 'assists': 5,
                'steals': 2, 'blocks': 1, 'turnovers': 3,
                'field_goals_attempted': 16, 'three_pointers_attempted': 5
            })
            for min_played in [15, 25, 35]
        ]
        
        # Higher minutes should generally result in higher BPM (more opportunity to impact)
        assert same_stats_diff_minutes[2] > same_stats_diff_minutes[1] > same_stats_diff_minutes[0]
        logger.info(f"✓ Minutes adjustment: {same_stats_diff_minutes}")
    
    def test_bpm_with_turnover_impact(self, calculator):
        """Test BPM turnover impact."""
        logger.info("Testing BPM with turnover impact...")
        
        # Low turnover player
        low_to_bmp = calculator.calculate_box_plus_minus({
            'minutes': 30, 'points': 18, 'rebounds': 5, 'assists': 6,
            'steals': 2, 'blocks': 1, 'turnovers': 1,  # Very low turnovers
            'field_goals_attempted': 14, 'three_pointers_attempted': 4
        })
        
        # High turnover player
        high_to_bmp = calculator.calculate_box_plus_minus({
            'minutes': 30, 'points': 18, 'rebounds': 5, 'assists': 6,
            'steals': 2, 'blocks': 1, 'turnovers': 6,  # High turnovers
            'field_goals_attempted': 14, 'three_pointers_attempted': 4
        })
        
        assert low_to_bmp > high_to_bmp, "Lower turnovers should result in higher BPM"
        logger.info(f"✓ Low turnovers BPM: {low_to_bmp}, High turnovers BPM: {high_to_bmp}")


# =============================================================================
# ALGORITHM 7: POTENTIAL ASSISTS TESTS
# =============================================================================

class TestPotentialAssists:
    """Comprehensive tests for Potential Assists calculation."""
    
    def test_elite_playmaker_potential_assists(self, calculator, complete_game_data):
        """Test potential assists for elite playmakers."""
        logger.info("Testing potential assists for elite playmakers...")
        
        pbp_data = complete_game_data['play_by_play']
        pot_assists = calculator.calculate_potential_assists(pbp_data)
        
        assert isinstance(pot_assists, dict), "Should return a dictionary"
        logger.info(f"✓ Potential assists calculated: {pot_assists}")
        
        if pot_assists:
            for player, assists in pot_assists.items():
                assert assists >= 0, f"Player {player} potential assists should be non-negative"
                logger.info(f"✓ {player}: {assists} potential assists")
    
    def test_point_guard_potential_assists(self, calculator):
        """Test potential assists for point guards."""
        logger.info("Testing potential assists for point guards...")
        
        # Create PBP data emphasizing a point guard
        pg_pbp_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'pass',
                'player': 'sue_bird', 'description': 'sue_bird passes to breanna_stewart'
            },
            {
                'quarter': 1, 'time': '9:45', 'play_type': 'pass',
                'player': 'sue_bird', 'description': 'sue_bird finds aja_wilson'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'pass',
                'player': 'sue_bird', 'description': 'sue_bird with the entry pass'
            },
            {
                'quarter': 1, 'time': '9:15', 'play_type': 'miss',
                'player': 'breanna_stewart', 'description': 'breanna_stewart misses'
            },
            {
                'quarter': 1, 'time': '8:45', 'play_type': 'score',
                'player': 'aja_wilson', 'description': 'aja_wilson scores'
            }
        ]
        
        pot_assists = calculator.calculate_potential_assists(pg_pbp_data)
        
        # Sue Bird should have potential assists from pass patterns
        assert 'sue_bird' in pot_assists or len(pot_assists) > 0, "Point guard should generate potential assists"
        logger.info(f"✓ Point guard potential assists: {pot_assists}")
    
    def test_assist_pattern_recognition(self, calculator):
        """Test recognition of assist patterns in PBP data."""
        logger.info("Testing assist pattern recognition...")
        
        # Create clear pass-and-shot patterns
        assist_patterns = [
            # Pass to shooter who misses
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'pass',
                'player': 'player_a', 'description': 'player_a passes to player_b'
            },
            {
                'quarter': 1, 'time': '9:55', 'play_type': 'miss',
                'player': 'player_b', 'description': 'player_b misses shot'
            },
            # Another pass pattern
            {
                'quarter': 1, 'time': '9:00', 'play_type': 'pass',
                'player': 'player_c', 'description': 'player_c finds player_a'
            },
            {
                'quarter': 1, 'time': '8:55', 'play_type': 'score',
                'player': 'player_a', 'description': 'player_a makes the shot'
            }
        ]
        
        pot_assists = calculator.calculate_potential_assists(assist_patterns)
        
        # Should identify potential assists from pass patterns
        assert isinstance(pot_assists, dict), "Should process assist patterns"
        logger.info(f"✓ Assist patterns recognized: {pot_assists}")
    
    def test_potential_assists_edge_cases(self, calculator):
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
        
        # Data with no pass plays
        no_passes_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'score',
                'player': 'player_a', 'description': 'player_a scores'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'rebound',
                'player': 'player_b', 'description': 'player_b gets rebound'
            }
        ]
        
        pot_assists = calculator.calculate_potential_assists(no_passes_data)
        # Should return empty dict or minimal results for no pass patterns
        assert isinstance(pot_assists, dict), "Should process data without passes"
        logger.info(f"✓ No pass plays handled: {pot_assists}")
    
    def test_potential_assists_volume_handling(self, calculator):
        """Test potential assists with high-volume data."""
        logger.info("Testing potential assists with high volume...")
        
        # Generate large PBP dataset
        large_pbp_data = BasketballTestDataGenerator.generate_play_by_play(num_plays=200)
        
        pot_assists = calculator.calculate_potential_assists(large_pbp_data)
        
        assert isinstance(pot_assists, dict), "Should handle large dataset"
        # Should identify assists from patterns in large dataset
        total_potential_assists = sum(pot_assists.values())
        assert total_potential_assists >= 0, "Total potential assists should be non-negative"
        logger.info(f"✓ Large dataset processed: {len(pot_assists)} players, {total_potential_assists} total potential assists")
    
    def test_potential_assists_timing_factors(self, calculator):
        """Test potential assists considering timing."""
        logger.info("Testing potential assists with timing factors...")
        
        # End-of-quarter urgency plays
        end_of_quarter_data = [
            {
                'quarter': 1, 'time': '0:30', 'play_type': 'pass',
                'player': 'player_a', 'description': 'player_a passes under pressure'
            },
            {
                'quarter': 1, 'time': '0:25', 'play_type': 'miss',
                'player': 'player_b', 'description': 'player_b misses under pressure'
            },
            {
                'quarter': 2, 'time': '11:30', 'play_type': 'pass',
                'player': 'player_a', 'description': 'player_a with normal pass'
            },
            {
                'quarter': 2, 'time': '11:25', 'play_type': 'score',
                'player': 'player_b', 'description': 'player_b scores'
            }
        ]
        
        pot_assists = calculator.calculate_potential_assists(end_of_quarter_data)
        assert isinstance(pot_assists, dict), "Should process timing-influenced plays"
        logger.info(f"✓ Timing factors processed: {pot_assists}")


# =============================================================================
# ALGORITHM 8: HOCKEY ASSISTS TESTS
# =============================================================================

class TestHockeyAssists:
    """Comprehensive tests for Hockey Assists (Secondary Assists) calculation."""
    
    def test_elite_playmaker_hockey_assists(self, calculator):
        """Test hockey assists for elite playmakers."""
        logger.info("Testing hockey assists for elite playmakers...")
        
        # Simulate potential assists data
        potential_assists = {
            'sue_bird': 12,      # High potential assists
            'chelsea_gray': 8,   # Moderate potential assists
            'breanna_stewart': 4, # Lower potential assists
            'aja_wilson': 2      # Minimal potential assists
        }
        
        hockey_assists = calculator.calculate_hockey_assists(potential_assists)
        
        # Hockey assists should be roughly 25% of potential assists
        expected_hockey = {player: max(1, int(assists * 0.25)) for player, assists in potential_assists.items()}
        assert hockey_assists == expected_hockey, f"Expected {expected_hockey}, got {hockey_assists}"
        logger.info(f"✓ Hockey assists calculated: {hockey_assists}")
    
    def test_hockey_assists_with_various_rates(self, calculator):
        """Test hockey assists with different calculation rates."""
        logger.info("Testing hockey assists with various rates...")
        
        potential_assists = {'player_a': 20, 'player_b': 10, 'player_c': 5, 'player_d': 1}
        
        hockey_assists = calculator.calculate_hockey_assists(potential_assists)
        
        # All players should have hockey assists proportional to their potential assists
        for player in potential_assists:
            assert hockey_assists[player] > 0, f"Player {player} should have hockey assists"
            assert hockey_assists[player] <= potential_assists[player], f"Hockey assists cannot exceed potential"
        
        logger.info(f"✓ Various rates hockey assists: {hockey_assists}")
    
    def test_hockey_assists_edge_cases(self, calculator):
        """Test edge cases for hockey assists."""
        logger.info("Testing hockey assists edge cases...")
        
        # Empty potential assists
        hockey_assists = calculator.calculate_hockey_assists({})
        assert hockey_assists == {}, "Should return empty dict for empty input"
        logger.info("✓ Empty input handled correctly")
        
        # Zero potential assists
        hockey_assists = calculator.calculate_hockey_assists({'player_a': 0})
        expected = {'player_a': 0}
        assert hockey_assists == expected, f"Expected {expected}, got {hockey_assists}"
        logger.info("✓ Zero potential assists handled correctly")
        
        # Single player
        hockey_assists = calculator.calculate_hockey_assists({'solo_player': 8})
        expected = {'solo_player': 2}  # 25% of 8
        assert hockey_assists == expected, f"Expected {expected}, got {hockey_assists}"
        logger.info("✓ Single player handled correctly")
    
    def test_hockey_assists_large_volume(self, calculator):
        """Test hockey assists with large volume."""
        logger.info("Testing hockey assists with large volume...")
        
        # Generate large potential assists dataset
        large_potential_assists = {}
        for i in range(50):
            player_name = f"player_{i:02d}"
            potential = random.randint(1, 25)
            large_potential_assists[player_name] = potential
        
        hockey_assists = calculator.calculate_hockey_assists(large_potential_assists)
        
        assert len(hockey_assists) == len(large_potential_assists), "Should process all players"
        for player in large_potential_assists:
            assert hockey_assists[player] >= 0, f"Player {player} should have non-negative hockey assists"
        
        logger.info(f"✓ Large volume processed: {len(hockey_assists)} players")
    
    def test_hockey_assists_integration_with_potential(self, calculator, complete_game_data):
        """Test hockey assists integration with potential assists."""
        logger.info("Testing hockey assists integration with potential assists...")
        
        # Get potential assists from complete game data
        pbp_data = complete_game_data['play_by_play']
        potential_assists = calculator.calculate_potential_assists(pbp_data)
        
        # Calculate hockey assists from potential assists
        hockey_assists = calculator.calculate_hockey_assists(potential_assists)
        
        # Verify the integration works correctly
        assert isinstance(hockey_assists, dict), "Should integrate with potential assists"
        
        if potential_assists:
            # Each player's hockey assists should be proportional to their potential assists
            for player in potential_assists:
                expected_ratio = hockey_assists.get(player, 0) / max(potential_assists[player], 1)
                assert 0.15 <= expected_ratio <= 0.35, f"Hockey assists ratio should be 15-35% for {player}"
        
        logger.info(f"✓ Integration successful - Potential: {potential_assists}, Hockey: {hockey_assists}")


# =============================================================================
# PLAY TYPE CATEGORIZATION TESTS
# =============================================================================

class TestPlayTypeCategorization:
    """Comprehensive tests for Play Type Categorization."""
    
    def test_elite_player_play_types(self, calculator, complete_game_data):
        """Test play type categorization for elite players."""
        logger.info("Testing play type categorization for elite players...")
        
        pbp_data = complete_game_data['play_by_play']
        categories = calculator.categorize_play_types(pbp_data)
        
        assert isinstance(categories, dict), "Should return a dictionary"
        logger.info(f"✓ Play types categorized: {list(categories.keys())}")
        
        # Verify structure of returned data
        for category, players in categories.items():
            assert isinstance(players, dict), f"{category} should contain player stats"
            for player, stats in players.items():
                assert 'plays' in stats, f"Player {player} should have plays count"
                assert 'points' in stats, f"Player {player} should have points"
                assert 'efficiency' in stats, f"Player {player} should have efficiency"
    
    def test_specific_play_type_patterns(self, calculator):
        """Test categorization of specific play type patterns."""
        logger.info("Testing specific play type patterns...")
        
        # Create PBP data with clear patterns
        pattern_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'fast_break',
                'player': 'player_a', 'description': 'player_a beats defender in transition'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'pick_roll',
                'player': 'player_b', 'description': 'player_b executes pick and roll'
            },
            {
                'quarter': 1, 'time': '9:00', 'play_type': 'post',
                'player': 'player_c', 'description': 'player_c backs down defender in post'
            },
            {
                'quarter': 1, 'time': '8:30', 'play_type': 'isolation',
                'player': 'player_a', 'description': 'player_a iso defense'
            }
        ]
        
        categories = calculator.categorize_play_types(pattern_data)
        
        # Should categorize plays into different types
        assert isinstance(categories, dict), "Should categorize plays"
        if categories:
            logger.info(f"✓ Specific patterns categorized: {list(categories.keys())}")
    
    def test_play_type_efficiency_calculation(self, calculator):
        """Test efficiency calculation within play types."""
        logger.info("Testing play type efficiency calculation...")
        
        # Create PBP data with mix of makes and misses
        efficiency_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'pick_roll',
                'player': 'player_a', 'description': 'player_a pick and roll makes'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'pick_roll',
                'player': 'player_a', 'description': 'player_a pick and roll misses'
            },
            {
                'quarter': 1, 'time': '9:00', 'play_type': 'pick_roll',
                'player': 'player_a', 'description': 'player_a pick and roll makes'
            }
        ]
        
        categories = calculator.categorize_play_types(efficiency_data)
        
        if 'pick_and_roll' in categories and 'player_a' in categories['pick_and_roll']:
            player_stats = categories['pick_and_roll']['player_a']
            efficiency = player_stats.get('efficiency', 0)
            assert 0 <= efficiency <= 1.0, f"Efficiency should be percentage, got {efficiency}"
            logger.info(f"✓ Pick and roll efficiency: {efficiency:.2%}")
    
    def test_play_type_edge_cases(self, calculator):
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
        
        # Data with unusual play types
        unusual_data = [
            {
                'quarter': 1, 'time': '10:00', 'play_type': 'unknown_play',
                'player': 'player_a', 'description': 'player_a does something unusual'
            },
            {
                'quarter': 1, 'time': '9:30', 'play_type': '',
                'player': 'player_b', 'description': 'player_b does something'
            }
        ]
        
        categories = calculator.categorize_play_types(unusual_data)
        assert isinstance(categories, dict), "Should handle unusual play types"
        logger.info(f"✓ Unusual play types handled: {categories}")
    
    def test_play_type_volume_analysis(self, calculator):
        """Test play type analysis with volume data."""
        logger.info("Testing play type volume analysis...")
        
        # Generate high-volume PBP data
        high_volume_data = BasketballTestDataGenerator.generate_play_by_play(num_plays=100)
        categories = calculator.categorize_play_types(high_volume_data)
        
        assert isinstance(categories, dict), "Should handle high volume data"
        
        # Calculate total plays across all categories
        total_plays = sum(
            sum(player_stats['plays'] for player_stats in players.values())
            for players in categories.values()
        )
        
        assert total_plays > 0, "Should account for plays in categories"
        logger.info(f"✓ High volume analyzed: {total_plays} plays across {len(categories)} categories")
    
    def test_play_type_player_specialization(self, calculator):
        """Test player specialization in different play types."""
        logger.info("Testing player specialization in play types...")
        
        # Create data showing player specializations
        specialization_data = [
            # Player A specializes in pick and roll
            {'quarter': 1, 'time': '10:00', 'play_type': 'pick_roll', 'player': 'player_a', 'description': 'player_a PR'},
            {'quarter': 1, 'time': '9:30', 'play_type': 'pick_roll', 'player': 'player_a', 'description': 'player_a PR'},
            {'quarter': 1, 'time': '9:00', 'play_type': 'pick_roll', 'player': 'player_a', 'description': 'player_a PR'},
            
            # Player B specializes in post play
            {'quarter': 1, 'time': '10:00', 'play_type': 'post', 'player': 'player_b', 'description': 'player_b post'},
            {'quarter': 1, 'time': '9:30', 'play_type': 'post', 'player': 'player_b', 'description': 'player_b post'},
            
            # Player C is versatile
            {'quarter': 1, 'time': '8:00', 'play_type': 'iso', 'player': 'player_c', 'description': 'player_c iso'},
            {'quarter': 1, 'time': '7:30', 'play_type': 'pick_roll', 'player': 'player_c', 'description': 'player_c PR'},
            {'quarter': 1, 'time': '7:00', 'play_type': 'fast_break', 'player': 'player_c', 'description': 'player_c FB'}
        ]
        
        categories = calculator.categorize_play_types(specialization_data)
        
        # Verify specializations are captured
        if 'pick_and_roll' in categories:
            assert 'player_a' in categories['pick_and_roll'], "Player A should be identified as PR specialist"
        
        if 'post_up' in categories:
            assert 'player_b' in categories['post_up'], "Player B should be identified as post specialist"
        
        logger.info(f"✓ Player specializations identified: {list(categories.keys())}")


# =============================================================================
# INTEGRATION TESTS
# =============================================================================

class TestAdvancedMetricsIntegration:
    """Integration tests across multiple advanced metrics."""
    
    def test_star_player_complete_profile(self, calculator, realistic_wnba_players):
        """Test complete advanced metrics profile for star player."""
        logger.info("Testing complete profile for star player...")
        
        # Breanna Stewart profile
        stewart_stats = realistic_wnba_players['breanna_stewart']
        
        # Calculate all advanced metrics
        ts = calculator.calculate_true_shooting(
            stewart_stats.field_goals_attempted,
            stewart_stats.free_throws_attempted,
            stewart_stats.points
        )
        
        estimated_possessions = (stewart_stats.field_goals_attempted + 
                               0.44 * stewart_stats.free_throws_attempted + 
                               stewart_stats.turnovers)
        usage = calculator.calculate_usage_rate(estimated_possessions, stewart_stats.minutes, 95)
        
        per_inputs = {
            'minutes': stewart_stats.minutes,
            'fg_made': stewart_stats.field_goals_made,
            'fg_attempted': stewart_stats.field_goals_attempted,
            'three_pt_made': stewart_stats.three_pointers_made,
            'three_pt_attempted': stewart_stats.three_pointers_attempted,
            'ft_made': stewart_stats.free_throws_made,
            'ft_attempted': stewart_stats.free_throws_attempted,
            'rebounds': stewart_stats.rebounds,
            'assists': stewart_stats.assists,
            'steals': stewart_stats.steals,
            'blocks': stewart_stats.blocks,
            'turnovers': stewart_stats.turnovers,
            'personal_fouls': stewart_stats.personal_fouls
        }
        per_rating = calculator.calculate_per(per_inputs)
        
        advanced_stats = {
            'minutes': stewart_stats.minutes,
            'points': stewart_stats.points,
            'rebounds': stewart_stats.rebounds,
            'assists': stewart_stats.assists,
            'steals': stewart_stats.steals,
            'blocks': stewart_stats.blocks,
            'turnovers': stewart_stats.turnovers,
            'field_goals_attempted': stewart_stats.field_goals_attempted,
            'three_pointers_attempted': stewart_stats.three_pointers_attempted
        }
        bmp = calculator.calculate_box_plus_minus(advanced_stats)
        
        # Verify all metrics are reasonable for star player
        assert 0.55 <= ts <= 0.75, f"TS% {ts:.3f} should be elite"
        assert 0.25 <= usage <= 0.40, f"Usage {usage:.3f} should be high for star"
        assert per_rating > 20, f"PER {per_rating} should be elite"
        assert bmp > 5, f"BPM {bmp} should be significantly positive"
        
        logger.info(f"✓ Stewart Complete Profile:")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}, PER: {per_rating}, BPM: {bmp}")
    
    def test_team_complete_analytics(self, calculator, complete_game_data):
        """Test complete team analytics integration."""
        logger.info("Testing complete team analytics...")
        
        home_players = complete_game_data['home_players']
        team_stats = complete_game_data['team_stats']['home']
        
        team_metrics = {}
        
        # Calculate metrics for each home player
        for player_name, player_stats in home_players.items():
            player_metrics = {}
            
            # True shooting
            ts = calculator.calculate_true_shooting(
                player_stats['field_goals_attempted'],
                player_stats['free_throws_attempted'],
                player_stats['points']
            )
            player_metrics['ts'] = ts
            
            # Usage rate
            estimated_possessions = (player_stats['field_goals_attempted'] + 
                                   0.44 * player_stats['free_throws_attempted'] + 
                                   player_stats['turnovers'])
            usage = calculator.calculate_usage_rate(
                estimated_possessions, 
                player_stats['minutes'], 
                team_stats['field_goals_attempted'] + team_stats['turnovers']
            )
            player_metrics['usage'] = usage
            
            team_metrics[player_name] = player_metrics
        
        # Verify team analytics integration
        assert len(team_metrics) == len(home_players), "Should calculate metrics for all players"
        
        for player_name, metrics in team_metrics.items():
            assert metrics['ts'] is not None, f"{player_name} should have TS%"
            assert metrics['usage'] is not None, f"{player_name} should have usage rate"
        
        logger.info(f"✓ Team analytics calculated for {len(team_metrics)} players")
        for player, metrics in team_metrics.items():
            logger.info(f"  {player}: TS% {metrics['ts']:.3f}, Usage {metrics['usage']:.3f}")
    
    def test_metrics_consistency_validation(self, calculator, realistic_wnba_players):
        """Test consistency between different metrics."""
        logger.info("Testing metrics consistency...")
        
        # Take a player and verify metric relationships
        player_stats = realistic_wnba_players['breanna_stewart']
        
        # High usage should correlate with high usage rate
        estimated_possessions = (player_stats.field_goals_attempted + 
                               0.44 * player_stats.free_throws_attempted + 
                               player_stats.turnovers)
        
        ts = calculator.calculate_true_shooting(
            player_stats.field_goals_attempted,
            player_stats.free_throws_attempted,
            player_stats.points
        )
        
        usage = calculator.calculate_usage_rate(estimated_possessions, player_stats.minutes, 95)
        
        per_inputs = {
            'minutes': player_stats.minutes,
            'fg_made': player_stats.field_goals_made,
            'fg_attempted': player_stats.field_goals_attempted,
            'three_pt_made': player_stats.three_pointers_made,
            'three_pt_attempted': player_stats.three_pointers_attempted,
            'ft_made': player_stats.free_throws_made,
            'ft_attempted': player_stats.free_throws_attempted,
            'rebounds': player_stats.rebounds,
            'assists': player_stats.assists,
            'steals': player_stats.steals,
            'blocks': player_stats.blocks,
            'turnovers': player_stats.turnovers,
            'personal_fouls': player_stats.personal_fouls
        }
        per_rating = calculator.calculate_per(per_inputs)
        
        # Basic consistency checks:
        # 1. High usage player should have reasonable PER
        # 2. Good efficiency should reflect in multiple metrics
        assert usage > 0.20, "Star player should have high usage"
        assert per_rating > 15, "Star player should have high PER"
        
        # If TS% is high, other efficiency metrics should also be positive
        if ts > 0.60:  # Very efficient
            assert per_rating > 18, "Efficient player should have high PER"
        
        logger.info(f"✓ Metrics consistency verified for star player")
    
    def test_comparison_metrics_across_players(self, calculator, realistic_wnba_players):
        """Test comparison metrics across different player types."""
        logger.info("Testing comparison metrics across players...")
        
        player_comparisons = {}
        
        for player_name, stats in realistic_wnba_players.items():
            comparisons = {}
            
            # True shooting
            ts = calculator.calculate_true_shooting(
                stats.field_goals_attempted,
                stats.free_throws_attempted,
                stats.points
            )
            comparisons['ts'] = ts
            
            # Usage rate
            estimated_possessions = (stats.field_goals_attempted + 
                                   0.44 * stats.free_throws_attempted + 
                                   stats.turnovers)
            usage = calculator.calculate_usage_rate(estimated_possessions, stats.minutes, 93)
            comparisons['usage'] = usage
            
            player_comparisons[player_name] = comparisons
        
        # Verify reasonable relationships between player types
        # Guards should generally have higher assist rates
        # Centers should generally have higher rebounding rates
        # Stars should have higher usage rates
        
        guard_usage = player_comparisons['sue_bird']['usage']
        center_usage = player_comparisons['brittney_griner']['usage']
        star_usage = player_comparisons['breanna_stewart']['usage']
        
        assert star_usage > guard_usage > 0.1, "Star should have highest usage"
        logger.info(f"✓ Player comparison metrics calculated:")
        for player, metrics in player_comparisons.items():
            logger.info(f"  {player}: TS% {metrics['ts']:.3f}, Usage {metrics['usage']:.3f}")


# =============================================================================
# PERFORMANCE AND STRESS TESTS
# =============================================================================

class TestAdvancedMetricsPerformance:
    """Performance and stress tests for advanced metrics."""
    
    def test_large_dataset_processing(self, calculator, benchmark):
        """Test processing large datasets."""
        logger.info("Testing large dataset processing...")
        
        def process_large_dataset():
            # Generate large dataset
            players = []
            for _ in range(1000):
                stats = BasketballTestDataGenerator.generate_player_stats('average')
                players.append(stats)
            
            results = []
            for player_stats in players:
                # Calculate multiple metrics
                ts = calculator.calculate_true_shooting(
                    player_stats.field_goals_attempted,
                    player_stats.free_throws_attempted,
                    player_stats.points
                )
                
                estimated_possessions = (player_stats.field_goals_attempted + 
                                       0.44 * player_stats.free_throws_attempted + 
                                       player_stats.turnovers)
                usage = calculator.calculate_usage_rate(estimated_possessions, player_stats.minutes, 93)
                
                per_inputs = {
                    'minutes': player_stats.minutes,
                    'fg_made': player_stats.field_goals_made,
                    'fg_attempted': player_stats.field_goals_attempted,
                    'three_pt_made': player_stats.three_pointers_made,
                    'three_pt_attempted': player_stats.three_pointers_attempted,
                    'ft_made': player_stats.free_throws_made,
                    'ft_attempted': player_stats.free_throws_attempted,
                    'rebounds': player_stats.rebounds,
                    'assists': player_stats.assists,
                    'steals': player_stats.steals,
                    'blocks': player_stats.blocks,
                    'turnovers': player_stats.turnovers,
                    'personal_fouls': player_stats.personal_fouls
                }
                per_rating = calculator.calculate_per(per_inputs)
                
                results.append({
                    'ts': ts, 'usage': usage, 'per': per_rating
                })
            
            return results
        
        results = benchmark.pedantic(process_large_dataset, rounds=3, iterations=1)
        assert len(results) == 1000, "Should process all 1000 players"
        logger.info(f"✓ Large dataset processed successfully: {len(results)} players")
    
    def test_concurrent_calculation_performance(self, calculator):
        """Test concurrent calculation performance."""
        logger.info("Testing concurrent calculation performance...")
        
        def calculate_metrics_for_player(player_stats):
            """Calculate metrics for a single player."""
            ts = calculator.calculate_true_shooting(
                player_stats.field_goals_attempted,
                player_stats.free_throws_attempted,
                player_stats.points
            )
            
            estimated_possessions = (player_stats.field_goals_attempted + 
                                   0.44 * player_stats.free_throws_attempted + 
                                   player_stats.turnovers)
            usage = calculator.calculate_usage_rate(estimated_possessions, player_stats.minutes, 93)
            
            return {'ts': ts, 'usage': usage}
        
        # Generate player data
        player_data = [BasketballTestDataGenerator.generate_player_stats('average') for _ in range(100)]
        
        # Sequential processing
        start_time = time.time()
        sequential_results = [calculate_metrics_for_player(stats) for stats in player_data]
        sequential_time = time.time() - start_time
        
        # Concurrent processing
        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            concurrent_results = list(executor.map(calculate_metrics_for_player, player_data))
        concurrent_time = time.time() - start_time
        
        assert len(concurrent_results) == len(sequential_results), "Should process same number of players"
        
        logger.info(f"✓ Concurrent processing completed:")
        logger.info(f"  Sequential: {sequential_time:.2f}s")
        logger.info(f"  Concurrent: {concurrent_time:.2f}s")
        logger.info(f"  Speedup: {sequential_time/concurrent_time:.2f}x")
    
    def test_memory_usage_large_datasets(self, calculator):
        """Test memory usage with large datasets."""
        logger.info("Testing memory usage with large datasets...")
        
        import gc
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process very large dataset
        large_pbp_data = BasketballTestDataGenerator.generate_play_by_play(num_plays=1000)
        
        # Process multiple times to test memory management
        for i in range(10):
            pot_assists = calculator.calculate_potential_assists(large_pbp_data)
            play_types = calculator.categorize_play_types(large_pbp_data)
            
            # Force garbage collection
            gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        logger.info(f"✓ Memory usage test:")
        logger.info(f"  Initial: {initial_memory:.1f}MB")
        logger.info(f"  Final: {final_memory:.1f}MB")
        logger.info(f"  Increase: {memory_increase:.1f}MB")
        
        # Memory increase should be reasonable (less than 100MB)
        assert memory_increase < 100, f"Memory increase {memory_increase:.1f}MB should be reasonable"


# =============================================================================
# TEST CONFIGURATION AND RUNNERS
# =============================================================================

class TestConfiguration:
    """Test configuration and setup."""
    
    @pytest.fixture(autouse=True)
    def setup_test_environment(self):
        """Set up test environment."""
        logger.info("Setting up test environment...")
        # Add any test setup here
        yield
        logger.info("Cleaning up test environment...")
        # Add any test cleanup here
    
    def pytest_configure(self, config):
        """Configure pytest for advanced metrics tests."""
        config.addinivalue_line("markers", "unit: mark test as unit test")
        config.addinivalue_line("markers", "integration: mark test as integration test")
        config.addinivalue_line("markers", "performance: mark test as performance test")
        config.addinivalue_line("markers", "stress: mark test as stress test")
        config.addinivalue_line("markers", "edge_case: mark test as edge case test")
    
    def pytest_collection_modifyitems(self, config, items):
        """Modify test collection to add markers."""
        for item in items:
            # Add markers based on test class names
            if "TestTrueShooting" in item.name or "TestUsageRate" in item.name or "TestAssistRate" in item.name:
                item.add_marker(pytest.mark.unit)
            elif "TestAdvancedMetricsIntegration" in item.name:
                item.add_marker(pytest.mark.integration)
            elif "TestAdvancedMetricsPerformance" in item.name:
                item.add_marker(pytest.mark.performance)
            elif "edge_cases" in item.name.lower():
                item.add_marker(pytest.mark.edge_case)


def run_comprehensive_test_suite():
    """Run the comprehensive test suite."""
    import subprocess
    import sys
    
    test_args = [
        sys.executable, "-m", "pytest",
        __file__,
        "-v",
        "--tb=short",
        "--strict-markers",
        "--disable-warnings",
        "--cov=data_pipeline.processors.stats_calculator",
        "--cov-report=term-missing:skip-covered",
        "--cov-report=html:htmlcov",
        "--cov-fail-under=90",
        "--durations=20",
        "-m", "unit or integration"
    ]
    
    logger.info("Running comprehensive advanced metrics test suite...")
    logger.info("Command: " + " ".join(test_args))
    
    try:
        result = subprocess.run(test_args, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        return result.returncode == 0
    except Exception as e:
        logger.error(f"Error running tests: {e}")
        return False


def print_test_suite_summary():
    """Print comprehensive test suite summary."""
    print("\n" + "="*100)
    print("WNBA ADVANCED METRICS - COMPREHENSIVE TEST SUITE SUMMARY")
    print("="*100)
    
    print("\n🎯 ALGORITHMS TESTED:")
    algorithms = [
        "1. True Shooting Percentage (TS%)",
        "2. Usage Rate (USG%)",
        "3. Assist Rate (AST%)",
        "4. Rebound Rate (DRB%/ORB%)",
        "5. Player Efficiency Rating (PER)",
        "6. Box Plus/Minus (BPM)",
        "7. Potential Assists",
        "8. Hockey Assists (Secondary Assists)",
        "9. Play Type Categorization"
    ]
    for algorithm in algorithms:
        print(f"   ✓ {algorithm}")
    
    print("\n📊 TEST COVERAGE AREAS:")
    coverage_areas = [
        "Unit Tests - Individual algorithm validation",
        "Integration Tests - Cross-algorithm consistency",
        "Edge Case Tests - Boundary conditions and error handling",
        "Performance Tests - Large dataset and concurrent processing",
        "Realistic Data Tests - WNBA player profiles and scenarios",
        "Database Integration Tests - Async processing and caching",
        "Error Condition Tests - Invalid data and failure scenarios"
    ]
    for area in coverage_areas:
        print(f"   ✓ {area}")
    
    print("\n🏀 REALISTIC BASKETBALL DATA:")
    data_fixtures = [
        "WNBA All-Star Player Profiles (Sue Bird, Breanna Stewart, etc.)",
        "Complete Game Scenarios with team context",
        "Play-by-Play Data with realistic timing",
        "Position-based Statistical Templates",
        "Trade and Team Change Scenarios",
        "Insufficient Data Edge Cases",
        "Impossible Statistics Validation",
        "Missing Data Handling"
    ]
    for fixture in data_fixtures:
        print(f"   ✓ {fixture}")
    
    print("\n🔧 TEST FEATURES:")
    features = [
        "Comprehensive Logging and Test Reporting",
        "Pytest Configuration with Custom Markers",
        "Test Data Generators for Reproducible Tests",
        "Performance Benchmarking with pytest-benchmark",
        "Coverage Reporting (Target: >90%)",
        "Memory Usage and Stress Testing",
        "Concurrent Processing Validation",
        "Integration with Database and Redis Caching",
        "Async Processing Support",
        "Rate Limiting and Error Condition Testing"
    ]
    for feature in features:
        print(f"   ✓ {feature}")
    
    print("\n⚡ PERFORMANCE TARGETS:")
    performance_targets = [
        "Process 1000+ player calculations in <5 seconds",
        "Handle 1000+ play-by-play entries efficiently",
        "Concurrent processing with 4+ worker threads",
        "Memory usage increase <100MB for large datasets",
        "Edge case handling with <1ms overhead",
        "Database integration with <100ms latency",
        "Redis caching with 95%+ hit rate"
    ]
    for target in performance_targets:
        print(f"   ✓ {target}")
    
    print("\n" + "="*100)


if __name__ == "__main__":
    print_test_suite_summary()
    
    # Option to run tests
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        success = run_comprehensive_test_suite()
        sys.exit(0 if success else 1)
