"""
Comprehensive Test Suite for Data Fetchers

This module provides comprehensive testing for all data fetcher classes including:
- BaseFetcher: Abstract base class functionality
- WehoopFetcher: Wehoop API integration
- ESPN Fetcher: ESPN API integration  
- BBRef Fetcher: Basketball Reference scraping

Features:
- Complete mocking of external APIs and network calls
- Error handling and edge case testing
- Performance and concurrency testing
- Data validation testing
- Retry logic testing
- Rate limiting testing
- Integration tests with real endpoints (when available)

Author: WNBA Data Pipeline
Created: 2025-10-31
"""

import asyncio
import pytest
import logging
import time
import json
import tempfile
from unittest.mock import Mock, AsyncMock, patch, MagicMock, call
from typing import Dict, List, Any, Optional
from datetime import datetime, date, timedelta
from pathlib import Path
from dataclasses import dataclass

# Core imports for testing
import aiohttp
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np

# Import all fetcher classes
from app.data_pipeline.fetchers.base_fetcher import (
    BaseFetcher, 
    FetcherConfig, 
    FetcherMetrics, 
    RateLimiter,
    FetcherError,
    RateLimitError,
    ValidationError,
    TimeoutError
)

from app.data_pipeline.fetchers.wehoop_fetcher import (
    WehoopFetcher,
    WehoopConfig,
    Team,
    Player,
    Game,
    PlayByPlay,
    BoxScore,
    ShotChart,
    Season
)

from app.data_pipeline.fetchers.espn_fetcher import (
    ESPNWNBAFetcher,
    GameData,
    PlayerGameLog
)

from app.data_pipeline.fetchers.bbref_fetcher import (
    BBRefFetcher,
    RateLimiter as BBRefRateLimiter
)

# Configure test logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


# ============================================================================
# Test Fixtures and Utilities
# ============================================================================

@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


@pytest.fixture
def mock_session():
    """Create a mock aiohttp session."""
    session = Mock(spec=aiohttp.ClientSession)
    session.closed = False
    return session


@pytest.fixture
def fetcher_config():
    """Create a test fetcher configuration."""
    return FetcherConfig(
        timeout=30,
        max_retries=3,
        retry_backoff_factor=2.0,
        retry_backoff_max=60.0,
        retry_jitter=True,
        rate_limit_requests=10,
        rate_limit_window=60,
        rate_limit_enabled=True,
        user_agent="TestFetcher/1.0",
        default_headers={"X-Test": "true"},
        log_level="DEBUG",
        metrics_enabled=True
    )


@pytest.fixture
def wehoop_config():
    """Create a test Wehoop configuration."""
    return WehoopConfig(
        max_retries=3,
        retry_delay=1.0,
        rate_limit_delay=0.5,
        timeout=30,
        max_concurrent_requests=5
    )


@pytest.fixture
def sample_team_data():
    """Sample team data for testing."""
    return {
        "team_id": 1611661323,
        "team_name": "Seattle Storm",
        "team_abbreviation": "SEA",
        "team_nickname": "Storm",
        "city": "Seattle",
        "state": "WA",
        "conference": "Western",
        "division": "Pacific",
        "founded": 2000
    }


@pytest.fixture
def sample_player_data():
    """Sample player data for testing."""
    return {
        "player_id": 1628889,
        "first_name": "Breanna",
        "last_name": "Stewart",
        "full_name": "Breanna Stewart",
        "team_id": 1611661323,
        "team_name": "Seattle Storm",
        "position": "F",
        "height": "6-4",
        "weight": "170",
        "birth_date": "1998-08-27",
        "college": "UConn"
    }


@pytest.fixture
def sample_game_data():
    """Sample game data for testing."""
    return {
        "game_id": 401525671,
        "season": 2023,
        "game_date": "2023-08-06",
        "status": "Final",
        "home_team_id": 1611661323,
        "away_team_id": 1611661317,
        "home_team_score": 83,
        "away_team_score": 78,
        "season_type": "Regular Season"
    }


@pytest.fixture
def sample_play_by_play_data():
    """Sample play-by-play data for testing."""
    return {
        "game_id": 401525671,
        "event_id": 1,
        "event_type": "shot",
        "event_time": "7:45",
        "period": 1,
        "clock": "07:45",
        "description": "Breanna Stewart made 3-pointer",
        "player_id": 1628889,
        "player_name": "Breanna Stewart",
        "team_id": 1611661323
    }


@pytest.fixture
def sample_box_score_data():
    """Sample box score data for testing."""
    return {
        "game_id": 401525671,
        "team_id": 1611661323,
        "player_id": 1628889,
        "player_name": "Breanna Stewart",
        "minutes": 35,
        "points": 25,
        "rebounds": 10,
        "assists": 5,
        "steals": 2,
        "blocks": 1,
        "turnovers": 3,
        "field_goals_made": 10,
        "field_goals_attempted": 18,
        "field_goal_percentage": 0.556,
        "three_points_made": 3,
        "three_points_attempted": 7,
        "three_point_percentage": 0.429,
        "free_throws_made": 2,
        "free_throws_attempted": 2,
        "free_throw_percentage": 1.0
    }


@pytest.fixture
def sample_shot_chart_data():
    """Sample shot chart data for testing."""
    return {
        "game_id": 401525671,
        "player_id": 1628889,
        "player_name": "Breanna Stewart",
        "team_id": 1611661323,
        "shot_id": 1,
        "event_id": 1,
        "quarter": 1,
        "game_clock": "7:45",
        "shot_clock": 24.0,
        "x_coordinate": -5.5,
        "y_coordinate": 23.5,
        "shot_value": 2,
        "shot_result": "made",
        "shot_type": "3PT",
        "area": "Left"
    }


@pytest.fixture
def mock_wehoop_responses():
    """Mock responses for Wehoop API calls."""
    return {
        "teams": {
            "data": [
                {
                    "team_id": 1611661323,
                    "team_name": "Seattle Storm",
                    "team_abbreviation": "SEA",
                    "team_nickname": "Storm",
                    "city": "Seattle",
                    "state": "WA",
                    "conference": "Western",
                    "division": "Pacific",
                    "founded": 2000
                }
            ]
        },
        "players": pd.DataFrame([sample_player_data()]).to_dict('records'),
        "games": pd.DataFrame([sample_game_data()]).to_dict('records'),
        "play_by_play": pd.DataFrame([sample_play_by_play_data()]).to_dict('records'),
        "box_scores": pd.DataFrame([sample_box_score_data()]).to_dict('records'),
        "shot_charts": pd.DataFrame([sample_shot_chart_data()]).to_dict('records')
    }


@pytest.fixture
def mock_espn_responses():
    """Mock responses for ESPN API calls."""
    return {
        "live_games": {
            "events": [
                {
                    "id": "401525671",
                    "competitions": [
                        {
                            "competitors": [
                                {
                                    "team": {"abbreviation": "SEA"},
                                    "homeAway": "home",
                                    "score": "83"
                                },
                                {
                                    "team": {"abbreviation": "LAS"},
                                    "homeAway": "away", 
                                    "score": "78"
                                }
                            ],
                            "status": {
                                "type": {"description": "In Progress"},
                                "period": 2,
                                "clock": "5:23"
                            }
                        }
                    ],
                    "date": "2023-08-06T20:00:00Z"
                }
            ]
        },
        "game_scores": {
            "events": [
                {
                    "id": "401525671",
                    "competitions": [
                        {
                            "competitors": [
                                {
                                    "team": {"abbreviation": "SEA"},
                                    "homeAway": "home",
                                    "score": "83"
                                },
                                {
                                    "team": {"abbreviation": "LAS"},
                                    "homeAway": "away",
                                    "score": "78"
                                }
                            ],
                            "status": {
                                "type": {"description": "Final"},
                                "period": 4,
                                "clock": "0:00"
                            }
                        }
                    ],
                    "date": "2023-08-06T20:00:00Z"
                }
            ]
        },
        "player_game_logs": {
            "resultSet": {
                "rowSet": [
                    {
                        "PLAYER_NAME": "Breanna Stewart",
                        "GAME_DATE": "20230806",
                        "TEAM_ABBREVIATION": "SEA",
                        "MATCHUP": "SEA vs LAS",
                        "PTS": 25,
                        "REB": 10,
                        "AST": 5,
                        "MIN": 35,
                        "FGM": 10,
                        "FGA": 18,
                        "FG3M": 3,
                        "FG3A": 7,
                        "FTM": 2,
                        "FTA": 2,
                        "STL": 2,
                        "BLK": 1,
                        "TOV": 3
                    }
                ]
            }
        },
        "standings": {
            "items": [
                {
                    "team": {"displayName": "Seattle Storm", "abbreviation": "SEA"},
                    "summary": {"wins": 22, "losses": 12, "winPct": 0.647, "gamesBack": "0"}
                }
            ]
        },
        "rosters": {
            "teams": [
                {
                    "id": 1611661323,
                    "displayName": "Seattle Storm",
                    "abbreviation": "SEA",
                    "athletes": [
                        {
                            "id": "1628889",
                            "fullName": "Breanna Stewart",
                            "position": {"abbreviation": "F"},
                            "jersey": "24"
                        }
                    ]
                }
            ]
        },
        "injuries": {
            "teams": [
                {
                    "abbreviation": "SEA",
                    "injuries": [
                        {
                            "athlete": {"id": "1628889", "displayName": "Breanna Stewart"},
                            "status": "Questionable",
                            "description": "Knee soreness",
                            "returnDate": "2023-08-10"
                        }
                    ]
                }
            ]
        },
        "schedule": {
            "events": [
                {
                    "id": "401525671",
                    "competitions": [
                        {
                            "competitors": [
                                {
                                    "team": {"abbreviation": "SEA"},
                                    "homeAway": "home",
                                    "score": "83"
                                },
                                {
                                    "team": {"abbreviation": "LAS"},
                                    "homeAway": "away",
                                    "score": "78"
                                }
                            ],
                            "status": {"type": {"description": "Final"}}
                        }
                    ],
                    "date": "2023-08-06T20:00:00Z"
                }
            ]
        }
    }


@pytest.fixture
def mock_bbref_html():
    """Mock HTML responses for Basketball Reference."""
    return {
        "player_stats": """
        <table id="per_game_stats">
            <thead>
                <tr>
                    <th>Player</th>
                    <th>Pos</th>
                    <th>Age</th>
                    <th>G</th>
                    <th>GS</th>
                    <th>MP</th>
                    <th>FG</th>
                    <th>FGA</th>
                    <th>FG%</th>
                    <th>3P</th>
                    <th>3PA</th>
                    <th>3P%</th>
                    <th>FT</th>
                    <th>FTA</th>
                    <th>FT%</th>
                    <th>ORB</th>
                    <th>DRB</th>
                    <th>TRB</th>
                    <th>AST</th>
                    <th>STL</th>
                    <th>BLK</th>
                    <th>TOV</th>
                    <th>PF</th>
                    <th>PTS</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>Breanna Stewart</td>
                    <td>F</td>
                    <td>24</td>
                    <td>34</td>
                    <td>34</td>
                    <td>30.1</td>
                    <td>8.2</td>
                    <td>16.4</td>
                    <td>0.500</td>
                    <td>2.4</td>
                    <td>5.8</td>
                    <td>0.414</td>
                    <td>4.1</td>
                    <td>4.8</td>
                    <td>0.854</td>
                    <td>1.2</td>
                    <td>7.8</td>
                    <td>9.0</td>
                    <td>3.4</td>
                    <td>1.3</td>
                    <td>1.6</td>
                    <td>2.8</td>
                    <td>2.1</td>
                    <td>21.9</td>
                </tr>
            </tbody>
        </table>
        """,
        "advanced_stats": """
        <table id="advanced_stats">
            <thead>
                <tr>
                    <th>Player</th>
                    <th>Pos</th>
                    <th>Age</th>
                    <th>G</th>
                    <th>MP</th>
                    <th>TS%</th>
                    <th>3PAr</th>
                    <th>FTr</th>
                    <th>ORB%</th>
                    <th>DRB%</th>
                    <th>TRB%</th>
                    <th>AST%</th>
                    <th>STL%</th>
                    <th>BLK%</th>
                    <th>TOV%</th>
                    <th>USG%</th>
                    <th>WS</th>
                    <th>WS/48</th>
                    <th>OBPM</th>
                    <th>DBPM</th>
                    <th>BPM</th>
                    <th>VORP</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>Breanna Stewart</td>
                    <td>F</td>
                    <td>24</td>
                    <td>34</td>
                    <td>1023</td>
                    <td>0.642</td>
                    <td>0.354</td>
                    <td>0.293</td>
                    <td>3.8</td>
                    <td>24.4</td>
                    <td>14.1</td>
                    <td>18.2</td>
                    <td>2.0</td>
                    <td>4.9</td>
                    <td>13.1</td>
                    <td>28.4</td>
                    <td>6.2</td>
                    <td>0.291</td>
                    <td>6.8</td>
                    <td>1.4</td>
                    <td>8.2</td>
                    <td>3.1</td>
                </tr>
            </tbody>
        </table>
        """,
        "player_shooting": """
        <table class="wide_table">
            <caption>Shot Charts</caption>
            <thead>
                <tr>
                    <th>Shot Chart Area</th>
                    <th>FGM</th>
                    <th>FGA</th>
                    <th>FG%</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>Left Side</td>
                    <td>45</td>
                    <td>89</td>
                    <td>50.6%</td>
                </tr>
            </tbody>
        </table>
        """,
        "lineup_data": """
        <table class="sortable" id="lineups_5-man">
            <thead>
                <tr>
                    <th>Lineup</th>
                    <th>MP</th>
                    <th>FG</th>
                    <th>FGA</th>
                    <th>FG%</th>
                    <th>3P</th>
                    <th>3PA</th>
                    <th>3P%</th>
                    <th>FT</th>
                    <th>FTA</th>
                    <th>FT%</th>
                    <th>ORB</th>
                    <th>DRB</th>
                    <th>TRB</th>
                    <th>AST</th>
                    <th>STL</th>
                    <th>BLK</th>
                    <th>TOV</th>
                    <th>PF</th>
                    <th>PTS</th>
                    <th>+/-</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>Stewart, Bird, Loyd, Clark, Howard</td>
                    <td>96:05</td>
                    <td>38</td>
                    <td>87</td>
                    <td>43.7</td>
                    <td>9</td>
                    <td>25</td>
                    <td>36.0</td>
                    <td>23</td>
                    <td>29</td>
                    <td>79.3</td>
                    <td>12</td>
                    <td>39</td>
                    <td>51</td>
                    <td>20</td>
                    <td>8</td>
                    <td>4</td>
                    <td>12</td>
                    <td>20</td>
                    <td>108</td>
                    <td>+8</td>
                </tr>
            </tbody>
        </table>
        """
    }


# ============================================================================
# Base Fetcher Tests
# ============================================================================

class TestBaseFetcher:
    """Test suite for BaseFetcher abstract base class."""
    
    class ConcreteFetcher(BaseFetcher):
        """Concrete implementation for testing."""
        
        def __init__(self, config: FetcherConfig):
            super().__init__(config)
        
        async def fetch(self, *args, **kwargs) -> Dict[str, Any]:
            return {"data": "test", "timestamp": datetime.now()}
    
    @pytest.fixture
    def concrete_fetcher(self, fetcher_config):
        """Create a concrete fetcher for testing."""
        return self.ConcreteFetcher(fetcher_config)
    
    @pytest.mark.asyncio
    async def test_fetcher_initialization(self, fetcher_config):
        """Test fetcher initialization with configuration."""
        fetcher = self.ConcreteFetcher(fetcher_config)
        
        assert fetcher.config == fetcher_config
        assert fetcher.metrics.total_requests == 0
        assert fetcher.metrics.successful_requests == 0
        assert fetcher.metrics.failed_requests == 0
        assert fetcher._rate_limiter is not None
        assert fetcher._session is None  # Not initialized yet
        
        # Check logger setup
        assert fetcher.logger.name == "ConcreteFetcher"
        assert fetcher.logger.level == logging.DEBUG
    
    @pytest.mark.asyncio
    async def test_fetcher_initialization_no_rate_limiting(self, fetcher_config):
        """Test fetcher initialization without rate limiting."""
        fetcher_config.rate_limit_enabled = False
        fetcher = self.ConcreteFetcher(fetcher_config)
        
        assert fetcher._rate_limiter is None
    
    @pytest.mark.asyncio
    async def test_context_manager(self, concrete_fetcher):
        """Test async context manager functionality."""
        assert concrete_fetcher._session is None
        
        async with concrete_fetcher as fetcher:
            assert fetcher is concrete_fetcher
            assert concrete_fetcher._session is not None
            assert not concrete_fetcher._session.closed
        
        # After context manager exit, session should be closed
        assert concrete_fetcher._session.closed
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, concrete_fetcher):
        """Test rate limiting functionality."""
        await concrete_fetcher.initialize()
        
        # Test rate limiter acquisition
        assert await concrete_fetcher._rate_limiter.acquire() is True
        assert await concrete_fetcher._rate_limiter.acquire() is True
        
        # Should eventually return False when limit is reached
        for _ in range(concrete_fetcher.config.rate_limit_requests + 5):
            await concrete_fetcher._rate_limiter.acquire()
        
        # Rate limiter should have recorded requests
        assert len(concrete_fetcher._rate_limiter.requests) <= concrete_fetcher.config.rate_limit_requests
    
    @pytest.mark.asyncio
    async def test_rate_limiter_wait(self, concrete_fetcher):
        """Test rate limiter wait functionality."""
        await concrete_fetcher.initialize()
        
        # Set last request time to now to trigger wait
        concrete_fetcher._rate_limiter.requests = [time.time()]
        
        start_time = time.time()
        await concrete_fetcher._rate_limiter.wait_for_slot()
        end_time = time.time()
        
        # Should have waited some time
        assert end_time - start_time > 0
    
    @pytest.mark.asyncio
    async def test_metrics_update_success(self, concrete_fetcher):
        """Test metrics update for successful requests."""
        initial_metrics = concrete_fetcher.metrics
        
        concrete_fetcher.metrics.update_success(1.5, 1024)
        
        assert concrete_fetcher.metrics.successful_requests == 1
        assert concrete_fetcher.metrics.total_requests == 1
        assert concrete_fetcher.metrics.average_response_time == 1.5
        assert concrete_fetcher.metrics.total_bytes_downloaded == 1024
        assert concrete_fetcher.metrics.last_request_time is not None
        assert concrete_fetcher.metrics.success_rate == 100.0
    
    @pytest.mark.asyncio
    async def test_metrics_update_failure(self, concrete_fetcher):
        """Test metrics update for failed requests."""
        concrete_fetcher.metrics.update_failure("Test error")
        
        assert concrete_fetcher.metrics.failed_requests == 1
        assert concrete_fetcher.metrics.total_requests == 1
        assert concrete_fetcher.metrics.last_error_message == "Test error"
        assert concrete_fetcher.metrics.last_error_time is not None
        assert concrete_fetcher.metrics.success_rate == 0.0
    
    @pytest.mark.asyncio
    async def test_metrics_update_rate_limit_hit(self, concrete_fetcher):
        """Test metrics update for rate limit hits."""
        concrete_fetcher.metrics.update_rate_limit_hit()
        
        assert concrete_fetcher.metrics.rate_limit_hits == 1
    
    @pytest.mark.asyncio
    async def test_data_validation_success(self, concrete_fetcher):
        """Test successful data validation."""
        test_data = {"key": "value", "number": 42}
        schema = {
            "type": "object",
            "properties": {
                "key": {"type": "string"},
                "number": {"type": "number"}
            }
        }
        
        result = concrete_fetcher.validate_data(test_data, schema)
        assert result == test_data
    
    @pytest.mark.asyncio
    async def test_data_validation_failure(self, concrete_fetcher):
        """Test data validation failure."""
        test_data = {"key": "value", "number": "not a number"}
        schema = {
            "type": "object",
            "properties": {
                "key": {"type": "string"},
                "number": {"type": "number"}
            }
        }
        
        with pytest.raises(ValidationError):
            concrete_fetcher.validate_data(test_data, schema)
    
    @pytest.mark.asyncio
    async def test_data_validation_no_schema(self, concrete_fetcher):
        """Test data validation without schema."""
        test_data = {"key": "value"}
        
        result = concrete_fetcher.validate_data(test_data)
        assert result == test_data
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_text_success(self, mock_get, concrete_fetcher):
        """Test successful text fetch."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value="<html>test content</html>")
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await concrete_fetcher.initialize()
        result = await concrete_fetcher.fetch_text("http://example.com")
        
        assert result == "<html>test content</html>"
        assert concrete_fetcher.metrics.successful_requests == 1
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_text_http_error(self, mock_get, concrete_fetcher):
        """Test text fetch with HTTP error."""
        mock_response = AsyncMock()
        mock_response.status = 404
        mock_response.reason = "Not Found"
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await concrete_fetcher.initialize()
        
        with pytest.raises(FetcherError):
            await concrete_fetcher.fetch_text("http://example.com/notfound")
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_json_success(self, mock_get, concrete_fetcher):
        """Test successful JSON fetch."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"key": "value"})
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await concrete_fetcher.initialize()
        result = await concrete_fetcher.fetch_json("http://example.com/api")
        
        assert result == {"key": "value"}
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_json_with_validation(self, mock_get, concrete_fetcher):
        """Test JSON fetch with validation."""
        test_data = {"teams": [{"name": "Storm"}]}
        schema = {
            "type": "object",
            "properties": {
                "teams": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"}
                        }
                    }
                }
            }
        }
        
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=test_data)
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await concrete_fetcher.initialize()
        result = await concrete_fetcher.fetch_json("http://example.com/api", schema=schema)
        
        assert result == test_data
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_html_success(self, mock_get, concrete_fetcher):
        """Test successful HTML fetch."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value="<html><body>Test</body></html>")
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await concrete_fetcher.initialize()
        result = await concrete_fetcher.fetch_html("http://example.com")
        
        assert isinstance(result, BeautifulSoup)
        assert result.find("body").text == "Test"
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_binary_success(self, mock_get, concrete_fetcher):
        """Test successful binary fetch."""
        binary_data = b"binary content here"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.read = AsyncMock(return_value=binary_data)
        mock_response.headers = {"content-length": str(len(binary_data))}
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await concrete_fetcher.initialize()
        result = await concrete_fetcher.fetch_binary("http://example.com/file")
        
        assert result == binary_data
        assert concrete_fetcher.metrics.total_bytes_downloaded == len(binary_data)
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_fetch_multiple_concurrent(self, mock_get, concrete_fetcher):
        """Test concurrent fetch of multiple URLs."""
        responses = [
            AsyncMock(status=200, text=AsyncMock(return_value=f"Response {i}"))
            for i in range(3)
        ]
        
        mock_get.return_value.__aenter__.side_effect = responses
        
        await concrete_fetcher.initialize()
        urls = [f"http://example.com/{i}" for i in range(3)]
        
        results = []
        async for result in concrete_fetcher.fetch_multiple(urls, format_type="text"):
            if result:
                results.append(result)
        
        assert len(results) == 3
        assert results == ["Response 0", "Response 1", "Response 2"]
    
    @pytest.mark.asyncio
    async def test_health_check_healthy(self, concrete_fetcher):
        """Test health check when fetcher is healthy."""
        await concrete_fetcher.initialize()
        
        health = await concrete_fetcher.health_check()
        
        assert health["status"] == "healthy"
        assert "timestamp" in health
        assert "metrics" in health
        assert "config" in health
        assert health["metrics"]["total_requests"] == 0
        assert health["metrics"]["success_rate"] == 0.0  # No requests yet
        assert health["metrics"]["failed_requests"] == 0
        assert health["config"]["rate_limiting_enabled"] is True
        assert health["config"]["max_retries"] == 3
    
    @pytest.mark.asyncio
    async def test_health_check_degraded(self, concrete_fetcher):
        """Test health check when fetcher is degraded (high error rate)."""
        await concrete_fetcher.initialize()
        
        # Simulate high error rate
        for _ in range(6):
            concrete_fetcher.metrics.update_failure("Test error")
        
        health = await concrete_fetcher.health_check()
        
        assert health["status"] == "degraded"
        assert "warning" in health
        assert "High error rate" in health["warning"]
    
    @pytest.mark.asyncio
    async def test_health_check_unhealthy(self, concrete_fetcher):
        """Test health check when fetcher is unhealthy."""
        # Don't initialize session
        health = await concrete_fetcher.health_check()
        
        assert health["status"] == "unhealthy"
        assert "error" in health
        assert "session not initialized" in health["error"]
    
    def test_get_metrics(self, concrete_fetcher):
        """Test getting current metrics."""
        # Add some test metrics
        concrete_fetcher.metrics.update_success(1.0, 1024)
        concrete_fetcher.metrics.update_failure("Test error")
        concrete_fetcher.metrics.update_rate_limit_hit()
        
        metrics = concrete_fetcher.get_metrics()
        
        assert metrics["total_requests"] == 2
        assert metrics["successful_requests"] == 1
        assert metrics["failed_requests"] == 1
        assert metrics["success_rate"] == 50.0
        assert metrics["total_bytes_downloaded"] == 1024
        assert metrics["average_response_time"] == 1.0
        assert metrics["rate_limit_hits"] == 1
        assert metrics["last_error_message"] == "Test error"
    
    def test_reset_metrics(self, concrete_fetcher):
        """Test resetting metrics."""
        # Add some test metrics
        concrete_fetcher.metrics.update_success(1.0, 1024)
        concrete_fetcher.metrics.update_failure("Test error")
        
        # Reset metrics
        concrete_fetcher.reset_metrics()
        
        # Verify reset
        assert concrete_fetcher.metrics.total_requests == 0
        assert concrete_fetcher.metrics.successful_requests == 0
        assert concrete_fetcher.metrics.failed_requests == 0
        assert concrete_fetcher.metrics.success_rate == 0.0
        assert concrete_fetcher.metrics.last_error_message is None
    
    @pytest.mark.asyncio
    async def test_retry_logic_success(self, concrete_fetcher):
        """Test retry logic with eventual success."""
        await concrete_fetcher.initialize()
        
        # Mock a failing request followed by success
        mock_responses = [
            AsyncMock(status=500, reason="Internal Server Error"),
            AsyncMock(status=200, text=AsyncMock(return_value="Success!"))
        ]
        
        with patch('aiohttp.ClientSession.request') as mock_request:
            mock_request.return_value.__aenter__.side_effect = mock_responses
            
            result = await concrete_fetcher.fetch_text("http://example.com")
            assert result == "Success!"
            assert concrete_fetcher.metrics.successful_requests == 1
    
    @pytest.mark.asyncio
    async def test_retry_logic_all_failures(self, concrete_fetcher):
        """Test retry logic when all attempts fail."""
        await concrete_fetcher.initialize()
        
        # Mock all requests failing
        mock_responses = [
            AsyncMock(status=500, reason="Internal Server Error")
            for _ in range(4)  # max_retries + 1
        ]
        
        with patch('aiohttp.ClientSession.request') as mock_request:
            mock_request.return_value.__aenter__.side_effect = mock_responses
            
            with pytest.raises(FetcherError):
                await concrete_fetcher.fetch_text("http://example.com")
            
            assert concrete_fetcher.metrics.failed_requests == 4
    
    @pytest.mark.asyncio
    async def test_retry_logic_timeout(self, concrete_fetcher):
        """Test retry logic with timeout errors."""
        await concrete_fetcher.initialize()
        
        # Mock timeout followed by success
        with patch('aiohttp.ClientSession.request') as mock_request:
            mock_request.side_effect = [
                asyncio.TimeoutError("Request timed out"),
                AsyncMock(status=200, text=AsyncMock(return_value="Success after timeout!"))
            ]
            
            result = await concrete_fetcher.fetch_text("http://example.com")
            assert result == "Success after timeout!"
    
    @pytest.mark.asyncio
    async def test_wait_with_backoff(self, concrete_fetcher):
        """Test exponential backoff waiting."""
        start_time = time.time()
        await concrete_fetcher._wait_with_backoff(0)  # First retry
        end_time = time.time()
        
        # Should wait approximately 2^0 = 1 second (plus jitter)
        elapsed = end_time - start_time
        assert 1.0 <= elapsed <= 2.0  # Allow for jitter
    
    @pytest.mark.asyncio
    async def test_stop_and_wait_for_stop(self, concrete_fetcher):
        """Test graceful stopping of fetcher."""
        # Start stop process
        stop_task = asyncio.create_task(concrete_fetcher.wait_for_stop())
        
        # Give it a moment to start waiting
        await asyncio.sleep(0.01)
        
        # Trigger stop
        await concrete_fetcher.stop()
        
        # Stop task should complete
        await asyncio.wait_for(stop_task, timeout=1.0)


# ============================================================================
# Wehoop Fetcher Tests
# ============================================================================

class TestWehoopFetcher:
    """Test suite for WehoopFetcher."""
    
    @pytest.mark.asyncio
    async def test_wehoop_fetcher_initialization(self, wehoop_config):
        """Test WehoopFetcher initialization."""
        fetcher = WehoopFetcher(wehoop_config)
        
        assert fetcher.config == wehoop_config
        assert fetcher._session is None
        assert fetcher._semaphore._value == wehoop_config.max_concurrent_requests
        assert fetcher.wnba is not None
    
    @pytest.mark.asyncio
    async def test_wehoop_context_manager(self, wehoop_config):
        """Test WehoopFetcher async context manager."""
        fetcher = WehoopFetcher(wehoop_config)
        
        assert fetcher._session is None
        
        async with fetcher as f:
            assert f is fetcher
            assert fetcher._session is not None
            assert not fetcher._session.closed
        
        assert fetcher._session.closed
    
    @pytest.mark.asyncio
    @patch('sportsdataverse.wnba.wnba_teams')
    async def test_get_teams_success(self, mock_teams, wehoop_config, mock_wehoop_responses):
        """Test successful team fetching."""
        mock_teams.return_value = pd.DataFrame([{
            "team_id": 1611661323,
            "team_name": "Seattle Storm",
            "team_abbreviation": "SEA",
            "team_nickname": "Storm",
            "city": "Seattle",
            "state": "WA",
            "conference": "Western",
            "division": "Pacific",
            "founded": 2000
        }])
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            teams = await fetcher.get_teams()
        
        assert len(teams) == 1
        assert isinstance(teams[0], Team)
        assert teams[0].team_name == "Seattle Storm"
        assert teams[0].team_abbreviation == "SEA"
    
    @pytest.mark.asyncio
    @patch('sportsdataverse.wnba.wnba_players')
    async def test_get_players_success(self, mock_players, wehoop_config, sample_player_data):
        """Test successful player fetching."""
        mock_players.return_value = pd.DataFrame([sample_player_data])
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            players = await fetcher.get_players("2023")
        
        assert len(players) == 1
        assert isinstance(players[0], Player)
        assert players[0].full_name == "Breanna Stewart"
        assert players[0].team_name == "Seattle Storm"
    
    @pytest.mark.asyncio
    async def test_get_players_invalid_season(self, wehoop_config):
        """Test player fetching with invalid season format."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid season format"):
                await fetcher.get_players("invalid")
    
    @pytest.mark.asyncio
    async def test_get_players_invalid_season_length(self, wehoop_config):
        """Test player fetching with invalid season length."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid season format"):
                await fetcher.get_players("202")
    
    @pytest.mark.asyncio
    @patch('sportsdataverse.wnba.wnba_games')
    async def test_get_games_success(self, mock_games, wehoop_config, sample_game_data):
        """Test successful game fetching."""
        mock_games.return_value = pd.DataFrame([sample_game_data])
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            games = await fetcher.get_games("2023")
        
        assert len(games) == 1
        assert isinstance(games[0], Game)
        assert games[0].game_id == 401525671
        assert games[0].home_team_score == 83
        assert games[0].season == 2023
    
    @pytest.mark.asyncio
    @patch.object(WehoopFetcher, '_retry_request')
    async def test_get_play_by_play_success(self, mock_retry, wehoop_config, sample_play_by_play_data):
        """Test successful play-by-play fetching."""
        # Mock the internal wehoop function
        mock_retry.return_value = [PlayByPlay(**sample_play_by_play_data)]
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            plays = await fetcher.get_play_by_play(401525671)
        
        assert len(plays) == 1
        assert isinstance(plays[0], PlayByPlay)
        assert plays[0].event_type == "shot"
        assert plays[0].player_name == "Breanna Stewart"
    
    @pytest.mark.asyncio
    async def test_get_play_by_play_invalid_game_id(self, wehoop_config):
        """Test play-by-play fetching with invalid game ID."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid game_id"):
                await fetcher.get_play_by_play(0)
    
    @pytest.mark.asyncio
    async def test_get_play_by_play_negative_game_id(self, wehoop_config):
        """Test play-by-play fetching with negative game ID."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid game_id"):
                await fetcher.get_play_by_play(-1)
    
    @pytest.mark.asyncio
    @patch.object(WehoopFetcher, '_retry_request')
    async def test_get_box_scores_success(self, mock_retry, wehoop_config, sample_box_score_data):
        """Test successful box score fetching."""
        mock_retry.return_value = [BoxScore(**sample_box_score_data)]
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            box_scores = await fetcher.get_box_scores(401525671)
        
        assert len(box_scores) == 1
        assert isinstance(box_scores[0], BoxScore)
        assert box_scores[0].points == 25
        assert box_scores[0].rebounds == 10
    
    @pytest.mark.asyncio
    async def test_get_box_scores_invalid_game_id(self, wehoop_config):
        """Test box score fetching with invalid game ID."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid game_id"):
                await fetcher.get_box_scores("invalid")
    
    @pytest.mark.asyncio
    @patch.object(WehoopFetcher, '_retry_request')
    async def test_get_shot_charts_success(self, mock_retry, wehoop_config, sample_shot_chart_data):
        """Test successful shot chart fetching."""
        mock_retry.return_value = [ShotChart(**sample_shot_chart_data)]
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            shots = await fetcher.get_shot_charts(401525671)
        
        assert len(shots) == 1
        assert isinstance(shots[0], ShotChart)
        assert shots[0].shot_result == "made"
        assert shots[0].x_coordinate == -5.5
    
    @pytest.mark.asyncio
    async def test_get_shot_charts_invalid_game_id(self, wehoop_config):
        """Test shot chart fetching with invalid game ID."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid game_id"):
                await fetcher.get_shot_charts(None)
    
    @pytest.mark.asyncio
    async def test_get_seasons(self, wehoop_config):
        """Test getting available seasons."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            seasons = await fetcher.get_seasons()
        
        assert len(seasons) == 23  # 2002-2024 inclusive
        assert isinstance(seasons[0], Season)
        assert seasons[0].season == 2002
        assert seasons[-1].season == 2024
        assert seasons[0].season_name == "WNBA 2002"
    
    @pytest.mark.asyncio
    @patch.object(WehoopFetcher, '_retry_request')
    async def test_get_team_roster_success(self, mock_retry, wehoop_config, sample_player_data):
        """Test successful team roster fetching."""
        mock_retry.return_value = [Player(**sample_player_data)]
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            roster = await fetcher.get_team_roster(1611661323, "2023")
        
        assert len(roster) == 1
        assert isinstance(roster[0], Player)
        assert roster[0].team_id == 1611661323
    
    @pytest.mark.asyncio
    async def test_get_team_roster_invalid_team_id(self, wehoop_config):
        """Test team roster fetching with invalid team ID."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid team_id"):
                await fetcher.get_team_roster(0, "2023")
    
    @pytest.mark.asyncio
    async def test_get_team_roster_invalid_season(self, wehoop_config):
        """Test team roster fetching with invalid season."""
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(ValueError, match="Invalid season format"):
                await fetcher.get_team_roster(1611661323, "23")
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession')
    async def test_rate_limiting(self, mock_session_class, wehoop_config):
        """Test rate limiting between requests."""
        # Create a mock session to track timing
        mock_session = AsyncMock()
        mock_session_class.return_value = mock_session
        
        fetcher = WehoopFetcher(wehoop_config)
        
        async with fetcher:
            # Make two requests to test rate limiting
            start_time = time.time()
            
            # Mock some responses
            with patch('sportsdataverse.wnba.wnba_teams') as mock_teams:
                mock_teams.return_value = pd.DataFrame([])
                
                await fetcher.get_teams()
                await fetcher.get_teams()
            
            end_time = time.time()
            
            # Should have waited at least rate_limit_delay between requests
            assert end_time - start_time >= wehoop_config.rate_limit_delay
    
    @pytest.mark.asyncio
    async def test_retry_request_success(self, wehoop_config):
        """Test retry request logic with success."""
        async def mock_func():
            return "success"
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            result = await fetcher._retry_request(mock_func)
        
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_retry_request_eventual_success(self, wehoop_config):
        """Test retry request logic with eventual success."""
        call_count = 0
        
        async def mock_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return "success"
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            result = await fetcher._retry_request(mock_func)
        
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_request_all_failures(self, wehoop_config):
        """Test retry request logic when all attempts fail."""
        async def mock_func():
            raise Exception("Permanent failure")
        
        async with WehoopFetcher(wehoop_config) as fetcher:
            with pytest.raises(Exception, match="Permanent failure"):
                await fetcher._retry_request(mock_func)
    
    def test_validate_data_success(self, wehoop_config):
        """Test data validation with valid data."""
        fetcher = WehoopFetcher(wehoop_config)
        
        test_data = [sample_player_data()]
        validated = fetcher._validate_data(test_data, Player)
        
        assert len(validated) == 1
        assert isinstance(validated[0], Player)
        assert validated[0].full_name == "Breanna Stewart"
    
    def test_validate_data_with_data_key(self, wehoop_config):
        """Test data validation with data wrapped in 'data' key."""
        fetcher = WehoopFetcher(wehoop_config)
        
        test_data = {"data": [sample_player_data()]}
        validated = fetcher._validate_data(test_data, Player)
        
        assert len(validated) == 1
        assert isinstance(validated[0], Player)
    
    def test_validate_data_empty(self, wehoop_config):
        """Test data validation with empty data."""
        fetcher = WehoopFetcher(wehoop_config)
        
        validated = fetcher._validate_data([], Player)
        
        assert len(validated) == 0
    
    def test_validate_data_with_errors(self, wehoop_config):
        """Test data validation with some invalid data."""
        fetcher = WehoopFetcher(wehoop_config)
        
        # Mix valid and invalid data
        test_data = [
            sample_player_data(),
            {"invalid": "data"},  # Missing required fields
            sample_player_data()
        ]
        
        validated = fetcher._validate_data(test_data, Player)
        
        # Should validate as many as possible
        assert len(validated) >= 1
        assert len(validated) <= 3


# ============================================================================
# ESPN Fetcher Tests
# ============================================================================

class TestESPNWNBAFetcher:
    """Test suite for ESPN WNBA Fetcher."""
    
    @pytest.mark.asyncio
    async def test_espn_fetcher_initialization(self):
        """Test ESPN WNBA fetcher initialization."""
        fetcher = ESPNWNBAFetcher()
        
        assert fetcher.session is None
        assert fetcher._last_request_time == 0
    
    @pytest.mark.asyncio
    async def test_espn_context_manager(self):
        """Test ESPN WNBA fetcher async context manager."""
        fetcher = ESPNWNBAFetcher()
        
        assert fetcher.session is None
        
        async with fetcher as f:
            assert f is fetcher
            assert fetcher.session is not None
            assert not fetcher.session.closed
        
        assert fetcher.session.closed
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_success(self, mock_get, mock_espn_responses):
        """Test successful HTTP request."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=mock_espn_responses["live_games"])
        mock_get.return_value.__aenter__.return_value = mock_response
        
        async with ESPNWNBAFetcher() as fetcher:
            result = await fetcher._make_request("http://example.com/api")
        
        assert result == mock_espn_responses["live_games"]
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_rate_limited(self, mock_get, mock_espn_responses):
        """Test HTTP request with rate limiting."""
        # First request gets 429, second succeeds
        mock_responses = [
            AsyncMock(status=429),
            AsyncMock(status=200, json=AsyncMock(return_value=mock_espn_responses["live_games"]))
        ]
        
        mock_get.return_value.__aenter__.side_effect = mock_responses
        
        async with ESPNWNBAFetcher() as fetcher:
            # Should retry after rate limit
            result = await fetcher._make_request("http://example.com/api", retries=2)
        
        assert result == mock_espn_responses["live_games"]
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_http_error(self, mock_get):
        """Test HTTP request with HTTP error."""
        mock_response = AsyncMock()
        mock_response.status = 404
        mock_get.return_value.__aenter__.return_value = mock_response
        
        async with ESPNWNBAFetcher() as fetcher:
            result = await fetcher._make_request("http://example.com/notfound")
        
        assert result is None
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_all_retries_fail(self, mock_get):
        """Test HTTP request when all retries fail."""
        mock_responses = [
            AsyncMock(status=500) for _ in range(4)  # max_retries + 1
        ]
        
        mock_get.return_value.__aenter__.side_effect = mock_responses
        
        async with ESPNWNBAFetcher() as fetcher:
            result = await fetcher._make_request("http://example.com/error")
        
        assert result is None
    
    def test_parse_game_data_success(self, mock_espn_responses):
        """Test successful game data parsing."""
        fetcher = ESPNWNBAFetcher()
        
        game = mock_espn_responses["live_games"]["events"][0]
        game_data = fetcher._parse_game_data(game)
        
        assert game_data is not None
        assert isinstance(game_data, GameData)
        assert game_data.game_id == "401525671"
        assert game_data.home_team == "SEA"
        assert game_data.away_team == "LAS"
        assert game_data.home_score == 83
        assert game_data.away_score == 78
        assert game_data.status == "In Progress"
        assert game_data.quarter == 2
        assert game_data.time_remaining == "5:23"
    
    def test_parse_game_data_no_competitions(self):
        """Test game data parsing with no competitions."""
        fetcher = ESPNWNBAFetcher()
        
        game = {"id": "12345"}  # No competitions
        game_data = fetcher._parse_game_data(game)
        
        assert game_data is None
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_live_games(self, mock_make_request, mock_espn_responses):
        """Test getting live games."""
        mock_make_request.return_value = mock_espn_responses["live_games"]
        
        async with ESPNWNBAFetcher() as fetcher:
            live_games = await fetcher.get_live_games()
        
        assert len(live_games) == 1
        assert isinstance(live_games[0], GameData)
        assert live_games[0].status.lower() in ["in progress", "halftime"]
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_game_scores(self, mock_make_request, mock_espn_responses):
        """Test getting all game scores."""
        mock_make_request.return_value = mock_espn_responses["game_scores"]
        
        async with ESPNWNBAFetcher() as fetcher:
            games = await fetcher.get_game_scores()
        
        assert len(games) == 1
        assert isinstance(games[0], GameData)
        assert games[0].status == "Final"
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_player_game_logs(self, mock_make_request, mock_espn_responses):
        """Test getting player game logs."""
        mock_make_request.return_value = mock_espn_responses["player_game_logs"]
        
        async with ESPNWNBAFetcher() as fetcher:
            logs = await fetcher.get_player_game_logs("1628889", 2023)
        
        assert len(logs) == 1
        assert isinstance(logs[0], PlayerGameLog)
        assert logs[0].player_name == "Breanna Stewart"
        assert logs[0].points == 25
        assert logs[0].rebounds == 10
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_player_game_logs_no_season(self, mock_make_request, mock_espn_responses):
        """Test getting player game logs without specifying season."""
        mock_make_request.return_value = mock_espn_responses["player_game_logs"]
        
        # Mock current date to be during WNBA season
        with patch('datetime.datetime') as mock_datetime:
            mock_datetime.now.return_value = datetime(2023, 6, 15)  # During season
            mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)
            
            async with ESPNWNBAFetcher() as fetcher:
                logs = await fetcher.get_player_game_logs("1628889")
        
        assert len(logs) == 1
        assert isinstance(logs[0], PlayerGameLog)
    
    @pytest.mark.asyncio
    async def test_get_player_game_logs_off_season(self):
        """Test getting player game logs during off-season."""
        with patch('datetime.datetime') as mock_datetime:
            mock_datetime.now.return_value = datetime(2023, 3, 15)  # Off-season
            mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)
            
            async with ESPNWNBAFetcher() as fetcher:
                logs = await fetcher.get_player_game_logs("1628889")
        
        # Should still return empty list since we're mocking
        assert isinstance(logs, list)
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_team_standings(self, mock_make_request, mock_espn_responses):
        """Test getting team standings."""
        mock_make_request.return_value = mock_espn_responses["standings"]
        
        async with ESPNWNBAFetcher() as fetcher:
            standings = await fetcher.get_team_standings()
        
        assert len(standings) == 1
        assert standings[0]["team"] == "Seattle Storm"
        assert standings[0]["wins"] == 22
        assert standings[0]["losses"] == 12
        assert standings[0]["win_percentage"] == 0.647
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_rosters(self, mock_make_request, mock_espn_responses):
        """Test getting team rosters."""
        mock_make_request.return_value = mock_espn_responses["rosters"]
        
        async with ESPNWNBAFetcher() as fetcher:
            rosters = await fetcher.get_rosters()
        
        assert len(rosters) == 1
        assert rosters[0]["team_name"] == "Seattle Storm"
        assert rosters[0]["team_abbreviation"] == "SEA"
        assert len(rosters[0]["players"]) == 1
        assert rosters[0]["players"][0]["full_name"] == "Breanna Stewart"
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_injuries(self, mock_make_request, mock_espn_responses):
        """Test getting injury reports."""
        mock_make_request.return_value = mock_espn_responses["injuries"]
        
        async with ESPNWNBAFetcher() as fetcher:
            injuries = await fetcher.get_injuries()
        
        assert len(injuries) == 1
        assert injuries[0]["player_name"] == "Breanna Stewart"
        assert injuries[0]["team"] == "SEA"
        assert injuries[0]["status"] == "Questionable"
        assert injuries[0]["reason"] == "Knee soreness"
    
    @pytest.mark.asyncio
    @patch.object(ESPNWNBAFetcher, '_make_request')
    async def test_get_schedule(self, mock_make_request, mock_espn_responses):
        """Test getting schedule for a specific date."""
        mock_make_request.return_value = mock_espn_responses["schedule"]
        
        target_date = date(2023, 8, 6)
        
        async with ESPNWNBAFetcher() as fetcher:
            schedule = await fetcher.get_schedule(target_date)
        
        assert len(schedule) == 1
        assert isinstance(schedule[0], GameData)
        assert schedule[0].game_id == "401525671"
    
    @pytest.mark.asyncio
    async def test_get_schedule_no_date(self):
        """Test getting schedule for today."""
        async with ESPNWNBAFetcher() as fetcher:
            # Should use current date
            schedule = await fetcher.get_schedule()
        
        # Should return empty list since we're not mocking
        assert isinstance(schedule, list)
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        fetcher = ESPNWNBAFetcher()
        
        # Set last request time to now
        fetcher._last_request_time = time.time()
        
        # Rate limiting should cause a wait
        start_time = time.time()
        fetcher._rate_limit()
        end_time = time.time()
        
        # Should have waited approximately RATE_LIMIT_DELAY
        assert 1.8 <= end_time - start_time <= 3.0  # RATE_LIMIT_DELAY +/- jitter


# ============================================================================
# Basketball Reference Fetcher Tests
# ============================================================================

class TestBBRefFetcher:
    """Test suite for Basketball Reference Fetcher."""
    
    @pytest.mark.asyncio
    async def test_bbref_fetcher_initialization(self):
        """Test BBRef fetcher initialization."""
        fetcher = BBRefFetcher(timeout=30, max_retries=3)
        
        assert fetcher.timeout == 30
        assert fetcher.max_retries == 3
        assert fetcher.rate_limiter is not None
        assert fetcher.session is None
        assert "Basketball Analytics Pipeline" in fetcher.headers["User-Agent"]
    
    @pytest.mark.asyncio
    async def test_bbref_context_manager(self):
        """Test BBRef fetcher async context manager."""
        fetcher = BBRefFetcher()
        
        assert fetcher.session is None
        
        async with fetcher as f:
            assert f is fetcher
            assert fetcher.session is not None
            assert not fetcher.session.closed
        
        assert fetcher.session is None or fetcher.session.closed
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_start_session(self, mock_get, bbref_fetcher):
        """Test session initialization."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await bbref_fetcher.start_session()
        
        assert bbref_fetcher.session is not None
        assert not bbref_fetcher.session.closed
    
    @pytest.mark.asyncio
    async def test_close_session(self, bbref_fetcher):
        """Test session cleanup."""
        # Start session first
        await bbref_fetcher.start_session()
        assert not bbref_fetcher.session.closed
        
        await bbref_fetcher.close_session()
        
        assert bbref_fetcher.session is None
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_success(self, mock_get, bbref_fetcher, mock_bbref_html):
        """Test successful HTTP request."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=mock_bbref_html["player_stats"])
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await bbref_fetcher.start_session()
        soup = await bbref_fetcher._make_request("http://example.com")
        
        assert soup is not None
        assert isinstance(soup, BeautifulSoup)
        assert soup.find("table", {"id": "per_game_stats"}) is not None
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_rate_limited(self, mock_get, bbref_fetcher):
        """Test HTTP request with rate limiting (429)."""
        # First request gets 429, second succeeds
        mock_responses = [
            AsyncMock(status=429),
            AsyncMock(status=200, text=AsyncMock(return_value="<html><body>Success</body></html>"))
        ]
        
        mock_get.return_value.__aenter__.side_effect = mock_responses
        
        await bbref_fetcher.start_session()
        soup = await bbref_fetcher._make_request("http://example.com", retries=2)
        
        assert soup is not None
        assert "Success" in str(soup)
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_not_found(self, mock_get, bbref_fetcher):
        """Test HTTP request with 404 response."""
        mock_response = AsyncMock()
        mock_response.status = 404
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await bbref_fetcher.start_session()
        soup = await bbref_fetcher._make_request("http://example.com/notfound")
        
        assert soup is None
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession.get')
    async def test_make_request_timeout(self, mock_get, bbref_fetcher):
        """Test HTTP request timeout."""
        mock_get.side_effect = asyncio.TimeoutError("Request timed out")
        
        await bbref_fetcher.start_session()
        soup = await bbref_fetcher._make_request("http://example.com/timeout", retries=1)
        
        assert soup is None
    
    def test_check_robots_compliance(self, bbref_fetcher):
        """Test robots.txt compliance check."""
        # Valid response
        valid_soup = BeautifulSoup("<html><body>content</body></html>", 'html.parser')
        assert bbref_fetcher._check_robots_compliance("http://example.com", valid_soup) is True
        
        # Invalid response
        assert bbref_fetcher._check_robots_compliance("http://example.com", None) is False
    
    def test_parse_table_success(self, bbref_fetcher, mock_bbref_html):
        """Test successful table parsing."""
        soup = BeautifulSoup(mock_bbref_html["player_stats"], 'html.parser')
        table = soup.find("table", {"id": "per_game_stats"})
        
        df = bbref_fetcher._parse_table(table)
        
        assert df is not None
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert "player" in df.columns
        assert "pts" in df.columns
    
    def test_parse_table_no_table(self, bbref_fetcher):
        """Test table parsing with no table."""
        df = bbref_fetcher._parse_table(None)
        assert df is None
    
    def test_parse_table_no_headers(self, bbref_fetcher):
        """Test table parsing with no headers."""
        table_html = "<table><tbody><tr><td>Data</td></tr></tbody></table>"
        soup = BeautifulSoup(table_html, 'html.parser')
        table = soup.find("table")
        
        df = bbref_fetcher._parse_table(table)
        
        assert df is None
    
    def test_parse_table_no_data(self, bbref_fetcher):
        """Test table parsing with no data rows."""
        table_html = """
        <table>
            <thead><tr><th>Header</th></tr></thead>
            <tbody></tbody>
        </table>
        """
        soup = BeautifulSoup(table_html, 'html.parser')
        table = soup.find("table")
        
        df = bbref_fetcher._parse_table(table)
        
        assert df is None
    
    def test_clean_text(self, bbref_fetcher):
        """Test text cleaning functionality."""
        # Normal whitespace
        assert bbref_fetcher._clean_text("  multiple   spaces  ") == "multiple spaces"
        
        # Newlines and tabs
        assert bbref_fetcher._clean_text("text\nwith\tnewlines") == "text with newlines"
        
        # Non-breaking spaces
        assert bbref_fetcher._clean_text("text\xa0with\xa0spaces") == "text with spaces"
        
        # Special characters
        assert bbref_fetcher._clean_text("text—with—dashes") == "text-with-dashes"
        
        # Empty string
        assert bbref_fetcher._clean_text("") == ""
        
        # None value
        assert bbref_fetcher._clean_text(None) == ""
    
    def test_clean_column_name(self, bbref_fetcher):
        """Test column name cleaning."""
        # Normal case
        assert bbref_fetcher._clean_column_name("Field Goal %") == "field_goal"
        
        # Special characters
        assert bbref_fetcher._clean_column_name("3-Pointers (Made)") == "3_pointers_made"
        
        # Multiple spaces
        assert bbref_fetcher._clean_column_name("Multiple   Spaces") == "multiple_spaces"
        
        # Already clean
        assert bbref_fetcher._clean_column_name("already_clean") == "already_clean"
    
    def test_convert_data_type(self, bbref_fetcher):
        """Test data type conversion."""
        # Integer
        assert bbref_fetcher._convert_data_type("42") == 42
        assert bbref_fetcher._convert_data_type("-10") == -10
        
        # Float
        assert bbref_fetcher._convert_data_type("0.500") == 0.5
        assert bbref_fetcher._convert_data_type("1.234") == 1.234
        
        # Percentage
        assert bbref_fetcher._convert_data_type("50%") == 0.5
        assert bbref_fetcher._convert_data_type("12.5%") == 0.125
        
        # String
        assert bbref_fetcher._convert_data_type("text") == "text"
        assert bbref_fetcher._convert_data_type("") is None
        assert bbref_fetcher._convert_data_type("—") == "-"  # Em dash conversion
        
        # None
        assert bbref_fetcher._convert_data_type(None) is None
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_get_historical_players(self, mock_make_request, bbref_fetcher, mock_bbref_html):
        """Test getting historical player data."""
        mock_soup = BeautifulSoup(mock_bbref_html["player_stats"], 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.get_historical_players("2023-24")
        
        assert result is not None
        assert result["season"] == "2023-24"
        assert "players" in result
        assert "total_players" in result
        assert result["data_source"] == "basketball_reference"
        assert result["total_players"] > 0
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_get_advanced_stats(self, mock_make_request, bbref_fetcher, mock_bbref_html):
        """Test getting advanced statistics."""
        mock_soup = BeautifulSoup(mock_bbref_html["advanced_stats"], 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.get_advanced_stats("2023-24")
        
        assert result is not None
        assert result["season"] == "2023-24"
        assert "advanced_stats" in result
        assert result["total_players"] > 0
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_get_shooting_splits(self, mock_make_request, bbref_fetcher, mock_bbref_html):
        """Test getting shooting splits."""
        mock_soup = BeautifulSoup(mock_bbref_html["player_shooting"], 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.get_shooting_splits("stewabr01", "2023-24")
        
        assert result is not None
        assert result["player_id"] == "stewabr01"
        assert result["season"] == "2023-24"
        assert "shooting_splits" in result
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_get_lineup_data(self, mock_make_request, bbref_fetcher, mock_bbref_html):
        """Test getting lineup data."""
        mock_soup = BeautifulSoup(mock_bbref_html["lineup_data"], 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.get_lineup_data("2023-24")
        
        assert result is not None
        assert result["season"] == "2023-24"
        assert "lineup_data" in result
        assert result["total_lineups"] > 0
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_get_playoff_stats(self, mock_make_request, bbref_fetcher, mock_bbref_html):
        """Test getting playoff statistics."""
        mock_soup = BeautifulSoup(mock_bbref_html["player_stats"], 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.get_playoff_stats("2023-24")
        
        assert result is not None
        assert result["season"] == "2023-24"
        assert "playoff_stats" in result
        assert result["total_players"] > 0
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_validate_player_data(self, mock_make_request, bbref_fetcher):
        """Test player data validation."""
        player_html = """
        <html>
            <h1>Breanna Stewart</h1>
            <table id="stats">
                <thead><tr><th>Season</th><th>PTS</th></tr></thead>
                <tbody>
                    <tr><td>2023-24</td><td>21.9</td></tr>
                </tbody>
            </table>
        </html>
        """
        
        mock_soup = BeautifulSoup(player_html, 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.validate_player_data("stewabr01", "2023-24")
        
        assert result is not None
        assert result["player_id"] == "stewabr01"
        assert result["player_name"] == "Breanna Stewart"
        assert result["season"] == "2023-24"
        assert result["validation_status"] == "success"
        assert result["data_points"] > 0
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_validate_player_data_not_found(self, mock_make_request, bbref_fetcher):
        """Test player data validation when player not found."""
        player_html = """
        <html>
            <h1>Unknown Player</h1>
            <table id="stats">
                <thead><tr><th>Season</th><th>PTS</th></tr></thead>
                <tbody>
                    <tr><td>2024-25</td><td>0.0</td></tr>
                </tbody>
            </table>
        </html>
        """
        
        mock_soup = BeautifulSoup(player_html, 'html.parser')
        mock_make_request.return_value = mock_soup
        
        result = await bbref_fetcher.validate_player_data("unknown01", "2023-24")
        
        assert result is not None
        assert result["player_id"] == "unknown01"
        assert result["player_name"] == "Unknown Player"
        assert result["season"] == "2023-24"
        assert result["validation_status"] == "not_found"
        assert result["data_points"] == 0
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, '_make_request')
    async def test_validate_player_data_no_data(self, mock_make_request, bbref_fetcher):
        """Test player data validation with no data."""
        mock_make_request.return_value = None
        
        result = await bbref_fetcher.validate_player_data("nonexistent", "2023-24")
        
        assert result is None
    
    def test_validate_player_dataframe(self, bbref_fetcher):
        """Test player DataFrame validation and cleaning."""
        # Create test DataFrame with various issues
        df = pd.DataFrame([
            {"player": "  Player 1  ", "age": 25, "games": "82", "pts": 20.5},
            {"player": "Player 2", "age": None, "games": None, "pts": "invalid"},
            {"player": "Player 1", "age": 25, "games": "82", "pts": 20.5},  # Duplicate
        ])
        
        cleaned_df = bbref_fetcher._validate_player_dataframe(df)
        
        assert len(cleaned_df) == 2  # Removed one duplicate
        assert cleaned_df["player"].iloc[0] == "Player 1"  # Cleaned whitespace
        assert cleaned_df["age"].iloc[0] == 25  # Numeric conversion
        assert cleaned_df["games"].iloc[0] == 82  # Numeric conversion
    
    def test_calculate_derived_metrics(self, bbref_fetcher):
        """Test calculation of derived metrics."""
        df = pd.DataFrame([
            {"true_shooting_percentage": "0.642", "usage_percentage": "28.4"}
        ])
        
        processed_df = bbref_fetcher._calculate_derived_metrics(df)
        
        # Should convert strings to numerics
        assert processed_df["true_shooting_percentage"].iloc[0] == 0.642
        assert processed_df["usage_percentage"].iloc[0] == 28.4
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, 'get_historical_players')
    async def test_fetch_multiple_seasons_players(self, mock_get_players, bbref_fetcher):
        """Test fetching multiple seasons of player data."""
        mock_get_players.side_effect = [
            {"season": "2021-22", "total_players": 450},
            {"season": "2022-23", "total_players": 452},
            {"season": "2023-24", "total_players": 449},
        ]
        
        seasons = ["2021-22", "2022-23", "2023-24"]
        results = await bbref_fetcher.fetch_multiple_seasons(seasons, "players")
        
        assert len(results) == 3
        assert all(key in results for key in seasons)
        assert results["2021-22"]["total_players"] == 450
        assert results["2022-23"]["total_players"] == 452
        assert results["2023-24"]["total_players"] == 449
    
    @pytest.mark.asyncio
    @patch.object(BBRefFetcher, 'get_historical_players')
    async def test_fetch_multiple_seasons_with_error(self, mock_get_players, bbref_fetcher):
        """Test fetching multiple seasons with some errors."""
        mock_get_players.side_effect = [
            {"season": "2021-22", "total_players": 450},
            Exception("Network error"),
            {"season": "2023-24", "total_players": 449},
        ]
        
        seasons = ["2021-22", "2022-23", "2023-24"]
        results = await bbref_fetcher.fetch_multiple_seasons(seasons, "players")
        
        assert len(results) == 3
        assert results["2021-22"]["total_players"] == 450
        assert results["2022-23"] is None
        assert results["2023-24"]["total_players"] == 449
    
    @pytest.mark.asyncio
    async def test_fetch_multiple_seasons_invalid_data_type(self, bbref_fetcher):
        """Test fetching multiple seasons with invalid data type."""
        seasons = ["2021-22", "2022-23"]
        results = await bbref_fetcher.fetch_multiple_seasons(seasons, "invalid")
        
        assert len(results) == 0  # No results for invalid data type


# ============================================================================
# Rate Limiter Tests
# ============================================================================

class TestRateLimiters:
    """Test suite for rate limiter implementations."""
    
    @pytest.mark.asyncio
    async def test_bbref_rate_limiter(self):
        """Test BBRef rate limiter."""
        limiter = BBRefRateLimiter(min_delay=0.1, max_delay=0.2)
        
        # First request should be immediate
        start_time = time.time()
        await limiter.wait()
        first_elapsed = time.time() - start_time
        
        assert first_elapsed < 0.01  # Nearly immediate
        
        # Second request should wait
        start_time = time.time()
        await limiter.wait()
        second_elapsed = time.time() - start_time
        
        assert 0.09 <= second_elapsed <= 0.25  # Between min_delay and max_delay + jitter
    
    @pytest.mark.asyncio
    async def test_base_fetcher_rate_limiter(self, fetcher_config):
        """Test base fetcher rate limiter."""
        rate_limiter = RateLimiter(max_requests=3, window_seconds=1)
        
        # Should allow up to 3 requests immediately
        assert await rate_limiter.acquire() is True
        assert await rate_limiter.acquire() is True
        assert await rate_limiter.acquire() is True
        
        # Fourth request should wait
        start_time = time.time()
        result = await rate_limiter.acquire()
        elapsed = time.time() - start_time
        
        # Should wait until window expires
        assert elapsed >= 1.0 or result is False
    
    @pytest.mark.asyncio
    async def test_base_fetcher_rate_limiter_wait_for_slot(self, fetcher_config):
        """Test base fetcher rate limiter wait for slot."""
        rate_limiter = RateLimiter(max_requests=1, window_seconds=0.5)
        
        # Take the only slot
        await rate_limiter.acquire()
        
        # Wait for a new slot
        start_time = time.time()
        await rate_limiter.wait_for_slot()
        elapsed = time.time() - start_time
        
        # Should wait at least the window duration
        assert elapsed >= 0.49  # Allow small margin for timing


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegrationScenarios:
    """Integration tests for realistic scenarios."""
    
    @pytest.mark.asyncio
    async def test_wehoop_full_workflow(self, wehoop_config, sample_team_data):
        """Test complete Wehoop workflow with mocking."""
        with patch('sportsdataverse.wnba.wnba_teams') as mock_teams, \
             patch('sportsdataverse.wnba.wnba_players') as mock_players, \
             patch('sportsdataverse.wnba.wnba_games') as mock_games:
            
            # Setup mock responses
            mock_teams.return_value = pd.DataFrame([sample_team_data])
            mock_players.return_value = pd.DataFrame([{
                "player_id": 1628889,
                "first_name": "Breanna",
                "last_name": "Stewart", 
                "full_name": "Breanna Stewart",
                "team_id": 1611661323,
                "team_name": "Seattle Storm",
                "position": "F"
            }])
            mock_games.return_value = pd.DataFrame([{
                "game_id": 401525671,
                "season": 2023,
                "game_date": "2023-08-06",
                "status": "Final",
                "home_team_id": 1611661323,
                "away_team_id": 1611661317,
                "home_team_score": 83,
                "away_team_score": 78
            }])
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                # Fetch teams
                teams = await fetcher.get_teams()
                assert len(teams) == 1
                
                # Fetch players
                players = await fetcher.get_players("2023")
                assert len(players) == 1
                
                # Fetch games
                games = await fetcher.get_games("2023")
                assert len(games) == 1
                
                # Verify data consistency
                assert teams[0].team_id == players[0].team_id
                assert teams[0].team_id == games[0].home_team_id
    
    @pytest.mark.asyncio
    async def test_espn_full_workflow(self, mock_espn_responses):
        """Test complete ESPN workflow with mocking."""
        with patch.object(ESPNWNBAFetcher, '_make_request') as mock_make_request:
            # All requests return different responses
            mock_make_request.side_effect = [
                mock_espn_responses["live_games"],
                mock_espn_responses["standings"],
                mock_espn_responses["rosters"],
                mock_espn_responses["injuries"]
            ]
            
            async with ESPNWNBAFetcher() as fetcher:
                # Get live games
                live_games = await fetcher.get_live_games()
                assert len(live_games) == 1
                
                # Get standings
                standings = await fetcher.get_team_standings()
                assert len(standings) == 1
                
                # Get rosters
                rosters = await fetcher.get_rosters()
                assert len(rosters) == 1
                
                # Get injuries
                injuries = await fetcher.get_injuries()
                assert len(injuries) == 1
    
    @pytest.mark.asyncio
    async def test_bbref_validation_workflow(self, bbref_fetcher, mock_bbref_html):
        """Test Basketball Reference validation workflow."""
        with patch.object(BBRefFetcher, '_make_request') as mock_make_request:
            player_html = """
            <html>
                <h1>Breanna Stewart</h1>
                <table id="stats">
                    <thead><tr><th>Season</th><th>Team</th><th>G</th><th>MP</th><th>PTS</th></tr></thead>
                    <tbody>
                        <tr><td>2023-24</td><td>SEA</td><td>34</td><td>1023</td><td>21.9</td></tr>
                    </tbody>
                </table>
            </html>
            """
            
            mock_soup = BeautifulSoup(player_html, 'html.parser')
            mock_make_request.return_value = mock_soup
            
            # Validate player data
            result = await bbref_fetcher.validate_player_data("stewabr01", "2023-24")
            
            assert result["validation_status"] == "success"
            assert len(result["season_data"]) == 1
            assert result["season_data"][0]["pts"] == 21.9
    
    @pytest.mark.asyncio
    async def test_error_recovery_scenarios(self, wehoop_config):
        """Test error recovery in realistic scenarios."""
        with patch('sportsdataverse.wnba.wnba_teams') as mock_teams:
            # Simulate network errors followed by success
            mock_teams.side_effect = [
                Exception("Network error 1"),
                Exception("Network error 2"),
                pd.DataFrame([{
                    "team_id": 1611661323,
                    "team_name": "Seattle Storm",
                    "team_abbreviation": "SEA",
                    "team_nickname": "Storm",
                    "city": "Seattle",
                    "state": "WA"
                }])
            ]
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                teams = await fetcher.get_teams()
                
                assert len(teams) == 1
                assert teams[0].team_name == "Seattle Storm"
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, wehoop_config):
        """Test concurrent request handling."""
        with patch('sportsdataverse.wnba.wnba_teams') as mock_teams:
            mock_teams.return_value = pd.DataFrame([{
                "team_id": i,
                "team_name": f"Team {i}",
                "team_abbreviation": f"T{i:02d}",
                "team_nickname": f"Nickname {i}",
                "city": f"City {i}",
                "state": "XX"
            } for i in range(12)])  # 12 teams
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                # Make multiple concurrent requests
                tasks = [
                    fetcher.get_teams() for _ in range(5)
                ]
                
                results = await asyncio.gather(*tasks)
                
                # All requests should return the same data
                for result in results:
                    assert len(result) == 12
                    assert result[0].team_name == "Team 1"
    
    @pytest.mark.asyncio
    async def test_large_data_handling(self, wehoop_config):
        """Test handling of large datasets."""
        with patch('sportsdataverse.wnba.wnba_players') as mock_players:
            # Simulate large dataset (500+ players)
            large_player_data = [{
                "player_id": i,
                "first_name": f"Player{i}",
                "last_name": "Test",
                "full_name": f"Player{i} Test",
                "team_id": 1611661323,
                "team_name": "Test Team",
                "position": "G"
            } for i in range(500)]
            
            mock_players.return_value = pd.DataFrame(large_player_data)
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                players = await fetcher.get_players("2023")
                
                assert len(players) == 500
                assert all(isinstance(player, Player) for player in players)


# ============================================================================
# Performance and Load Tests
# ============================================================================

class TestPerformanceTests:
    """Performance and load tests for data fetchers."""
    
    @pytest.mark.asyncio
    async def test_rate_limiter_performance(self, fetcher_config):
        """Test rate limiter performance with high request volume."""
        rate_limiter = RateLimiter(max_requests=100, window_seconds=60)
        
        # Make 100 requests quickly
        start_time = time.time()
        results = []
        
        for _ in range(100):
            result = await rate_limiter.acquire()
            results.append(result)
        
        elapsed = time.time() - start_time
        
        # First 100 should succeed immediately
        assert all(results[:100])  # All should be True
        assert elapsed < 0.1  # Should complete quickly
    
    @pytest.mark.asyncio
    async def test_concurrent_fetcher_performance(self, wehoop_config):
        """Test performance with concurrent fetcher operations."""
        with patch('sportsdataverse.wnba.wnba_teams') as mock_teams:
            mock_teams.return_value = pd.DataFrame([{
                "team_id": i,
                "team_name": f"Team {i}",
                "team_abbreviation": f"T{i:02d}",
                "team_nickname": f"Nickname {i}",
                "city": f"City {i}",
                "state": "XX"
            } for i in range(12)])
            
            start_time = time.time()
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                # Create multiple tasks
                tasks = []
                for season in ["2021", "2022", "2023"]:
                    # Note: This will actually call the same mock, but tests concurrency
                    tasks.append(fetcher.get_teams())
                
                results = await asyncio.gather(*tasks)
            
            elapsed = time.time() - start_time
            
            # Should complete all operations in reasonable time
            assert elapsed < 5.0  # Should complete within 5 seconds
            assert all(len(result) == 12 for result in results)
    
    @pytest.mark.asyncio
    async def test_memory_usage_large_datasets(self, wehoop_config):
        """Test memory usage with large datasets."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        with patch('sportsdataverse.wnba.wnba_players') as mock_players:
            # Create very large dataset
            large_data = [{
                "player_id": i,
                "first_name": f"VeryLongFirstName{i}",
                "last_name": f"VeryLongLastName{i}",
                "full_name": f"Very Long Full Name {i} With Extra Words",
                "team_id": 1611661323 + (i % 12),
                "team_name": f"Team with very long name {i % 12}",
                "position": "G" if i % 2 == 0 else "F"
            } for i in range(1000)]
            
            mock_players.return_value = pd.DataFrame(large_data)
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                players = await fetcher.get_players("2023")
                
                # Process the data (simulate real usage)
                total_names = sum(len(player.full_name) for player in players)
                team_names = set(player.team_name for player in players)
                
                final_memory = process.memory_info().rss
                memory_increase = final_memory - initial_memory
                
                # Memory increase should be reasonable (less than 100MB for 1000 players)
                assert memory_increase < 100 * 1024 * 1024
                assert len(players) == 1000
                assert len(team_names) == 12
    
    @pytest.mark.asyncio
    async def test_timeout_handling_performance(self, wehoop_config):
        """Test timeout handling performance."""
        with patch('aiohttp.ClientSession') as mock_session_class:
            # Simulate slow responses
            async def slow_response():
                await asyncio.sleep(2)  # Longer than timeout
                return Mock(status=200, text=AsyncMock(return_value="slow response"))
            
            mock_session = AsyncMock()
            mock_session.__aenter__ = AsyncMock(return_value=slow_response())
            mock_session_class.return_value = mock_session
            
            # Should timeout quickly
            start_time = time.time()
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                with pytest.raises(Exception):  # Should raise timeout or similar error
                    await fetcher.get_teams()
            
            elapsed = time.time() - start_time
            
            # Should timeout within reasonable time (not wait for slow response)
            assert elapsed < 10.0  # Should not wait for slow response


# ============================================================================
# Utility Functions for Testing
# ============================================================================

def create_mock_response(status: int = 200, data: Any = None, content_type: str = "application/json"):
    """Create a mock HTTP response for testing."""
    mock_response = Mock()
    mock_response.status = status
    
    if content_type == "application/json":
        mock_response.json = AsyncMock(return_value=data)
    elif content_type == "text/html":
        mock_response.text = AsyncMock(return_value=data)
    
    return mock_response


def generate_test_data(num_records: int, data_type: str = "player"):
    """Generate test data for performance testing."""
    import random
    
    if data_type == "player":
        return [
            {
                "player_id": i,
                "first_name": f"Player{i}",
                "last_name": f"Test",
                "full_name": f"Player{i} Test",
                "team_id": 1611661323 + (i % 12),
                "team_name": f"Team {i % 12}",
                "position": random.choice(["G", "F", "C"]),
                "height": f"{random.randint(65, 84)}-{random.randint(0, 11)}",
                "weight": str(random.randint(140, 250)),
                "birth_date": f"{random.randint(1975, 2000)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
            }
            for i in range(num_records)
        ]
    
    elif data_type == "game":
        return [
            {
                "game_id": 400000000 + i,
                "season": 2023,
                "game_date": f"2023-{random.randint(5, 10):02d}-{random.randint(1, 28):02d}",
                "status": random.choice(["Final", "In Progress", "Scheduled"]),
                "home_team_id": 1611661323 + (i % 12),
                "away_team_id": 1611661323 + ((i + 1) % 12),
                "home_team_score": random.randint(60, 120),
                "away_team_score": random.randint(60, 120),
                "season_type": "Regular Season"
            }
            for i in range(num_records)
        ]


# ============================================================================
# Test Configuration and Execution
# ============================================================================

if __name__ == "__main__":
    # Configure pytest
    pytest_args = [
        __file__,
        "-v",  # Verbose output
        "--tb=short",  # Traceback format
        "--strict-markers",  # Strict marker checking
        "--disable-warnings",  # Disable warnings for cleaner output
        "--asyncio-mode=auto",  # Auto-detect asyncio mode
    ]
    
    # Add coverage if available
    try:
        import pytest_cov
        pytest_args.extend(["--cov=app.data_pipeline.fetchers", "--cov-report=html"])
    except ImportError:
        pass
    
    # Run tests
    pytest.main(pytest_args)


# ============================================================================
# Additional Test Cases for Edge Cases and Error Scenarios
# ============================================================================

class TestEdgeCasesAndErrorScenarios:
    """Additional edge case and error scenario tests."""
    
    @pytest.mark.asyncio
    async def test_wehoop_empty_response_handling(self, wehoop_config):
        """Test Wehoop handling of empty responses."""
        with patch('sportsdataverse.wnba.wnba_teams') as mock_teams:
            mock_teams.return_value = pd.DataFrame()  # Empty DataFrame
            
            async with WehoopFetcher(wehoop_config) as fetcher:
                teams = await fetcher.get_teams()
                
                assert teams == []
    
    @pytest.mark.asyncio
    async def test_espn_malformed_response_handling(self):
        """Test ESPN handling of malformed responses."""
        with patch.object(ESPNWNBAFetcher, '_make_request') as mock_make_request:
            malformed_response = {"invalid": "structure"}
            mock_make_request.return_value = malformed_response
            
            async with ESPNWNBAFetcher() as fetcher:
                live_games = await fetcher.get_live_games()
                
                # Should return empty list when data is malformed
                assert live_games == []
    
    @pytest.mark.asyncio
    async def test_bbref_complex_table_parsing(self, bbref_fetcher):
        """Test Basketball Reference parsing of complex table structures."""
        complex_html = """
        <table id="per_game_stats">
            <thead>
                <tr class="thead">
                    <th>Player</th>
                    <th>Pos</th>
                    <th colspan="2">Shooting</th>
                </tr>
                <tr>
                    <th></th>
                    <th></th>
                    <th>FG%</th>
                    <th>3P%</th>
                </tr>
            </thead>
            <tbody>
                <tr class="full_table">
                    <td>Player 1</td>
                    <td>G</td>
                    <td>0.500</td>
                    <td>0.400</td>
                </tr>
                <tr class="partial_table">
                    <td>Player 2</td>
                    <td>F</td>
                    <td>0.450</td>
                    <td>0.350</td>
                </tr>
            </tbody>
        </table>
        """
        
        soup = BeautifulSoup(complex_html, 'html.parser')
        table = soup.find("table", {"id": "per_game_stats"})
        
        df = bbref_fetcher._parse_table(table)
        
        assert df is not None
        # Should handle complex headers properly
        assert len(df.columns) >= 2
    
    @pytest.mark.asyncio
    async def test_retry_logic_exponential_backoff_timing(self, wehoop_config):
        """Test that retry logic uses proper exponential backoff timing."""
        import time
        
        call_times = []
        
        def mock_with_delays(*args, **kwargs):
            call_times.append(time.time())
            if len(call_times) <= 3:
                raise Exception("Network error")
            return pd.DataFrame([{"test": "data"}])
        
        with patch('sportsdataverse.wnba.wnba_teams', side_effect=mock_with_delays):
            async with WehoopFetcher(wehoop_config) as fetcher:
                start_time = time.time()
                try:
                    await fetcher.get_teams()
                except Exception:
                    pass
                
                # Verify exponential backoff
                assert len(call_times) == 4  # 3 failures + 1 success
                
                # Check timing differences
                if len(call_times) >= 2:
                    first_delay = call_times[1] - call_times[0]
                if len(call_times) >= 3:
                    second_delay = call_times[2] - call_times[1]
                if len(call_times) >= 4:
                    third_delay = call_times[3] - call_times[2]
                
                # Each delay should be roughly double the previous (exponential backoff)
                assert second_delay >= first_delay * 1.5  # Allow some tolerance
                assert third_delay >= second_delay * 1.5


# Add the new test fixture for BBRef fetcher
@pytest.fixture
def bbref_fetcher():
    """Create a Basketball Reference fetcher for testing."""
    return BBRefFetcher(timeout=30, max_retries=3)


# Mark all async tests
pytestmark = pytest.mark.asyncio


# Configure logging for tests
logging.basicConfig(
    level=logging.WARNING,  # Reduce noise during testing
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


# Add markers for different test types
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )


if __name__ == "__main__":
    # Additional pytest configuration for CI/CD
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        pytest.main(["--help"])
    else:
        # Default test run with coverage
        pytest_args = [__file__, "-v", "--cov=app.data_pipeline.fetchers"]
        
        # Add coverage reporting
        try:
            pytest_args.extend([
                "--cov-report=term-missing",
                "--cov-report=html:htmlcov",
                "--cov-fail-under=80"
            ])
        except Exception:
            pass
        
        sys.exit(pytest.main(pytest_args))