"""
WNBA Data Fetcher using the wehoop library.

This module provides async data fetching capabilities for WNBA historical data
using the SportsDataverse wehoop library. It includes comprehensive error handling,
retry logic with exponential backoff, data validation, and rate limiting.

Example usage:
    from app.data_pipeline.fetchers.wehoop_fetcher import WehoopFetcher
    
    fetcher = WehoopFetcher()
    
    # Fetch teams
    teams = await fetcher.get_teams()
    
    # Fetch games for a season
    games = await fetcher.get_games(season="2023")
    
    # Fetch play-by-play data
    plays = await fetcher.get_play_by_play(game_id=12345)
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta
import aiohttp
import aiofiles

from pydantic import BaseModel, ValidationError, validator
import sportsdataverse as sdv
from sportsdataverse.wnba import wnba
from sportsdataverse.wnba.wnba_games import wnba_games
from sportsdataverse.wnba.wnba_teams import wnba_teams
from sportsdataverse.wnba.wnba_players import wnba_players
from sportsdataverse.wnba.wnba_schedule import wnba_schedule

# Configure logging
logger = logging.getLogger(__name__)


class WehoopConfig(BaseModel):
    """Configuration for WehoopFetcher."""
    
    max_retries: int = 3
    retry_delay: float = 1.0
    rate_limit_delay: float = 0.5
    timeout: int = 30
    max_concurrent_requests: int = 5
    
    @validator('max_retries')
    def validate_max_retries(cls, v):
        if v < 0 or v > 10:
            raise ValueError('max_retries must be between 0 and 10')
        return v
    
    @validator('retry_delay', 'rate_limit_delay')
    def validate_delays(cls, v):
        if v < 0:
            raise ValueError('Delays must be non-negative')
        return v


class Team(BaseModel):
    """WNBA Team data model."""
    
    team_id: int
    team_name: str
    team_abbreviation: str
    team_nickname: str
    city: str
    state: str
    conference: Optional[str] = None
    division: Optional[str] = None
    founded: Optional[int] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class Player(BaseModel):
    """WNBA Player data model."""
    
    player_id: int
    first_name: str
    last_name: str
    full_name: str
    team_id: Optional[int] = None
    team_name: Optional[str] = None
    position: Optional[str] = None
    height: Optional[str] = None
    weight: Optional[str] = None
    birth_date: Optional[str] = None
    college: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class Game(BaseModel):
    """WNBA Game data model."""
    
    game_id: int
    season: int
    game_date: str
    status: str
    home_team_id: int
    away_team_id: int
    home_team_score: Optional[int] = None
    away_team_score: Optional[int] = None
    season_type: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class PlayByPlay(BaseModel):
    """Play-by-play event data model."""
    
    game_id: int
    event_id: int
    event_type: str
    event_time: str
    period: int
    clock: str
    description: str
    player_id: Optional[int] = None
    player_name: Optional[str] = None
    team_id: Optional[int] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class BoxScore(BaseModel):
    """Game box score data model."""
    
    game_id: int
    team_id: int
    player_id: int
    player_name: str
    minutes: Optional[int] = None
    points: Optional[int] = None
    rebounds: Optional[int] = None
    assists: Optional[int] = None
    steals: Optional[int] = None
    blocks: Optional[int] = None
    turnovers: Optional[int] = None
    field_goals_made: Optional[int] = None
    field_goals_attempted: Optional[int] = None
    field_goal_percentage: Optional[float] = None
    three_points_made: Optional[int] = None
    three_points_attempted: Optional[int] = None
    three_point_percentage: Optional[float] = None
    free_throws_made: Optional[int] = None
    free_throws_attempted: Optional[int] = None
    free_throw_percentage: Optional[float] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class ShotChart(BaseModel):
    """Shot chart data model with x/y coordinates."""
    
    game_id: int
    player_id: int
    player_name: str
    team_id: int
    shot_id: int
    event_id: int
    quarter: int
    game_clock: str
    shot_clock: Optional[float] = None
    x_coordinate: Optional[float] = None
    y_coordinate: Optional[float] = None
    shot_value: int
    shot_result: str
    shot_type: Optional[str] = None
    area: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class Season(BaseModel):
    """Season data model."""
    
    season: int
    season_name: str
    season_start: str
    season_end: str
    regular_season_start: Optional[str] = None
    regular_season_end: Optional[str] = None
    post_season_start: Optional[str] = None
    post_season_end: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }


class WehoopFetcher:
    """
    WNBA Data Fetcher using the wehoop library.
    
    Provides async methods to fetch WNBA data including teams, players, games,
    play-by-play data, box scores, shot charts, and season information.
    
    Features:
    - Async/await support for FastAPI compatibility
    - Comprehensive error handling with retry logic
    - Exponential backoff for failed requests
    - Data validation using Pydantic models
    - Rate limiting for respectful API usage
    - Detailed logging for monitoring
    - Support for all WNBA seasons (2002-2024)
    
    Example:
        ```python
        from app.data_pipeline.fetchers.wehoop_fetcher import WehoopFetcher
        
        async def fetch_data():
            fetcher = WehoopFetcher()
            
            # Get all teams
            teams = await fetcher.get_teams()
            print(f"Found {len(teams)} teams")
            
            # Get players for a season
            players = await fetcher.get_players(season="2023")
            print(f"Found {len(players)} players")
            
            # Get games for a season
            games = await fetcher.get_games(season="2023")
            print(f"Found {len(games)} games")
            
            if games:
                # Get play-by-play for first game
                game_id = games[0].game_id
                pbp = await fetcher.get_play_by_play(game_id)
                print(f"Found {len(pbp)} events")
                
                # Get box scores
                box_score = await fetcher.get_box_scores(game_id)
                print(f"Found {len(box_score)} player stats")
                
                # Get shot charts
                shot_chart = await fetcher.get_shot_charts(game_id)
                print(f"Found {len(shot_chart)} shots")
        
        # Run the async function
        asyncio.run(fetch_data())
        ```
    """
    
    def __init__(self, config: Optional[WehoopConfig] = None):
        """
        Initialize the WehoopFetcher.
        
        Args:
            config: Optional configuration object. If not provided, uses defaults.
        """
        self.config = config or WehoopConfig()
        self._session: Optional[aiohttp.ClientSession] = None
        self._semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)
        self._last_request_time = 0
        
        # Initialize the wehoop wrapper
        self.wnba = wnba()
        
        logger.info(
            f"WehoopFetcher initialized with config: "
            f"max_retries={self.config.max_retries}, "
            f"timeout={self.config.timeout}, "
            f"rate_limit_delay={self.config.rate_limit_delay}s"
        )
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self._initialize_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self._cleanup_session()
    
    async def _initialize_session(self) -> None:
        """Initialize aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
            logger.debug("Initialized aiohttp session")
    
    async def _cleanup_session(self) -> None:
        """Cleanup aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()
            logger.debug("Cleaned up aiohttp session")
    
    async def _rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        current_time = datetime.now().timestamp()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < self.config.rate_limit_delay:
            sleep_time = self.config.rate_limit_delay - time_since_last
            await asyncio.sleep(sleep_time)
        
        self._last_request_time = datetime.now().timestamp()
    
    async def _retry_request(
        self,
        func: callable,
        *args: Any,
        **kwargs: Any
    ) -> Any:
        """
        Execute a request with retry logic and exponential backoff.
        
        Args:
            func: The async function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function
            
        Returns:
            The result of the function call
            
        Raises:
            The last exception if all retries are exhausted
        """
        last_exception = None
        delay = self.config.retry_delay
        
        for attempt in range(self.config.max_retries + 1):
            try:
                async with self._semaphore:
                    await self._rate_limit()
                    result = await func(*args, **kwargs)
                    logger.debug(f"Request successful on attempt {attempt + 1}")
                    return result
                    
            except Exception as e:
                last_exception = e
                logger.warning(
                    f"Request failed on attempt {attempt + 1}/{self.config.max_retries + 1}: {str(e)}"
                )
                
                if attempt < self.config.max_retries:
                    await asyncio.sleep(delay)
                    delay *= 2  # Exponential backoff
        
        logger.error(f"All retry attempts failed. Last exception: {str(last_exception)}")
        raise last_exception
    
    def _validate_data(self, data: Any, model_class: BaseModel) -> List[BaseModel]:
        """
        Validate data against a Pydantic model.
        
        Args:
            data: The data to validate
            model_class: The Pydantic model class
            
        Returns:
            List of validated model instances
            
        Raises:
            ValidationError: If data validation fails
        """
        if isinstance(data, dict) and 'data' in data:
            data_items = data['data']
        elif isinstance(data, list):
            data_items = data
        elif isinstance(data, dict):
            data_items = [data]
        else:
            data_items = []
        
        validated_items = []
        errors = []
        
        for item in data_items:
            try:
                validated_item = model_class(**item)
                validated_items.append(validated_item)
            except ValidationError as e:
                errors.append(f"Validation error: {str(e)}")
                logger.warning(f"Failed to validate item: {str(e)}")
        
        if errors:
            logger.warning(f"Validation completed with {len(errors)} errors")
        
        return validated_items
    
    async def get_teams(self) -> List[Team]:
        """
        Fetch all WNBA teams with metadata.
        
        Returns:
            List of Team objects containing team information
            
        Raises:
            Exception: If unable to fetch teams after retries
            
        Example:
            ```python
            fetcher = WehoopFetcher()
            teams = await fetcher.get_teams()
            for team in teams:
                print(f"{team.city} {team.team_nickname} ({team.team_abbreviation})")
            ```
        """
        logger.info("Fetching WNBA teams")
        
        async def _fetch_teams() -> List[Team]:
            data = self.wnba.teams()
            return self._validate_data(data, Team)
        
        try:
            teams = await self._retry_request(_fetch_teams)
            logger.info(f"Successfully fetched {len(teams)} teams")
            return teams
        except Exception as e:
            logger.error(f"Failed to fetch teams: {str(e)}")
            raise
    
    async def get_players(self, season: str) -> List[Player]:
        """
        Get all players for a specific season.
        
        Args:
            season: The season year (e.g., "2023", "2024")
            
        Returns:
            List of Player objects for the specified season
            
        Raises:
            ValueError: If season format is invalid
            Exception: If unable to fetch players after retries
            
        Example:
            ```python
            players = await fetcher.get_players(season="2023")
            for player in players:
                print(f"{player.full_name} - {player.team_name}")
            ```
        """
        logger.info(f"Fetching WNBA players for season {season}")
        
        # Validate season format
        if not season.isdigit() or len(season) != 4:
            raise ValueError(f"Invalid season format: {season}. Use YYYY format (e.g., '2023')")
        
        year = int(season)
        if year < 2002 or year > 2024:
            logger.warning(f"Season {season} may not have data available (valid range: 2002-2024)")
        
        async def _fetch_players() -> List[Player]:
            players_df = wnba_players(season=season)
            if players_df is None or players_df.empty:
                logger.warning(f"No player data found for season {season}")
                return []
            
            # Convert DataFrame to dict records
            data = players_df.to_dict('records')
            return self._validate_data(data, Player)
        
        try:
            players = await self._retry_request(_fetch_players)
            logger.info(f"Successfully fetched {len(players)} players for season {season}")
            return players
        except Exception as e:
            logger.error(f"Failed to fetch players for season {season}: {str(e)}")
            raise
    
    async def get_games(self, season: str) -> List[Game]:
        """
        Get all games for a season.
        
        Args:
            season: The season year (e.g., "2023", "2024")
            
        Returns:
            List of Game objects for the specified season
            
        Raises:
            ValueError: If season format is invalid
            Exception: If unable to fetch games after retries
            
        Example:
            ```python
            games = await fetcher.get_games(season="2023")
            for game in games:
                print(f"Game {game.game_id}: {game.home_team_id} vs {game.away_team_id}")
            ```
        """
        logger.info(f"Fetching WNBA games for season {season}")
        
        # Validate season format
        if not season.isdigit() or len(season) != 4:
            raise ValueError(f"Invalid season format: {season}. Use YYYY format (e.g., '2023')")
        
        year = int(season)
        if year < 2002 or year > 2024:
            logger.warning(f"Season {season} may not have data available (valid range: 2002-2024)")
        
        async def _fetch_games() -> List[Game]:
            games_df = wnba_games(season=season)
            if games_df is None or games_df.empty:
                logger.warning(f"No game data found for season {season}")
                return []
            
            # Convert DataFrame to dict records
            data = games_df.to_dict('records')
            return self._validate_data(data, Game)
        
        try:
            games = await self._retry_request(_fetch_games)
            logger.info(f"Successfully fetched {len(games)} games for season {season}")
            return games
        except Exception as e:
            logger.error(f"Failed to fetch games for season {season}: {str(e)}")
            raise
    
    async def get_play_by_play(self, game_id: int) -> List[PlayByPlay]:
        """
        Get detailed play-by-play data for a specific game.
        
        Args:
            game_id: The unique identifier for the game
            
        Returns:
            List of PlayByPlay objects containing event-by-event data
            
        Raises:
            ValueError: If game_id is invalid
            Exception: If unable to fetch play-by-play data after retries
            
        Example:
            ```python
            plays = await fetcher.get_play_by_play(game_id=12345)
            for play in plays:
                print(f"{play.clock} - {play.description}")
            ```
        """
        logger.info(f"Fetching play-by-play data for game {game_id}")
        
        if not isinstance(game_id, int) or game_id <= 0:
            raise ValueError(f"Invalid game_id: {game_id}. Must be a positive integer.")
        
        async def _fetch_play_by_play() -> List[PlayByPlay]:
            pbp_df = self.wnba.pbp(game_id=game_id)
            if pbp_df is None or pbp_df.empty:
                logger.warning(f"No play-by-play data found for game {game_id}")
                return []
            
            # Convert DataFrame to dict records
            data = pbp_df.to_dict('records')
            return self._validate_data(data, PlayByPlay)
        
        try:
            plays = await self._retry_request(_fetch_play_by_play)
            logger.info(f"Successfully fetched {len(plays)} play-by-play events for game {game_id}")
            return plays
        except Exception as e:
            logger.error(f"Failed to fetch play-by-play for game {game_id}: {str(e)}")
            raise
    
    async def get_box_scores(self, game_id: int) -> List[BoxScore]:
        """
        Get box score data for a specific game.
        
        Args:
            game_id: The unique identifier for the game
            
        Returns:
            List of BoxScore objects containing player statistics
            
        Raises:
            ValueError: If game_id is invalid
            Exception: If unable to fetch box scores after retries
            
        Example:
            ```python
            box_scores = await fetcher.get_box_scores(game_id=12345)
            for player in box_scores:
                print(f"{player.player_name}: {player.points} points, {player.rebounds} rebounds")
            ```
        """
        logger.info(f"Fetching box scores for game {game_id}")
        
        if not isinstance(game_id, int) or game_id <= 0:
            raise ValueError(f"Invalid game_id: {game_id}. Must be a positive integer.")
        
        async def _fetch_box_scores() -> List[BoxScore]:
            box_df = self.wnba.boxscore(game_id=game_id)
            if box_df is None or box_df.empty:
                logger.warning(f"No box score data found for game {game_id}")
                return []
            
            # Convert DataFrame to dict records
            data = box_df.to_dict('records')
            return self._validate_data(data, BoxScore)
        
        try:
            box_scores = await self._retry_request(_fetch_box_scores)
            logger.info(f"Successfully fetched {len(box_scores)} box score records for game {game_id}")
            return box_scores
        except Exception as e:
            logger.error(f"Failed to fetch box scores for game {game_id}: {str(e)}")
            raise
    
    async def get_shot_charts(self, game_id: int) -> List[ShotChart]:
        """
        Get shot location data with x/y coordinates for a specific game.
        
        Args:
            game_id: The unique identifier for the game
            
        Returns:
            List of ShotChart objects containing shot location and result data
            
        Raises:
            ValueError: If game_id is invalid
            Exception: If unable to fetch shot charts after retries
            
        Example:
            ```python
            shots = await fetcher.get_shot_charts(game_id=12345)
            for shot in shots[:10]:  # First 10 shots
                print(f"{shot.player_name}: {shot.shot_result} at ({shot.x_coordinate}, {shot.y_coordinate})")
            ```
        """
        logger.info(f"Fetching shot charts for game {game_id}")
        
        if not isinstance(game_id, int) or game_id <= 0:
            raise ValueError(f"Invalid game_id: {game_id}. Must be a positive integer.")
        
        async def _fetch_shot_charts() -> List[ShotChart]:
            shot_df = self.wnba.shotchart(game_id=game_id)
            if shot_df is None or shot_df.empty:
                logger.warning(f"No shot chart data found for game {game_id}")
                return []
            
            # Convert DataFrame to dict records
            data = shot_df.to_dict('records')
            return self._validate_data(data, ShotChart)
        
        try:
            shots = await self._retry_request(_fetch_shot_charts)
            logger.info(f"Successfully fetched {len(shots)} shot chart records for game {game_id}")
            return shots
        except Exception as e:
            logger.error(f"Failed to fetch shot charts for game {game_id}: {str(e)}")
            raise
    
    async def get_seasons(self) -> List[Season]:
        """
        Get available season data (2002-2024).
        
        Returns:
            List of Season objects containing season metadata
            
        Raises:
            Exception: If unable to fetch seasons after retries
            
        Example:
            ```python
            seasons = await fetcher.get_seasons()
            for season in seasons:
                print(f"Season {season.season}: {season.season_name}")
            ```
        """
        logger.info("Fetching available WNBA seasons")
        
        # Pre-defined seasons as fallback since the API might not provide this directly
        seasons = [
            Season(
                season=year,
                season_name=f"WNBA {year}",
                season_start=f"{year}-01-01",
                season_end=f"{year+1 if year != 2024 else 2024}-12-31"
            )
            for year in range(2002, 2025)
        ]
        
        logger.info(f"Returning {len(seasons)} available seasons (2002-2024)")
        return seasons
    
    async def get_team_roster(self, team_id: int, season: str) -> List[Player]:
        """
        Get roster for a specific team in a season.
        
        Args:
            team_id: The unique identifier for the team
            season: The season year (e.g., "2023", "2024")
            
        Returns:
            List of Player objects for the team in the specified season
            
        Raises:
            ValueError: If team_id or season is invalid
            Exception: If unable to fetch roster after retries
            
        Example:
            ```python
            roster = await fetcher.get_team_roster(team_id=1611661323, season="2023")
            for player in roster:
                print(f"{player.full_name} - {player.position}")
            ```
        """
        logger.info(f"Fetching roster for team {team_id} in season {season}")
        
        if not isinstance(team_id, int) or team_id <= 0:
            raise ValueError(f"Invalid team_id: {team_id}. Must be a positive integer.")
        
        if not season.isdigit() or len(season) != 4:
            raise ValueError(f"Invalid season format: {season}. Use YYYY format (e.g., '2023')")
        
        async def _fetch_roster() -> List[Player]:
            roster_df = self.wnba.team_roster(team_id=team_id, season=season)
            if roster_df is None or roster_df.empty:
                logger.warning(f"No roster data found for team {team_id} in season {season}")
                return []
            
            # Convert DataFrame to dict records
            data = roster_df.to_dict('records')
            return self._validate_data(data, Player)
        
        try:
            roster = await self._retry_request(_fetch_roster)
            logger.info(f"Successfully fetched {len(roster)} players for team {team_id} in season {season}")
            return roster
        except Exception as e:
            logger.error(f"Failed to fetch roster for team {team_id} in season {season}: {str(e)}")
            raise
    
    async def close(self) -> None:
        """Close the fetcher and cleanup resources."""
        await self._cleanup_session()
        logger.info("WehoopFetcher closed")


# Factory function for easy instantiation
def create_wehoop_fetcher(config: Optional[WehoopConfig] = None) -> WehoopFetcher:
    """
    Factory function to create a WehoopFetcher instance.
    
    Args:
        config: Optional configuration object
        
    Returns:
        A new WehoopFetcher instance
    """
    return WehoopFetcher(config)


# Example usage and testing
if __name__ == "__main__":
    import json
    
    async def test_fetcher():
        """Test function demonstrating usage."""
        async with WehoopFetcher() as fetcher:
            # Test get_teams
            print("\n=== Testing get_teams() ===")
            teams = await fetcher.get_teams()
            print(f"Found {len(teams)} teams")
            if teams:
                print(f"Sample team: {teams[0].team_name} ({teams[0].team_abbreviation})")
            
            # Test get_seasons
            print("\n=== Testing get_seasons() ===")
            seasons = await fetcher.get_seasons()
            print(f"Found {len(seasons)} seasons")
            print(f"Sample seasons: {seasons[0].season_name} to {seasons[-1].season_name}")
            
            # Test get_players for a recent season
            print("\n=== Testing get_players() ===")
            try:
                players = await fetcher.get_players("2023")
                print(f"Found {len(players)} players in 2023 season")
                if players:
                    print(f"Sample player: {players[0].full_name}")
            except Exception as e:
                print(f"Error fetching players: {e}")
            
            # Test get_games for a recent season
            print("\n=== Testing get_games() ===")
            try:
                games = await fetcher.get_games("2023")
                print(f"Found {len(games)} games in 2023 season")
                if games:
                    print(f"Sample game: Game ID {games[0].game_id}")
            except Exception as e:
                print(f"Error fetching games: {e}")
    
    # Run the test
    asyncio.run(test_fetcher())
