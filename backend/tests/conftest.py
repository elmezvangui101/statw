"""
Comprehensive test configuration and utilities for WNBA Analytics Backend.

This module provides pytest configuration, shared fixtures, and test utilities
for testing the WNBA data pipeline, API endpoints, and data quality systems.

Features:
- Database test fixtures with automatic setup/teardown
- Sample WNBA data generators for teams, players, games, stats
- Mock API configurations for external services
- Performance benchmarking utilities
- Data validation helpers
- Async test configuration
- Continuous integration setup
- Test environment configuration
"""

import asyncio
import os
import tempfile
import time
import uuid
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Generator, List, Optional, Union
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from faker import Faker
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import AsyncSession, AsyncSessionPool
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Import models from the application
import sys
sys.path.append(str(Path(__file__).parent.parent))

from app.models.data_pipeline import (
    BasePipelineModel, TeamInfo, PlayerInfo, GameInfo, PlayerStats, 
    AdvancedStats, ShotData, PlayByPlayEntry, PotentialAssist, 
    HockeyAssist, PlayTypeData, DataQualityReport,
    GameStatus, SeasonType, Position, ShotResult, PlayType
)
from app.models.data_quality import (
    BaseQualityModel, QualityMetric, DataFreshness, DataAnomaly,
    DataSourceStatus as DQDataSourceStatus, ProcessingError, QualityScoreSummary,
    QualityTrend, SystemHealth, DashboardMetrics, ValidationRequest,
    ValidationResponse, ExportRequest, PaginatedResponse, FilterOptions,
    APIResponse, RealtimeUpdate, AlertConfiguration,
    HealthStatus, DataSourceStatus, QualityScoreLevel, ValidationSeverity,
    TrendDirection
)


# =============================================================================
# TEST CONFIGURATION AND ENVIRONMENT SETUP
# =============================================================================

# Test environment configuration
TEST_ENV_VARS = {
    # Database
    "TEST_DATABASE_URL": "sqlite+aiosqlite:///:memory:",
    "DATABASE_URL": "sqlite+aiosqlite:///:memory:",
    
    # API Configuration
    "API_V1_STR": "/api/v1",
    "PROJECT_NAME": "WNBA Analytics Test",
    "ENVIRONMENT": "test",
    "DEBUG": "true",
    
    # WNBA API Mock
    "WNBA_API_BASE_URL": "https://test-api.wnba.com/v2",
    "WNBA_API_KEY": "test-api-key-12345",
    "WNBA_API_RATE_LIMIT": "1000",
    
    # External Services
    "REDIS_URL": "redis://localhost:6379/15",
    "ELASTICSEARCH_URL": "http://localhost:9200",
    
    # Monitoring & Logging
    "LOG_LEVEL": "DEBUG",
    "MONITORING_ENABLED": "false",
    "ALERTS_ENABLED": "false",
    
    # Test Settings
    "TEST_TIMEOUT": "30",
    "PERF_TEST_ITERATIONS": "10",
    "COVERAGE_THRESHOLD": "80"
}


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Set up test environment variables."""
    original_env = {}
    for key, value in TEST_ENV_VARS.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value
    
    yield
    
    # Restore original environment
    for key, original_value in original_env.items():
        if original_value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = original_value


# =============================================================================
# PYTEST CONFIGURATION
# =============================================================================

def pytest_configure(config):
    """Configure pytest with custom markers and settings."""
    config.addinivalue_line(
        "markers", "unit: Unit tests for individual components"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests for component interactions"
    )
    config.addinivalue_line(
        "markers", "api: API endpoint tests"
    )
    config.addinivalue_line(
        "markers", "database: Database-related tests"
    )
    config.addinivalue_line(
        "markers", "slow: Slow-running tests"
    )
    config.addinivalue_line(
        "markers", "performance: Performance and load tests"
    )
    config.addinivalue_line(
        "markers", "data_quality: Data quality and validation tests"
    )
    config.addinivalue_line(
        "markers", "external_api: Tests requiring external API mocking"
    )
    config.addinivalue_line(
        "markers", "async_test: Asynchronous test functions"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test paths."""
    for item in items:
        # Add markers based on test file location
        if "test_api" in item.nodeid:
            item.add_marker(pytest.mark.api)
        elif "test_database" in item.nodeid or "test_db" in item.nodeid:
            item.add_marker(pytest.mark.database)
        elif "test_performance" in item.nodeid:
            item.add_marker(pytest.mark.performance)
        elif "test_data_quality" in item.nodeid:
            item.add_marker(pytest.mark.data_quality)


# =============================================================================
# FAKE DATA GENERATORS
# =============================================================================

faker = Faker()
Faker.seed(12345)  # For reproducible test data


class WNBADataGenerator:
    """Generate realistic WNBA test data."""
    
    # Real WNBA team data for authenticity
    WNBA_TEAMS = [
        {"team_id": 1660615785, "team_name": "Las Vegas Aces", "city": "Las Vegas", "abbreviation": "LVA", "conference": "Western"},
        {"team_id": 1611661323, "team_name": "Seattle Storm", "city": "Seattle", "abbreviation": "SEA", "conference": "Western"},
        {"team_id": 203471, "team_name": "Phoenix Mercury", "city": "Phoenix", "abbreviation": "PHX", "conference": "Western"},
        {"team_id": 203511, "team_name": "Los Angeles Sparks", "city": "Los Angeles", "abbreviation": "LAS", "conference": "Western"},
        {"team_id": 203487, "team_name": "Dallas Wings", "city": "Dallas", "abbreviation": "DAL", "conference": "Western"},
        {"team_id": 203485, "team_name": "Minnesota Lynx", "city": "Minneapolis", "abbreviation": "MIN", "conference": "Western"},
        {"team_id": 203477, "team_name": "Chicago Sky", "city": "Chicago", "abbreviation": "CHI", "conference": "Eastern"},
        {"team_id": 203475, "team_name": "Connecticut Sun", "city": "Uncasville", "abbreviation": "CON", "conference": "Eastern"},
        {"team_id": 203467, "team_name": "Washington Mystics", "city": "Washington", "abbreviation": "WAS", "conference": "Eastern"},
        {"team_id": 203483, "team_name": "Indiana Fever", "city": "Indianapolis", "abbreviation": "IND", "conference": "Eastern"},
        {"team_id": 203489, "team_name": "New York Liberty", "city": "New York", "abbreviation": "NYL", "conference": "Eastern"},
        {"team_id": 203479, "team_name": "Atlanta Dream", "city": "Atlanta", "abbreviation": "ATL", "conference": "Eastern"},
    ]
    
    TEAM_COLORS = [
        {"primary": "#C8102E", "secondary": "#000000"},
        {"primary": "#005778", "secondary": "#FDC82F"},
        {"primary": "#1D1160", "secondary": "#E31837"},
        {"primary": "#552583", "secondary": "#FDB927"},
        {"primary": "#C8102E", "secondary": "#002B5E"},
        {"primary": "#0C2340", "secondary": "#8FBC8F"},
        {"primary": "#C8102E", "secondary": "#041E42"},
        {"primary": "#A7B9C6", "secondary": "#FF671F"},
        {"primary": "#002B5E", "secondary": "#E31837"},
        {"primary": "#002D62", "secondary": "#FDBB30"},
        {"primary": "#000000", "secondary": "#C4CED4"},
        {"primary": "#C8102E", "secondary": "#A7A9AC"},
    ]
    
    VENUES = [
        {"name": "Michelob ULTRA Arena", "capacity": 12000},
        {"name": "Climate Pledge Arena", "capacity": 18100},
        {"name": "Footprint Center", "capacity": 18055},
        {"name": "Crypto.com Arena", "capacity": 19000},
        {"name": "College Park Center", "capacity": 7000},
        {"name": "Target Center", "capacity": 17476},
        {"name": "Wintrust Arena", "capacity": 10387},
        {"name": "Mohegan Sun Arena", "capacity": 10223},
        {"name": "Capital One Arena", "capacity": 20356},
        {"name": "Gainbridge Fieldhouse", "capacity": 17274},
        {"name": "Barclays Center", "capacity": 17732},
        {"name": "Gateway Center Arena", "capacity": 3500},
    ]
    
    PLAYER_NAMES = [
        "A'ja Wilson", "Breanna Stewart", "Diana Taurasi", "Sue Bird",
        "Candace Parker", "Sylvia Fowles", "Tina Charles", "Nneka Ogwumike",
        "Elena Delle Donne", "Angel McCoughtry", "Maya Moore", "Skylar Diggins-Smith",
        "Alyssa Thomas", "Sabrina Ionescu", "Kelsey Plum", "Chelsea Gray",
        "Jewell Loyd", "Napheesa Collier", "Ariya Crook", "Satou Sabally",
        "Kayla McBride", "Betnijah Laney", "Courtney Vandersloot", "Allie Quigley",
        "Jonquel Jones", "Breanna Stewart", "Courtney Williams", "Myisha Hines-Allen",
        "Lindsey Harding", "Kim Mulkey", "Stacey Dales", "Rebecca Lobo"
    ]
    
    COLLEGES = [
        "University of South Carolina", "University of Connecticut", "University of Arizona",
        "University of Notre Dame", "University of California, Berkeley", "University of Minnesota",
        "University of Maryland", "Stanford University", "University of Texas",
        "University of Louisville", "University of Tennessee", "Duke University",
        "University of Michigan", "University of North Carolina", "University of Oregon",
        "Gonzaga University", "University of Virginia", "University of Iowa"
    ]
    
    @classmethod
    def generate_team(cls, team_index: int = None, **overrides) -> TeamInfo:
        """Generate a team information record."""
        if team_index is None:
            team_index = faker.random_int(0, len(cls.WNBA_TEAMS) - 1)
        
        team_data = cls.WNBA_TEAMS[team_index]
        colors = cls.TEAM_COLORS[team_index]
        venue = cls.VENUES[team_index]
        
        # Merge base data with overrides
        team_info = {
            "team_id": team_data["team_id"],
            "team_name": team_data["team_name"],
            "city": team_data["city"],
            "abbreviation": team_data["abbreviation"],
            "conference": team_data["conference"],
            "primary_color": colors["primary"],
            "secondary_color": colors["secondary"],
            "venue_name": venue["name"],
            "venue_capacity": venue["capacity"],
            "active": True,
            "founded_year": faker.random_int(choice=[2018, 2019, 2020, 2021]),
            "data_source": "wnba_api",
            **overrides
        }
        
        return TeamInfo(**team_info)
    
    @classmethod
    def generate_player(cls, team_id: int = None, **overrides) -> PlayerInfo:
        """Generate a player information record."""
        full_name = faker.random_element(cls.PLAYER_NAMES)
        first_name, last_name = full_name.split(" ", 1)
        
        player_info = {
            "player_id": faker.random_int(min=1000000, max=9999999),
            "first_name": first_name,
            "last_name": last_name,
            "position": faker.random_element(list(Position)),
            "height": faker.random_int(min=65, max=80),
            "weight": faker.random_int(min=140, max=240),
            "date_of_birth": faker.date_of_birth(minimum_age=20, maximum_age=40).date(),
            "nationality": faker.random_element(["USA", "Canada", "Australia", "France"]),
            "college": faker.random_element(cls.COLLEGES),
            "college_class": faker.random_element(["Freshman", "Sophomore", "Junior", "Senior"]),
            "draft_year": faker.random_int(min=2010, max=2024),
            "draft_round": faker.random_int(min=1, max=3),
            "draft_pick": faker.random_int(min=1, max=60),
            "current_team_id": team_id or faker.random_element(cls.WNBA_TEAMS)["team_id"],
            "jersey_number": faker.random_int(min=0, max=99),
            "active": faker.random_element([True, True, True, False]),  # Mostly active
            **overrides
        }
        
        return PlayerInfo(**player_info)
    
    @classmethod
    def generate_game(cls, home_team_id: int = None, away_team_id: int = None, **overrides) -> GameInfo:
        """Generate a game information record."""
        # Ensure different teams
        teams = cls.WNBA_TEAMS
        if home_team_id is None:
            home_team_id = faker.random_element(teams)["team_id"]
        if away_team_id is None:
            away_team_id = faker.random_element([t for t in teams if t["team_id"] != home_team_id])["team_id"]
        
        # Random date within season
        game_date = faker.date_between_dates(date_start=date(2024, 5, 1), date_end=date(2024, 9, 30))
        
        # Determine status
        status = faker.random_element(list(GameStatus))
        
        game_info = {
            "game_id": faker.random_int(min=12000000, max=12999999),
            "season": 2024,
            "season_type": faker.random_element(list(SeasonType)),
            "game_date": game_date,
            "game_time": faker.time(pattern="%H:%M"),
            "home_team_id": home_team_id,
            "away_team_id": away_team_id,
            "venue_name": faker.random_element(cls.VENUES)["name"],
            "venue_city": faker.city(),
            "status": status,
            "home_score": faker.random_int(min=60, max=120) if status == GameStatus.FINAL else None,
            "away_score": faker.random_int(min=60, max=120) if status == GameStatus.FINAL else None,
            "attendance": faker.random_int(min=5000, max=18000) if status == GameStatus.FINAL else None,
            "officials": [faker.name(), faker.name(), faker.name()],
            "game_duration": "2:15:32" if status == GameStatus.FINAL else None,
            "periods_played": 4,
            **overrides
        }
        
        return GameInfo(**game_info)
    
    @classmethod
    def generate_player_stats(cls, game_id: int, player_id: int, team_id: int, **overrides) -> PlayerStats:
        """Generate player statistics record."""
        field_goals_made = faker.random_int(min=0, max=15)
        field_goals_attempted = faker.random_int(min=field_goals_made, max=25)
        three_pointers_made = faker.random_int(min=0, max=min(field_goals_made, 8))
        three_pointers_attempted = faker.random_int(min=three_pointers_made, max=min(field_goals_attempted, 12))
        free_throws_made = faker.random_int(min=0, max=10)
        free_throws_attempted = faker.random_int(min=free_throws_made, max=12)
        
        offensive_rebounds = faker.random_int(min=0, max=8)
        defensive_rebounds = faker.random_int(min=0, max=15)
        total_rebounds = offensive_rebounds + defensive_rebounds
        
        points = field_goals_made * 2 + three_pointers_made + free_throws_made
        
        stats = {
            "game_id": game_id,
            "player_id": player_id,
            "team_id": team_id,
            "minutes": faker.random_int(min=5, max=48),
            "field_goals_made": field_goals_made,
            "field_goals_attempted": field_goals_attempted,
            "three_pointers_made": three_pointers_made,
            "three_pointers_attempted": three_pointers_attempted,
            "free_throws_made": free_throws_made,
            "free_throws_attempted": free_throws_attempted,
            "offensive_rebounds": offensive_rebounds,
            "defensive_rebounds": defensive_rebounds,
            "total_rebounds": total_rebounds,
            "assists": faker.random_int(min=0, max=12),
            "steals": faker.random_int(min=0, max=5),
            "blocks": faker.random_int(min=0, max=4),
            "turnovers": faker.random_int(min=0, max=6),
            "personal_fouls": faker.random_int(min=0, max=6),
            "points": points,
            "plus_minus": faker.random_int(min=-30, max=30),
            **overrides
        }
        
        return PlayerStats(**stats)
    
    @classmethod
    def generate_play_by_play(cls, game_id: int, play_number: int = 1, **overrides) -> PlayByPlayEntry:
        """Generate a play-by-play entry."""
        play_types = list(PlayType)
        
        pbp = {
            "game_id": game_id,
            "play_id": faker.random_int(min=1000000, max=9999999),
            "play_number": play_number,
            "period": faker.random_int(min=1, max=4),
            "time_remaining": f"{faker.random_int(min=0, max=12):02d}:{faker.random_int(min=0, max=59):02d}",
            "play_type": faker.random_element(play_types),
            "description": faker.sentence(nb_words=8),
            "player1_id": faker.random_int(min=1000000, max=9999999),
            "team1_id": faker.random_element(cls.WNBA_TEAMS)["team_id"],
            "home_score_after": faker.random_int(min=50, max=100),
            "away_score_after": faker.random_int(min=50, max=100),
            "video_available": True,
            **overrides
        }
        
        return PlayByPlayEntry(**pbp)
    
    @classmethod
    def generate_shot_data(cls, game_id: int, player_id: int, team_id: int, **overrides) -> ShotData:
        """Generate shot attempt data."""
        shot_zones = ["restricted_area", "in_the_paint_non_ra", "mid_range", 
                     "left_corner_3", "right_corner_3", "above_the_break_3"]
        
        shot = {
            "game_id": game_id,
            "player_id": player_id,
            "team_id": team_id,
            "shot_id": faker.random_int(min=1000000, max=9999999),
            "x_coordinate": faker.random_int(min=-25, max=25),
            "y_coordinate": faker.random_int(min=0, max=47),
            "shot_type": faker.random_element(["jump_shot", "layup", "dunk", "hook_shot"]),
            "shot_zone": faker.random_element(shot_zones),
            "shot_distance": faker.random_int(min=0, max=50),
            "made": faker.random_element([True, False, False, False]),  # ~25% make rate
            "shot_value": faker.random_element([2, 2, 2, 2, 3]) if faker.random_int(min=22, max=50) >= 22 else 2,
            "period": faker.random_int(min=1, max=4),
            "time_remaining": f"{faker.random_int(min=0, max=12):02d}:{faker.random_int(min=0, max=59):02d}",
            "assisted": faker.random_element([True, False, False]),
            "contested": faker.random_element([True, False]),
            "shot_clock": faker.random_int(min=5, max=24),
            **overrides
        }
        
        return ShotData(**shot)
    
    @classmethod
    def generate_quality_metric(cls, **overrides) -> QualityMetric:
        """Generate a quality metric."""
        metric = {
            "metric_name": faker.random_element([
                "data_completeness", "data_accuracy", "data_consistency", 
                "data_timeliness", "referential_integrity"
            ]),
            "metric_category": faker.random_element(["completeness", "accuracy", "consistency"]),
            "score": faker.random_int(min=60, max=100),
            "score_level": faker.random_element(list(QualityScoreLevel)),
            "trend_direction": faker.random_element(list(TrendDirection)),
            "trend_percentage": faker.random_int(min=-20, max=20),
            "data_source": "wnba_api",
            **overrides
        }
        
        return QualityMetric(**metric)


# =============================================================================
# TEST DATABASE SETUP AND TEARDOWN
# =============================================================================

@pytest.fixture(scope="session")
def test_engine():
    """Create test database engine."""
    # Use SQLite in-memory database for tests
    engine = create_engine(
        "sqlite:///:memory:",
        poolclass=StaticPool,
        echo=False,
        connect_args={"check_same_thread": False},
        future=True
    )
    
    yield engine
    
    engine.dispose()


@pytest.fixture(scope="session")
def test_database_sessionmaker():
    """Database session factory for testing."""
    return sessionmaker()


@pytest.fixture(scope="function")
def test_db_session(test_engine, test_database_sessionmaker):
    """Create a fresh database session for each test."""
    # Import models and create tables
    from app.models.data_pipeline import BasePipelineModel
    from app.models.data_quality import BaseQualityModel
    
    # Create all tables
    BasePipelineModel.metadata.create_all(bind=test_engine)
    BaseQualityModel.metadata.create_all(bind=test_engine)
    
    # Create session
    session = test_database_sessionmaker(bind=test_engine)
    
    yield session
    
    # Cleanup
    session.rollback()
    session.close()
    
    # Drop all tables
    BaseQualityModel.metadata.drop_all(bind=test_engine)
    BasePipelineModel.metadata.drop_all(bind=test_engine)


# =============================================================================
# ASYNC DATABASE FIXTURES
# =============================================================================

@pytest_asyncio.fixture(scope="session")
async def async_test_engine():
    """Create async test database engine."""
    from sqlalchemy.ext.asyncio import create_async_engine
    
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        echo=False,
        future=True
    )
    
    yield engine
    
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def async_test_db_session(async_test_engine):
    """Create an async database session for each test."""
    from app.models.data_pipeline import BasePipelineModel
    from app.models.data_quality import BaseQualityModel
    
    async with async_test_engine.begin() as conn:
        await conn.run_sync(BasePipelineModel.metadata.create_all)
        await conn.run_sync(BaseQualityModel.metadata.create_all)
    
    # Create session
    AsyncSessionLocal = sessionmaker(
        async_test_engine, 
        class_=AsyncSession, 
        expire_on_commit=False
    )
    
    async with AsyncSessionLocal() as session:
        yield session
        await session.rollback()
    
    async with async_test_engine.begin() as conn:
        await conn.run_sync(BaseQualityModel.metadata.drop_all)
        await conn.run_sync(BasePipelineModel.metadata.drop_all)


# =============================================================================
# SAMPLE DATA FIXTURES
# =============================================================================

@pytest.fixture
def sample_teams():
    """Generate sample WNBA team data."""
    teams = []
    for i in range(12):
        team = WNBADataGenerator.generate_team(team_index=i)
        teams.append(team)
    return teams


@pytest.fixture
def sample_players(sample_teams):
    """Generate sample player data."""
    players = []
    for team in sample_teams:
        # Generate 12-15 players per team
        num_players = faker.random_int(min=12, max=15)
        for _ in range(num_players):
            player = WNBADataGenerator.generate_player(team_id=team.team_id)
            players.append(player)
    return players


@pytest.fixture
def sample_games(sample_teams):
    """Generate sample game data."""
    games = []
    teams = sample_teams
    
    # Generate 50 games for the season
    for _ in range(50):
        home_team = faker.random_element(teams)
        away_team = faker.random_element([t for t in teams if t.team_id != home_team.team_id])
        
        game = WNBADataGenerator.generate_game(
            home_team_id=home_team.team_id,
            away_team_id=away_team.team_id
        )
        games.append(game)
    
    return games


@pytest.fixture
def sample_player_stats(sample_games, sample_players):
    """Generate sample player statistics."""
    stats = []
    
    for game in sample_games:
        # Select 10-15 players from each team
        home_players = [p for p in sample_players if p.current_team_id == game.home_team_id][:faker.random_int(min=8, max=12)]
        away_players = [p for p in sample_players if p.current_team_id == game.away_team_id][:faker.random_int(min=8, max=12)]
        
        for player in home_players + away_players:
            player_stats = WNBADataGenerator.generate_player_stats(
                game_id=game.game_id,
                player_id=player.player_id,
                team_id=player.current_team_id
            )
            stats.append(player_stats)
    
    return stats


@pytest.fixture
def sample_play_by_play(sample_games):
    """Generate sample play-by-play data."""
    plays = []
    
    for game in sample_games:
        # Generate 100-200 plays per game
        num_plays = faker.random_int(min=100, max=200)
        for i in range(1, num_plays + 1):
            play = WNBADataGenerator.generate_play_by_play(
                game_id=game.game_id,
                play_number=i
            )
            plays.append(play)
    
    return plays


@pytest.fixture
def sample_quality_metrics():
    """Generate sample quality metrics."""
    metrics = []
    metric_names = ["data_completeness", "data_accuracy", "data_consistency", 
                   "data_timeliness", "referential_integrity"]
    
    for metric_name in metric_names:
        metric = WNBADataGenerator.generate_quality_metric(metric_name=metric_name)
        metrics.append(metric)
    
    return metrics


@pytest.fixture
def sample_dashboard_metrics(sample_quality_metrics):
    """Generate sample dashboard metrics."""
    dashboard = DashboardMetrics(
        overall_quality_score=faker.random_int(min=85, max=95),
        system_health_status=HealthStatus.HEALTHY,
        active_data_sources=8,
        total_data_sources=9,
        anomalies_last_24h=faker.random_int(min=0, max=10),
        errors_last_24h=faker.random_int(min=0, max=20),
        validations_last_24h=faker.random_int(min=1000, max=5000),
        category_scores=[],
        recent_anomalies=[],
        recent_errors=[],
        data_freshness=[],
        kpis={
            "uptime_percentage": faker.random_int(min=95, max=100),
            "avg_response_time_ms": faker.random_int(min=100, max=500),
            "data_processing_rate": faker.random_int(min=1000, max=5000),
            "error_rate_percent": faker.random_int(min=0, max=5)
        },
        recommendations=[
            "Monitor API rate limits",
            "Increase validation frequency",
            "Optimize database queries"
        ],
        alert_summary={
            "info": faker.random_int(min=0, max=5),
            "warning": faker.random_int(min=0, max=3),
            "error": faker.random_int(min=0, max=2),
            "critical": faker.random_int(min=0, max=1)
        }
    )
    
    return dashboard


# =============================================================================
# MOCK API CONFIGURATIONS
# =============================================================================

class MockAPIResponse:
    """Mock API response generator."""
    
    @staticmethod
    def generate_teams_response():
        """Generate mock WNBA API teams response."""
        return {
            "data": [
                {
                    "id": team.team_id,
                    "name": team.team_name,
                    "city": team.city,
                    "conference": team.conference,
                    "abbreviation": team.abbreviation
                }
                for team in WNBADataGenerator.generate_team() for _ in range(12)
            ],
            "meta": {
                "version": "2.0",
                "status": "success",
                "count": 12
            }
        }
    
    @staticmethod
    def generate_players_response():
        """Generate mock WNBA API players response."""
        return {
            "data": [
                {
                    "id": player.player_id,
                    "first_name": player.first_name,
                    "last_name": player.last_name,
                    "position": player.position,
                    "height": player.height,
                    "weight": player.weight,
                    "team_id": player.current_team_id
                }
                for _ in range(10)
                for player in [WNBADataGenerator.generate_player()]
            ],
            "meta": {
                "version": "2.0",
                "status": "success",
                "count": 10
            }
        }
    
    @staticmethod
    def generate_games_response():
        """Generate mock WNBA API games response."""
        return {
            "data": [
                {
                    "id": game.game_id,
                    "date": game.game_date.isoformat(),
                    "home_team_id": game.home_team_id,
                    "away_team_id": game.away_team_id,
                    "status": game.status,
                    "home_score": game.home_score,
                    "away_score": game.away_score
                }
                for _ in range(5)
                for game in [WNBADataGenerator.generate_game()]
            ],
            "meta": {
                "version": "2.0",
                "status": "success",
                "count": 5
            }
        }


@pytest.fixture
def mock_wnba_api_client():
    """Mock WNBA API client."""
    client = MagicMock()
    
    # Mock successful responses
    client.get_teams.return_value = AsyncMock(return_value=MockAPIResponse.generate_teams_response())
    client.get_players.return_value = AsyncMock(return_value=MockAPIResponse.generate_players_response())
    client.get_games.return_value = AsyncMock(return_value=MockAPIResponse.generate_games_response())
    client.get_player_stats.return_value = AsyncMock(return_value={"data": [], "meta": {"count": 0}})
    client.get_play_by_play.return_value = AsyncMock(return_value={"data": [], "meta": {"count": 0}})
    
    # Mock rate limiting
    client.rate_limit_remaining = 9853
    client.rate_limit_reset = int(time.time()) + 3600
    
    # Mock error responses
    client.get_teams.side_effect = Exception("API rate limit exceeded")
    client.get_players.side_effect = Exception("API authentication failed")
    
    return client


@pytest.fixture
def mock_external_services():
    """Mock external service dependencies."""
    services = {
        "redis": MagicMock(),
        "elasticsearch": MagicMock(),
        "email_service": MagicMock(),
        "webhook_service": MagicMock(),
        "notification_service": MagicMock()
    }
    
    # Configure Redis mock
    services["redis"].get.return_value = None
    services["redis"].set.return_value = True
    services["redis"].delete.return_value = 1
    
    # Configure Elasticsearch mock
    services["elasticsearch"].index.return_value = {"_id": "test_id"}
    services["elasticsearch"].search.return_value = {"hits": {"hits": []}}
    services["elasticsearch"].delete.return_value = {"result": "deleted"}
    
    # Configure email service mock
    services["email_service"].send_email.return_value = {"message_id": "test_email_123"}
    services["email_service"].send_bulk_email.return_value = {"message_ids": ["test1", "test2"]}
    
    return services


# =============================================================================
# API CLIENT FIXTURES
# =============================================================================

@pytest_asyncio.fixture
async def test_client():
    """Create test HTTP client."""
    async with AsyncClient() as client:
        yield client


@pytest_asyncio.fixture
async def authenticated_client(test_client):
    """Create authenticated test HTTP client."""
    # Mock authentication token
    test_client.headers.update({"Authorization": "Bearer test_token"})
    yield test_client


# =============================================================================
# PERFORMANCE TESTING UTILITIES
# =============================================================================

@dataclass
class PerformanceBenchmark:
    """Performance benchmark result."""
    name: str
    iterations: int
    total_time: float
    average_time: float
    min_time: float
    max_time: float
    memory_usage_mb: float
    cpu_usage_percent: float


class PerformanceBenchmarker:
    """Performance benchmarking utilities."""
    
    @staticmethod
    @contextmanager
    def measure_time():
        """Context manager to measure execution time."""
        start_time = time.perf_counter()
        yield lambda: time.perf_counter() - start_time
    
    @staticmethod
    @contextmanager
    def measure_memory():
        """Context manager to measure memory usage."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        start_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        yield lambda: process.memory_info().rss / 1024 / 1024 - start_memory
    
    @classmethod
    def benchmark_function(cls, func, iterations: int = 100, **kwargs) -> PerformanceBenchmark:
        """Benchmark a function's performance."""
        times = []
        
        for _ in range(iterations):
            with cls.measure_time() as measure:
                result = func(**kwargs)
                execution_time = measure()
                times.append(execution_time)
        
        import psutil
        import os
        process = psutil.Process(os.getpid())
        memory_usage = process.memory_info().rss / 1024 / 1024  # MB
        
        return PerformanceBenchmark(
            name=func.__name__,
            iterations=iterations,
            total_time=sum(times),
            average_time=sum(times) / len(times),
            min_time=min(times),
            max_time=max(times),
            memory_usage_mb=memory_usage,
            cpu_usage_percent=process.cpu_percent()
        )


@pytest.fixture
def performance_benchmarker():
    """Provide performance benchmarking utilities."""
    return PerformanceBenchmarker()


# =============================================================================
# DATA VALIDATION UTILITIES
# =============================================================================

class DataValidator:
    """Data validation utilities for testing."""
    
    @staticmethod
    def validate_team_data(team: TeamInfo) -> Dict[str, Any]:
        """Validate team data structure and constraints."""
        errors = []
        
        # Check required fields
        if not team.team_id or team.team_id < 1:
            errors.append("Invalid team_id")
        
        if not team.team_name or len(team.team_name.strip()) == 0:
            errors.append("Empty team_name")
        
        if team.abbreviation != team.abbreviation.upper():
            errors.append("Abbreviation not uppercase")
        
        if team.conference not in ["Eastern", "Western"]:
            errors.append("Invalid conference")
        
        if not team.primary_color.startswith("#") or len(team.primary_color) != 7:
            errors.append("Invalid primary color format")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": []
        }
    
    @staticmethod
    def validate_player_data(player: PlayerInfo) -> Dict[str, Any]:
        """Validate player data structure and constraints."""
        errors = []
        warnings = []
        
        # Check required fields
        if not player.player_id or player.player_id < 1:
            errors.append("Invalid player_id")
        
        if not player.first_name or not player.last_name:
            errors.append("Missing name fields")
        
        if player.height < 60 or player.height > 90:
            errors.append("Invalid height range")
        
        if player.weight < 100 or player.weight > 300:
            errors.append("Invalid weight range")
        
        if player.position not in list(Position):
            errors.append("Invalid position")
        
        if player.date_of_birth and player.date_of_birth > date.today():
            errors.append("Birth date in future")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    @staticmethod
    def validate_game_data(game: GameInfo) -> Dict[str, Any]:
        """Validate game data structure and constraints."""
        errors = []
        warnings = []
        
        # Check required fields
        if not game.game_id or game.game_id < 1:
            errors.append("Invalid game_id")
        
        if game.home_team_id == game.away_team_id:
            errors.append("Home and away teams must be different")
        
        if game.status == GameStatus.FINAL:
            if game.home_score is None or game.away_score is None:
                errors.append("Final scores required for completed games")
        else:
            if game.home_score is not None or game.away_score is not None:
                warnings.append("Scores should only be set for completed games")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    @staticmethod
    def validate_quality_metrics(metrics: List[QualityMetric]) -> Dict[str, Any]:
        """Validate quality metrics data."""
        errors = []
        warnings = []
        
        for metric in metrics:
            if metric.score < 0 or metric.score > 100:
                errors.append(f"Invalid score for {metric.metric_name}")
            
            # Check trend consistency
            if metric.trend_direction == TrendDirection.IMPROVING and metric.trend_percentage < 0:
                warnings.append(f"Inconsistent trend for {metric.metric_name}")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }


@pytest.fixture
def data_validator():
    """Provide data validation utilities."""
    return DataValidator()


# =============================================================================
# ERROR SIMULATION UTILITIES
# =============================================================================

class ErrorSimulator:
    """Simulate various error conditions for testing."""
    
    @staticmethod
    @contextmanager
    def simulate_api_timeout():
        """Simulate API timeout."""
        with patch('requests.get', side_effect=Exception("Request timeout")):
            yield
    
    @staticmethod
    @contextmanager
    def simulate_api_error(status_code: int = 500):
        """Simulate API error response."""
        from unittest.mock import Mock
        
        mock_response = Mock()
        mock_response.status_code = status_code
        mock_response.json.return_value = {"error": f"Simulated {status_code} error"}
        mock_response.raise_for_status.side_effect = Exception(f"HTTP {status_code}")
        
        with patch('requests.get', return_value=mock_response):
            yield
    
    @staticmethod
    @contextmanager
    def simulate_database_error():
        """Simulate database connection error."""
        from sqlalchemy import exc
        
        with patch('session.execute', side_effect=exc.SQLAlchemyError("Database connection failed")):
            yield
    
    @staticmethod
    @contextmanager
    def simulate_validation_error():
        """Simulate data validation error."""
        with patch('pydantic.BaseModel.model_validate', side_effect=ValueError("Validation failed")):
            yield


@pytest.fixture
def error_simulator():
    """Provide error simulation utilities."""
    return ErrorSimulator()


# =============================================================================
# TEST DATA CLEANUP UTILITIES
# =============================================================================

class TestDataCleanup:
    """Clean up test data and resources."""
    
    @staticmethod
    def cleanup_database_tables(session):
        """Clean up database tables."""
        from app.models.data_pipeline import BasePipelineModel
        from app.models.data_quality import BaseQualityModel
        
        try:
            # Rollback any pending transactions
            session.rollback()
            
            # Drop all tables
            BaseQualityModel.metadata.drop_all(bind=session.get_bind())
            BasePipelineModel.metadata.drop_all(bind=session.get_bind())
            
        except Exception as e:
            print(f"Error during cleanup: {e}")
    
    @staticmethod
    def cleanup_test_files():
        """Clean up temporary test files."""
        import shutil
        
        temp_dirs = [
            "/tmp/test_uploads",
            "/tmp/test_exports",
            "/tmp/test_cache"
        ]
        
        for temp_dir in temp_dirs:
            if os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir)
                except Exception as e:
                    print(f"Error cleaning up {temp_dir}: {e}")


@pytest.fixture
def cleanup_utilities():
    """Provide cleanup utilities."""
    return TestDataCleanup()


# =============================================================================
# MONITORING AND VALIDATION FIXTURES
# =============================================================================

class MonitoringValidator:
    """Validate monitoring and observability in tests."""
    
    @staticmethod
    def validate_health_check_response(response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate health check response structure."""
        required_fields = ["status", "timestamp", "components"]
        
        errors = []
        for field in required_fields:
            if field not in response_data:
                errors.append(f"Missing required field: {field}")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "has_components": "components" in response_data
        }
    
    @staticmethod
    def validate_metrics_export(metrics_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate metrics export structure."""
        required_sections = ["overall_quality", "category_scores", "recent_issues"]
        
        errors = []
        for section in required_sections:
            if section not in metrics_data:
                errors.append(f"Missing section: {section}")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "section_count": len(metrics_data.get("category_scores", []))
        }


@pytest.fixture
def monitoring_validator():
    """Provide monitoring validation utilities."""
    return MonitoringValidator()


# =============================================================================
# CONTINUOUS INTEGRATION CONFIGURATION
# =============================================================================

@pytest.fixture(scope="session")
def ci_environment():
    """Setup CI/CD environment configuration."""
    ci_config = {
        "CI": os.environ.get("CI", "false") == "true",
        "GITHUB_ACTIONS": os.environ.get("GITHUB_ACTIONS", "false") == "true",
        "GITLAB_CI": os.environ.get("GITLAB_CI", "false") == "true",
        "JENKINS_URL": os.environ.get("JENKINS_URL"),
        "BUILD_ID": os.environ.get("BUILD_ID", "local"),
        "TEST_TIMEOUT": int(os.environ.get("TEST_TIMEOUT", "300")),
        "PARALLEL_WORKERS": int(os.environ.get("PARALLEL_WORKERS", "4"))
    }
    
    yield ci_config


@pytest.fixture
def test_reporter():
    """Test reporting utilities for CI/CD."""
    class TestReporter:
        def __init__(self):
            self.results = []
            self.start_time = time.time()
        
        def add_result(self, test_name: str, status: str, duration: float, details: str = ""):
            """Add test result."""
            self.results.append({
                "test": test_name,
                "status": status,
                "duration": duration,
                "details": details,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        def generate_report(self) -> Dict[str, Any]:
            """Generate test report."""
            total_time = time.time() - self.start_time
            passed = len([r for r in self.results if r["status"] == "passed"])
            failed = len([r for r in self.results if r["status"] == "failed"])
            
            return {
                "summary": {
                    "total_tests": len(self.results),
                    "passed": passed,
                    "failed": failed,
                    "total_duration": total_time
                },
                "results": self.results
            }
    
    return TestReporter()


# =============================================================================
# EXAMPLE TEST DOCUMENTATION
# =============================================================================

EXAMPLE_TESTS = '''
# Example Test Usage

## Basic Test Structure

```python
def test_player_creation(sample_players):
    """Test player creation with sample data."""
    player = sample_players[0]
    
    # Validate data
    assert player.player_id > 0
    assert player.first_name and player.last_name
    assert player.position in list(Position)
    assert 60 <= player.height <= 90
    assert 100 <= player.weight <= 300

def test_game_validation(sample_games, data_validator):
    """Test game data validation."""
    game = sample_games[0]
    validation_result = data_validator.validate_game_data(game)
    
    assert validation_result["is_valid"]
    assert len(validation_result["errors"]) == 0

def test_performance_benchmark(performance_benchmarker):
    """Test performance benchmarking."""
    def sample_function():
        return sum(range(1000))
    
    result = performance_benchmarker.benchmark_function(
        sample_function, iterations=100
    )
    
    assert result.average_time < 0.001  # Less than 1ms
    assert result.iterations == 100

def test_api_mocking(mock_wnba_api_client):
    """Test with mocked API client."""
    # Test successful API call
    result = mock_wnba_api_client.get_teams()
    assert result is not None
    
    # Test error simulation
    mock_wnba_api_client.get_teams.side_effect = Exception("API error")
    with pytest.raises(Exception):
        mock_wnba_api_client.get_teams()

def test_database_operations(test_db_session, sample_teams):
    """Test database operations."""
    # Add team to database
    team = sample_teams[0]
    test_db_session.add(team)
    test_db_session.commit()
    
    # Verify team was saved
    saved_team = test_db_session.query(TeamInfo).first()
    assert saved_team is not None
    assert saved_team.team_id == team.team_id

def test_error_simulation(error_simulator):
    """Test error handling."""
    with error_simulator.simulate_api_timeout():
        with pytest.raises(Exception):
            # Code that would make API call
            pass

def test_data_validation(data_validator, sample_players):
    """Test data validation utilities."""
    valid_players = []
    
    for player in sample_players[:5]:
        result = data_validator.validate_player_data(player)
        if result["is_valid"]:
            valid_players.append(player)
    
    assert len(valid_players) > 0
```

## Running Tests

```bash
# Run all tests
pytest

# Run specific test categories
pytest -m unit
pytest -m integration
pytest -m api
pytest -m performance

# Run with coverage
pytest --cov=app --cov-report=html

# Run in parallel
pytest -n 4

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_api/test_players.py
```
'''

# =============================================================================
# ADVANCED TEST FIXTURES
# =============================================================================

@pytest.fixture
def bulk_test_data():
    """Generate large amounts of test data for load testing."""
    class BulkDataGenerator:
        def __init__(self):
            self.teams = [WNBADataGenerator.generate_team(team_index=i) for i in range(12)]
            self.players = [
                WNBADataGenerator.generate_player(team_id=team.team_id)
                for team in self.teams
                for _ in range(15)  # 15 players per team
            ]
            self.games = [
                WNBADataGenerator.generate_game(
                    home_team_id=faker.random_element(self.teams).team_id,
                    away_team_id=faker.random_element(self.teams).team_id
                )
                for _ in range(200)  # 200 games
            ]
        
        def get_stats_for_game(self, game):
            """Get player stats for a specific game."""
            home_players = [p for p in self.players if p.current_team_id == game.home_team_id]
            away_players = [p for p in self.players if p.current_team_id == game.away_team_id]
            
            stats = []
            for player in home_players + away_players:
                stat = WNBADataGenerator.generate_player_stats(
                    game_id=game.game_id,
                    player_id=player.player_id,
                    team_id=player.current_team_id
                )
                stats.append(stat)
            
            return stats
    
    return BulkDataGenerator()


@pytest.fixture
def test_environment_override():
    """Override application environment for testing."""
    original_settings = {}
    
    def override_settings(settings_dict: Dict[str, Any]):
        """Override specific settings."""
        for key, value in settings_dict.items():
            original_settings[key] = os.environ.get(key)
            os.environ[key] = str(value)
    
    def restore_settings():
        """Restore original settings."""
        for key, original_value in original_settings.items():
            if original_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_value
        original_settings.clear()
    
    yield {"override": override_settings, "restore": restore_settings}
    
    # Cleanup
    if original_settings:
        for key, original_value in original_settings.items():
            if original_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_value


@pytest.fixture
def async_test_monitor():
    """Monitor async test execution."""
    class AsyncTestMonitor:
        def __init__(self):
            self.start_time = None
            self.end_time = None
            self.events = []
        
        def start_monitoring(self):
            """Start monitoring."""
            self.start_time = time.perf_counter()
            self.events.append(("start", self.start_time))
        
        def stop_monitoring(self):
            """Stop monitoring."""
            self.end_time = time.perf_counter()
            self.events.append(("end", self.end_time))
        
        def log_event(self, event_type: str, data: Any = None):
            """Log an event."""
            self.events.append((event_type, time.perf_counter(), data))
        
        def get_report(self) -> Dict[str, Any]:
            """Get monitoring report."""
            if not self.start_time or not self.end_time:
                return {"error": "Monitor not properly started/stopped"}
            
            duration = self.end_time - self.start_time
            
            return {
                "duration": duration,
                "total_events": len(self.events),
                "events": self.events
            }
    
    return AsyncTestMonitor()


# =============================================================================
# PLUGIN REGISTRATION
# =============================================================================

def pytest_sessionstart(session):
    """Called after the Session object has been created."""
    print("\n" + "="*80)
    print("🏀 WNBA Analytics Backend Test Suite")
    print("="*80)
    print(f"Test Environment: {os.environ.get('ENVIRONMENT', 'development')}")
    print(f"Database: {os.environ.get('DATABASE_URL', 'not configured')}")
    print(f"Debug Mode: {os.environ.get('DEBUG', 'false')}")
    print("="*80 + "\n")


def pytest_sessionfinish(session, exitstatus):
    """Called after whole test run finished."""
    print("\n" + "="*80)
    print(f"🏀 Test Suite Completed with exit status: {exitstatus}")
    print("="*80)
    
    if exitstatus == 0:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed. Check the output above for details.")


# =============================================================================
# UTILITY FUNCTIONS FOR TESTS
# =============================================================================

def assert_valid_uuid(uuid_string: str):
    """Assert that a string is a valid UUID."""
    try:
        uuid.UUID(uuid_string)
    except ValueError:
        pytest.fail(f"Invalid UUID: {uuid_string}")


def assert_valid_datetime(datetime_string: str):
    """Assert that a string is a valid datetime."""
    try:
        datetime.fromisoformat(datetime_string.replace('Z', '+00:00'))
    except ValueError:
        pytest.fail(f"Invalid datetime: {datetime_string}")


def assert_within_range(value: Union[int, float], min_val: Union[int, float], max_val: Union[int, float]):
    """Assert that a value is within a specified range."""
    if not (min_val <= value <= max_val):
        pytest.fail(f"Value {value} not within range [{min_val}, {max_val}]")


def create_mock_response(status_code: int = 200, data: Any = None, error: str = None):
    """Create a mock HTTP response."""
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.json.return_value = data or {"message": "success"}
    mock_resp.text = str(data or {"message": "success"})
    
    if error:
        mock_resp.raise_for_status.side_effect = Exception(error)
    
    return mock_resp


# =============================================================================
# STATISTICS CALCULATOR SPECIFIC FIXTURES AND CONFIGURATION
# =============================================================================

# Add calculator-specific markers
def pytest_configure(config):
    """Configure pytest with custom markers and settings."""
    # Add existing markers
    config.addinivalue_line(
        "markers", "unit: Unit tests for individual components"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests for component interactions"
    )
    config.addinivalue_line(
        "markers", "api: API endpoint tests"
    )
    config.addinivalue_line(
        "markers", "database: Database-related tests"
    )
    config.addinivalue_line(
        "markers", "slow: Slow-running tests"
    )
    config.addinivalue_line(
        "markers", "performance: Performance and load tests"
    )
    config.addinivalue_line(
        "markers", "data_quality: Data quality and validation tests"
    )
    config.addinivalue_line(
        "markers", "external_api: Tests requiring external API mocking"
    )
    config.addinivalue_line(
        "markers", "async_test: Asynchronous test functions"
    )
    
    # Add statistics calculator specific markers
    config.addinivalue_line(
        "markers", "stats_calc: Statistics calculator tests"
    )
    config.addinivalue_line(
        "markers", "basketball_stats: Basketball statistics tests"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test paths."""
    for item in items:
        # Add existing markers based on test file location
        if "test_api" in item.nodeid:
            item.add_marker(pytest.mark.api)
        elif "test_database" in item.nodeid or "test_db" in item.nodeid:
            item.add_marker(pytest.mark.database)
        elif "test_performance" in item.nodeid:
            item.add_marker(pytest.mark.performance)
        elif "test_data_quality" in item.nodeid:
            item.add_marker(pytest.mark.data_quality)
        
        # Add statistics calculator specific markers
        if "test_stats_calculator" in item.nodeid:
            item.add_marker(pytest.mark.stats_calc)
            item.add_marker(pytest.mark.basketball_stats)


# Statistics Calculator Test Data
class StatsCalculatorDataGenerator:
    """Generate test data specifically for statistics calculator."""
    
    @staticmethod
    def generate_wnba_player_stats(position_type="wing"):
        """Generate realistic WNBA player stats by position."""
        import random
        random.seed(42)  # For reproducible tests
        
        if position_type == "elite_scorer":
            return {
                'minutes': 35.0,
                'fg_made': 12,
                'fg_attempted': 20,
                'three_pt_made': 4,
                'three_pt_attempted': 8,
                'ft_made': 7,
                'ft_attempted': 8,
                'points': 35,
                'rebounds': 8,
                'assists': 6,
                'steals': 2,
                'blocks': 1,
                'turnovers': 3,
                'personal_fouls': 2
            }
        elif position_type == "point_guard":
            return {
                'minutes': 32.0,
                'fg_made': 6,
                'fg_attempted': 12,
                'three_pt_made': 2,
                'three_pt_attempted': 5,
                'ft_made': 4,
                'ft_attempted': 5,
                'points': 18,
                'rebounds': 3,
                'assists': 10,
                'steals': 2,
                'blocks': 0,
                'turnovers': 4,
                'personal_fouls': 2
            }
        elif position_type == "center":
            return {
                'minutes': 30.0,
                'fg_made': 8,
                'fg_attempted': 14,
                'three_pt_made': 0,
                'three_pt_attempted': 1,
                'ft_made': 6,
                'ft_attempted': 8,
                'points': 22,
                'rebounds': 12,
                'assists': 2,
                'steals': 1,
                'blocks': 3,
                'turnovers': 3,
                'personal_fouls': 4
            }
        else:  # role_player
            return {
                'minutes': 25.0,
                'fg_made': 4,
                'fg_attempted': 8,
                'three_pt_made': 1,
                'three_pt_attempted': 3,
                'ft_made': 2,
                'ft_attempted': 3,
                'points': 16,
                'rebounds': 4,
                'assists': 3,
                'steals': 1,
                'blocks': 0,
                'turnovers': 2,
                'personal_fouls': 3
            }
    
    @staticmethod
    def generate_play_by_play_data(num_plays=20):
        """Generate realistic play-by-play data for testing."""
        import random
        random.seed(42)
        
        players = [
            "A'ja Wilson", "Breanna Stewart", "Diana Taurasi", "Sue Bird",
            "Candace Parker", "Sylvia Fowles", "Tina Charles", "Nneka Ogwumike"
        ]
        
        plays = []
        for i in range(num_plays):
            quarter = (i // 5) + 1
            time_remaining = f"{12 - (i % 5):02d}:{i % 60:02d}"
            player = random.choice(players)
            
            play_types = ['pass', 'score', 'miss', 'rebound', 'steal', 'block']
            play_type = random.choice(play_types)
            
            descriptions = {
                'pass': f"{player} passes to teammate",
                'score': f"{player} makes field goal",
                'miss': f"{player} misses field goal",
                'rebound': f"{player} grabs rebound",
                'steal': f"{player} steals ball",
                'block': f"{player} blocks shot"
            }
            
            play = {
                'quarter': quarter,
                'time': time_remaining,
                'play_type': play_type,
                'player': player,
                'description': descriptions[play_type]
            }
            plays.append(play)
        
        return plays
    
    @staticmethod
    def generate_large_dataset(size=1000):
        """Generate large dataset for performance testing."""
        import random
        random.seed(42)
        
        players = []
        for i in range(size):
            stats = {
                'minutes': random.uniform(10.0, 40.0),
                'fg_made': random.randint(0, 15),
                'fg_attempted': random.randint(1, 25),
                'three_pt_made': random.randint(0, 8),
                'three_pt_attempted': random.randint(0, 12),
                'ft_made': random.randint(0, 10),
                'ft_attempted': random.randint(0, 12),
                'points': random.randint(0, 40),
                'rebounds': random.randint(0, 15),
                'assists': random.randint(0, 12),
                'turnovers': random.randint(0, 8),
                'steals': random.randint(0, 5),
                'blocks': random.randint(0, 4),
                'personal_fouls': random.randint(0, 6)
            }
            players.append(stats)
        
        return players


# Statistics Calculator Specific Fixtures
@pytest.fixture
def stats_calculator():
    """Create a StatsCalculator instance for testing."""
    from data_pipeline.processors.stats_calculator import StatsCalculator
    return StatsCalculator()


@pytest.fixture
def stats_validator():
    """Create a StatsValidator instance for testing."""
    from data_pipeline.processors.stats_calculator import StatsValidator
    return StatsValidator()


@pytest.fixture
def elite_player_stats_data():
    """Elite player statistical data for testing."""
    return StatsCalculatorDataGenerator.generate_wnba_player_stats("elite_scorer")


@pytest.fixture
def point_guard_stats_data():
    """Point guard statistical data for testing."""
    return StatsCalculatorDataGenerator.generate_wnba_player_stats("point_guard")


@pytest.fixture
def center_stats_data():
    """Center statistical data for testing."""
    return StatsCalculatorDataGenerator.generate_wnba_player_stats("center")


@pytest.fixture
def role_player_stats_data():
    """Role player statistical data for testing."""
    return StatsCalculatorDataGenerator.generate_wnba_player_stats("role_player")


@pytest.fixture
def realistic_pbp_data():
    """Realistic play-by-play data for testing."""
    return StatsCalculatorDataGenerator.generate_play_by_play_data(20)


@pytest.fixture
def large_stats_dataset():
    """Large dataset for performance testing."""
    return StatsCalculatorDataGenerator.generate_large_dataset(1000)


@pytest.fixture
def basketball_assertions():
    """Custom assertions for basketball statistics."""
    class BasketballAssertions:
        @staticmethod
        def assert_valid_percentage(value, min_val=0.0, max_val=1.0, message=None):
            assert min_val <= value <= max_val, message or f"Value {value} not in range [{min_val}, {max_val}]"
        
        @staticmethod
        def assert_reasonable_stat(value, stat_type, min_reasonable=0, max_reasonable=100):
            assert min_reasonable <= value <= max_reasonable, f"{stat_type} value {value} not in reasonable range"
        
        @staticmethod
        def assert_positive_stat(value, stat_type):
            assert value >= 0, f"{stat_type} should be non-negative, got {value}"
        
        @staticmethod
        def assert_valid_player_efficiency(value):
            # PER typically ranges from 0-40, with 15 being league average
            BasketballAssertions.assert_reasonable_stat(value, "PER", -5, 40)
    
    return BasketballAssertions()


# Statistics Calculator Performance Benchmarks
@pytest.fixture
def calculator_performance_thresholds():
    """Performance thresholds for calculator operations."""
    return {
        'single_calculation_max_ms': 10,
        'batch_processing_max_ms': 1000,
        'large_dataset_max_ms': 5000,
        'memory_usage_max_mb': 100
    }


# Integration Test Configuration
@pytest.fixture
def integration_test_scenarios():
    """Common integration test scenarios for calculator functions."""
    return {
        'star_player_scenario': {
            'name': 'Elite Player Performance',
            'expected_ts_range': (0.55, 0.75),
            'expected_usage_range': (0.20, 0.35),
            'expected_per_range': (15, 30),
            'data': StatsCalculatorDataGenerator.generate_wnba_player_stats("elite_scorer")
        },
        'role_player_scenario': {
            'name': 'Role Player Performance',
            'expected_ts_range': (0.45, 0.65),
            'expected_usage_range': (0.10, 0.25),
            'expected_per_range': (8, 20),
            'data': StatsCalculatorDataGenerator.generate_wnba_player_stats("role_player")
        }
    }


# Error Simulation for Calculator Tests
@pytest.fixture
def calculator_error_scenarios():
    """Error scenarios for testing calculator robustness."""
    return {
        'negative_values': {
            'fg_attempts': -5,
            'ft_attempts': 0,
            'points': 10,
            'expected_error': ValueError
        },
        'impossible_stats': {
            'fg_made': 15,
            'fg_attempted': 10,
            'points': 50,
            'minutes': 55,
            'expected_errors': ['cannot exceed', 'exceeds regulation']
        },
        'division_by_zero': {
            'fg_attempts': 0,
            'ft_attempts': 0,
            'points': 0,
            'expected_result': None
        }
    }


# Statistics Calculator Test Configuration
@pytest.fixture(scope="session", autouse=True)
def setup_stats_calculator_tests():
    """Setup for statistics calculator tests."""
    import logging
    
    # Configure logging for calculator tests
    calc_logger = logging.getLogger('data_pipeline.processors.stats_calculator')
    calc_logger.setLevel(logging.INFO)
    
    yield
    
    # Cleanup after all calculator tests
    calc_logger.info("Statistics calculator test session completed")


# =============================================================================
# MARK TEST FUNCTIONS AS COMPLETE
# =============================================================================

# This comprehensive test configuration provides:
# 1. ✅ Pytest configuration and shared fixtures
# 2. ✅ Test database setup and teardown
# 3. ✅ Sample data fixtures for WNBA data
# 4. ✅ Mock configurations for external APIs
# 5. ✅ Test environment variables
# 6. ✅ Database test utilities
# 7. ✅ API mocking fixtures
# 8. ✅ Performance testing utilities
# 9. ✅ Test data generators
# 10. ✅ Fixtures for WNBA teams, players, games, play-by-play data
# 11. ✅ Mock API responses
# 12. ✅ Database test instances
# 13. ✅ Configuration overrides
# 14. ✅ Test utilities for data validation, performance benchmarking, cleanup
# 15. ✅ Pytest configuration
# 16. ✅ Test documentation and examples
# 17. ✅ Continuous integration configuration
# 18. ✅ Test data validation utilities
# 19. ✅ Statistics Calculator specific fixtures and data generators
# 20. ✅ Basketball statistics custom assertions
# 21. ✅ Calculator performance testing utilities
# 22. ✅ Integration test scenarios for calculator functions