"""
ESPN WNBA Data Fetcher

This module provides async functions to fetch live WNBA data from ESPN's API endpoints.
Supports live game updates, player stats, team standings, and more during WNBA season.

Author: WNBA Data Pipeline
Created: 2025-10-31
"""

import asyncio
import logging
import time
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
import aiohttp
from aiohttp import ClientSession, ClientError, ClientTimeout

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Rate limiting configuration
RATE_LIMIT_DELAY = 2.0  # seconds between requests
MAX_RETRIES = 3
RETRY_DELAY = 5.0

# Headers to mimic browser requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}

# ESPN API endpoints
ESPN_BASE_URL = "https://site.api.espn.com"
STATS_BASE_URL = "https://stats.wnba.com"


@dataclass
class GameData:
    """Data class for game information"""
    game_id: str
    home_team: str
    away_team: str
    home_score: int
    away_score: int
    status: str
    quarter: Optional[int] = None
    time_remaining: Optional[str] = None
    start_time: Optional[datetime] = None


@dataclass
class PlayerGameLog:
    """Data class for player game logs"""
    player_id: str
    player_name: str
    game_date: date
    team: str
    opponent: str
    points: int
    rebounds: int
    assists: int
    minutes: int
    field_goals_made: int
    field_goals_attempted: int
    three_points_made: int
    three_points_attempted: int
    free_throws_made: int
    free_throws_attempted: int
    steals: int
    blocks: int
    turnovers: int


class ESPNWNBAFetcher:
    """
    ESPN WNBA Data Fetcher
    
    Provides async methods to fetch live WNBA data with proper error handling,
    rate limiting, and retry logic for reliable data collection.
    """
    
    def __init__(self):
        """Initialize the ESPN WNBA fetcher"""
        self.session: Optional[ClientSession] = None
        self._last_request_time = 0
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = ClientSession(
            headers=HEADERS,
            timeout=ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(limit=10)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    def _rate_limit(self):
        """Apply rate limiting between requests"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < RATE_LIMIT_DELAY:
            sleep_time = RATE_LIMIT_DELAY - time_since_last
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()
    
    async def _make_request(
        self, 
        url: str, 
        params: Optional[Dict[str, str]] = None,
        retries: int = MAX_RETRIES
    ) -> Optional[Dict[str, Any]]:
        """
        Make HTTP request with retry logic and error handling
        
        Args:
            url: The URL to request
            params: Query parameters
            retries: Number of retry attempts
            
        Returns:
            JSON response data or None if failed
        """
        for attempt in range(retries + 1):
            try:
                self._rate_limit()
                
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"Successfully fetched data from {url}")
                        return data
                    elif response.status == 429:  # Rate limited
                        wait_time = 2 ** attempt * RETRY_DELAY
                        logger.warning(f"Rate limited, waiting {wait_time}s before retry {attempt + 1}")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"HTTP {response.status} error fetching {url}")
                        
            except ClientError as e:
                logger.error(f"Client error on attempt {attempt + 1}: {str(e)}")
                
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}: {str(e)}")
            
            if attempt < retries:
                wait_time = 2 ** attempt * RETRY_DELAY
                logger.info(f"Retrying in {wait_time}s...")
                await asyncio.sleep(wait_time)
        
        logger.error(f"Failed to fetch data from {url} after {retries + 1} attempts")
        return None
    
    def _parse_game_data(self, game: Dict[str, Any]) -> Optional[GameData]:
        """
        Parse game data from ESPN API response
        
        Args:
            game: Game data dictionary from API
            
        Returns:
            GameData object or None if parsing fails
        """
        try:
            game_id = str(game.get('id', ''))
            competitions = game.get('competitions', [])
            
            if not competitions:
                return None
                
            competition = competitions[0]
            competitors = competition.get('competitors', [])
            
            home_team = None
            away_team = None
            home_score = 0
            away_score = 0
            
            for competitor in competitors:
                team_data = competitor.get('team', {})
                team_name = team_data.get('abbreviation', 'UNK')
                score = int(competitor.get('score', 0))
                
                if competitor.get('homeAway') == 'home':
                    home_team = team_name
                    home_score = score
                else:
                    away_team = team_name
                    away_score = score
            
            status = competition.get('status', {}).get('type', {}).get('description', 'Unknown')
            
            # Get quarter and time remaining
            quarter = None
            time_remaining = None
            period = competition.get('status', {}).get('period', 0)
            if period > 0:
                quarter = period
            
            clock = competition.get('status', {}).get('clock', '')
            if clock:
                time_remaining = clock
            
            start_time_str = game.get('date')
            start_time = None
            if start_time_str:
                try:
                    start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
                except (ValueError, TypeError):
                    logger.warning(f"Could not parse start time: {start_time_str}")
            
            return GameData(
                game_id=game_id,
                home_team=home_team or 'UNK',
                away_team=away_team or 'UNK',
                home_score=home_score,
                away_score=away_score,
                status=status,
                quarter=quarter,
                time_remaining=time_remaining,
                start_time=start_time
            )
            
        except (ValueError, KeyError, TypeError) as e:
            logger.error(f"Error parsing game data: {str(e)}")
            return None
    
    async def get_live_games(self) -> List[GameData]:
        """
        Get current games in progress
        
        Returns:
            List of GameData objects for live games
        """
        logger.info("Fetching live games...")
        
        url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/scoreboard"
        data = await self._make_request(url)
        
        if not data:
            return []
        
        try:
            events = data.get('events', [])
            live_games = []
            
            for event in events:
                game_data = self._parse_game_data(event)
                if game_data and game_data.status.lower() in ['in progress', 'halftime']:
                    live_games.append(game_data)
            
            logger.info(f"Found {len(live_games)} live games")
            return live_games
            
        except Exception as e:
            logger.error(f"Error processing live games data: {str(e)}")
            return []
    
    async def get_game_scores(self) -> List[GameData]:
        """
        Get live score updates for all games
        
        Returns:
            List of GameData objects for all games
        """
        logger.info("Fetching game scores...")
        
        url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/scoreboard"
        data = await self._make_request(url)
        
        if not data:
            return []
        
        try:
            events = data.get('events', [])
            games = []
            
            for event in events:
                game_data = self._parse_game_data(event)
                if game_data:
                    games.append(game_data)
            
            logger.info(f"Found {len(games)} games")
            return games
            
        except Exception as e:
            logger.error(f"Error processing game scores: {str(e)}")
            return []
    
    async def get_player_game_logs(
        self, 
        player_id: str, 
        season: Optional[int] = None
    ) -> List[PlayerGameLog]:
        """
        Get recent game logs for a player
        
        Args:
            player_id: ESPN player ID
            season: Season year (e.g., 2024). If None, uses current season.
            
        Returns:
            List of PlayerGameLog objects
        """
        if season is None:
            # Use current or most recent season
            current_year = datetime.now().year
            if datetime.now().month < 5:  # Before WNBA season starts
                season = current_year - 1
            else:
                season = current_year
        
        logger.info(f"Fetching game logs for player {player_id} in {season}")
        
        # First, get player stats to find team info
        stats_url = f"{STATS_BASE_URL}/stats/rest/summary"
        params = {
            'category': 'player_gamelog',
            'season': str(season),
            'seasonType': '2',  # Regular season
            'playerId': player_id,
            'page': '1',
            'perPage': '100',
            'sort': 'GAME_DATE:desc',
            'includeId': 'true'
        }
        
        data = await self._make_request(stats_url, params)
        
        if not data:
            return []
        
        try:
            game_logs = []
            rows = data.get('resultSet', {}).get('rowSet', [])
            
            for row in rows:
                # Map row data to player game log
                # Note: The exact field mapping may need adjustment based on actual API response
                log = PlayerGameLog(
                    player_id=str(player_id),
                    player_name=row.get('PLAYER_NAME', 'Unknown'),
                    game_date=datetime.strptime(str(row.get('GAME_DATE')), '%Y%m%d').date(),
                    team=row.get('TEAM_ABBREVIATION', 'UNK'),
                    opponent=row.get('MATCHUP', 'UNK'),
                    points=int(row.get('PTS', 0)),
                    rebounds=int(row.get('REB', 0)),
                    assists=int(row.get('AST', 0)),
                    minutes=int(row.get('MIN', 0)),
                    field_goals_made=int(row.get('FGM', 0)),
                    field_goals_attempted=int(row.get('FGA', 0)),
                    three_points_made=int(row.get('FG3M', 0)),
                    three_points_attempted=int(row.get('FG3A', 0)),
                    free_throws_made=int(row.get('FTM', 0)),
                    free_throws_attempted=int(row.get('FTA', 0)),
                    steals=int(row.get('STL', 0)),
                    blocks=int(row.get('BLK', 0)),
                    turnovers=int(row.get('TOV', 0))
                )
                game_logs.append(log)
            
            logger.info(f"Found {len(game_logs)} game logs for player {player_id}")
            return game_logs
            
        except Exception as e:
            logger.error(f"Error processing player game logs: {str(e)}")
            return []
    
    async def get_team_standings(self) -> List[Dict[str, Any]]:
        """
        Get current season team standings
        
        Returns:
            List of team standings data
        """
        logger.info("Fetching team standings...")
        
        # Get current standings from scoreboard endpoint
        url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/scoreboard"
        data = await self._make_request(url)
        
        if not data:
            return []
        
        try:
            # Extract standings from scoreboard or use separate standings endpoint
            standings_url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/standings"
            standings_data = await self._make_request(standings_url)
            
            if standings_data:
                items = standings_data.get('items', [])
                standings = []
                
                for item in items:
                    team_data = {
                        'team': item.get('team', {}).get('displayName', 'Unknown'),
                        'abbreviation': item.get('team', {}).get('abbreviation', 'UNK'),
                        'wins': item.get('summary', {}).get('wins', 0),
                        'losses': item.get('summary', {}).get('losses', 0),
                        'win_percentage': item.get('summary', {}).get('winPct', 0.0),
                        'games_back': item.get('summary', {}).get('gamesBack', '0')
                    }
                    standings.append(team_data)
                
                logger.info(f"Found standings for {len(standings)} teams")
                return standings
            else:
                # Fallback: extract team info from scoreboard data
                events = data.get('events', [])
                teams = set()
                
                for event in events:
                    competitions = event.get('competitions', [])
                    for competition in competitions:
                        competitors = competition.get('competitors', [])
                        for competitor in competitors:
                            team = competitor.get('team', {})
                            teams.add(team.get('abbreviation', 'UNK'))
                
                logger.info(f"Extracted {len(teams)} teams from scoreboard data")
                return [{'team': team, 'wins': 0, 'losses': 0} for team in teams]
                
        except Exception as e:
            logger.error(f"Error processing team standings: {str(e)}")
            return []
    
    async def get_rosters(self) -> List[Dict[str, Any]]:
        """
        Get current team rosters
        
        Returns:
            List of team roster data
        """
        logger.info("Fetching team rosters...")
        
        url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/teams"
        data = await self._make_request(url)
        
        if not data:
            return []
        
        try:
            teams = data.get('teams', [])
            rosters = []
            
            for team in teams:
                team_id = team.get('id')
                if team_id:
                    roster_url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/teams/{team_id}/roster"
                    roster_data = await self._make_request(roster_url)
                    
                    if roster_data:
                        team_roster = {
                            'team_id': team_id,
                            'team_name': team.get('displayName', 'Unknown'),
                            'team_abbreviation': team.get('abbreviation', 'UNK'),
                            'players': []
                        }
                        
                        athletes = roster_data.get('athletes', [])
                        for athlete in athletes:
                            player_info = {
                                'player_id': athlete.get('id'),
                                'full_name': athlete.get('fullName', 'Unknown'),
                                'position': athlete.get('position', {}).get('abbreviation', 'UNK'),
                                'jersey_number': athlete.get('jersey', 'UNK')
                            }
                            team_roster['players'].append(player_info)
                        
                        rosters.append(team_roster)
                        logger.info(f"Found roster for {team_roster['team_name']}: {len(team_roster['players'])} players")
            
            return rosters
            
        except Exception as e:
            logger.error(f"Error processing team rosters: {str(e)}")
            return []
    
    async def get_injuries(self) -> List[Dict[str, Any]]:
        """
        Get current injury reports
        
        Returns:
            List of injury report data
        """
        logger.info("Fetching injury reports...")
        
        url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/injuries"
        data = await self._make_request(url)
        
        if not data:
            return []
        
        try:
            injuries = []
            
            # Check if there's a dedicated injuries endpoint
            teams = data.get('teams', [])
            for team in teams:
                team_injuries = team.get('injuries', [])
                for injury in team_injuries:
                    injury_info = {
                        'player_id': injury.get('athlete', {}).get('id'),
                        'player_name': injury.get('athlete', {}).get('displayName', 'Unknown'),
                        'team': team.get('abbreviation', 'UNK'),
                        'status': injury.get('status', 'Unknown'),
                        'reason': injury.get('description', 'No description'),
                        'expected_return': injury.get('returnDate')
                    }
                    injuries.append(injury_info)
            
            logger.info(f"Found {len(injuries)} injury reports")
            return injuries
            
        except Exception as e:
            logger.error(f"Error processing injury reports: {str(e)}")
            return []
    
    async def get_schedule(self, target_date: Optional[date] = None) -> List[GameData]:
        """
        Get games for a specific date
        
        Args:
            target_date: Date to get schedule for. If None, returns today's games.
            
        Returns:
            List of GameData objects for the specified date
        """
        if target_date is None:
            target_date = date.today()
        
        logger.info(f"Fetching schedule for {target_date}")
        
        # Format date for ESPN API (YYYYMMDD)
        date_str = target_date.strftime('%Y%m%d')
        
        url = f"{ESPN_BASE_URL}/apis/site/v2/sports/basketball/wnba/scoreboard"
        params = {'dates': date_str}
        
        data = await self._make_request(url, params)
        
        if not data:
            return []
        
        try:
            events = data.get('events', [])
            schedule = []
            
            for event in events:
                game_data = self._parse_game_data(event)
                if game_data:
                    schedule.append(game_data)
            
            logger.info(f"Found {len(schedule)} games for {target_date}")
            return schedule
            
        except Exception as e:
            logger.error(f"Error processing schedule for {target_date}: {str(e)}")
            return []


# Convenience functions for direct usage
async def get_live_games() -> List[GameData]:
    """
    Get current games in progress
    
    Returns:
        List of GameData objects for live games
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_live_games()


async def get_game_scores() -> List[GameData]:
    """
    Get live score updates for all games
    
    Returns:
        List of GameData objects for all games
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_game_scores()


async def get_player_game_logs(player_id: str, season: Optional[int] = None) -> List[PlayerGameLog]:
    """
    Get recent game logs for a player
    
    Args:
        player_id: ESPN player ID
        season: Season year (e.g., 2024). If None, uses current season.
        
    Returns:
        List of PlayerGameLog objects
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_player_game_logs(player_id, season)


async def get_team_standings() -> List[Dict[str, Any]]:
    """
    Get current season team standings
    
    Returns:
        List of team standings data
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_team_standings()


async def get_rosters() -> List[Dict[str, Any]]:
    """
    Get current team rosters
    
    Returns:
        List of team roster data
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_rosters()


async def get_injuries() -> List[Dict[str, Any]]:
    """
    Get current injury reports
    
    Returns:
        List of injury report data
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_injuries()


async def get_schedule(target_date: Optional[date] = None) -> List[GameData]:
    """
    Get games for a specific date
    
    Args:
        target_date: Date to get schedule for. If None, returns today's games.
        
    Returns:
        List of GameData objects for the specified date
    """
    async with ESPNWNBAFetcher() as fetcher:
        return await fetcher.get_schedule(target_date)


# Example usage and testing
if __name__ == "__main__":
    async def main():
        """Test the ESPN WNBA fetcher"""
        async with ESPNWNBAFetcher() as fetcher:
            # Test getting live games
            print("=== Testing Live Games ===")
            live_games = await fetcher.get_live_games()
            for game in live_games:
                print(f"{game.away_team} @ {game.home_team}: {game.away_score}-{game.home_score} ({game.status})")
            
            # Test getting schedule
            print("\n=== Testing Schedule ===")
            schedule = await fetcher.get_schedule()
            for game in schedule:
                print(f"{game.away_team} @ {game.home_team}: {game.away_score}-{game.home_score} ({game.status})")
            
            # Test team standings
            print("\n=== Testing Team Standings ===")
            standings = await fetcher.get_team_standings()
            for team in standings:
                print(f"{team['team']}: {team['wins']}-{team['losses']} ({team.get('win_percentage', 0):.3f})")
    
    # Run the test
    asyncio.run(main())
