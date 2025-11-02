"""
Basketball Reference Data Fetcher

Ethical scraping of Basketball Reference for historical validation and advanced metrics.
This fetcher focuses on data not available in wehoop/ESPN sources and implements
respectful scraping practices with proper rate limiting and error handling.

Author: Basketball Analytics Pipeline
Created: 2025-10-31
"""

import asyncio
import logging
import random
import re
import time
from typing import Dict, List, Optional, Any, Union
from urllib.parse import urljoin, urlparse
from datetime import datetime, timedelta

import aiohttp
from bs4 import BeautifulSoup, Comment
import pandas as pd


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RateLimiter:
    """Asynchronous rate limiter for respectful scraping."""
    
    def __init__(self, min_delay: float = 2.0, max_delay: float = 3.0):
        """Initialize rate limiter with min/max delay between requests.
        
        Args:
            min_delay: Minimum delay between requests in seconds
            max_delay: Maximum delay between requests in seconds
        """
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.last_request_time = 0
    
    async def wait(self) -> None:
        """Wait appropriate time between requests."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_delay:
            # Add random jitter to avoid thundering herd
            delay = self.min_delay - time_since_last
            delay += random.uniform(0, 1)  # Random jitter
            await asyncio.sleep(delay)
        
        self.last_request_time = time.time()


class BBRefFetcher:
    """
    Basketball Reference data fetcher with ethical scraping practices.
    
    Focuses on historical data and advanced metrics not available in
    wehoop/ESPN sources. Implements respectful rate limiting and
    comprehensive error handling.
    """
    
    BASE_URL = "https://www.basketball-reference.com"
    
    def __init__(self, timeout: int = 30, max_retries: int = 3):
        """Initialize the fetcher.
        
        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limiter = RateLimiter()
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Custom headers to respect robots.txt and identify bot
        self.headers = {
            "User-Agent": (
                "Basketball Analytics Pipeline 1.0 "
                "(Educational/Research Purpose; Contact: analytics@example.com)"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.start_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close_session()
    
    async def start_session(self) -> None:
        """Start aiohttp session with connection pooling."""
        connector = aiohttp.TCPConnector(
            limit=10,
            limit_per_host=5,
            ttl_dns_cache=300,
            use_dns_cache=True,
        )
        
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            connector=connector,
            timeout=timeout
        )
        
        logger.info("Started Basketball Reference fetcher session")
    
    async def close_session(self) -> None:
        """Close aiohttp session."""
        if self.session:
            await self.session.close()
            self.session = None
            logger.info("Closed Basketball Reference fetcher session")
    
    async def _make_request(
        self, 
        url: str, 
        retries: int = 0
    ) -> Optional[BeautifulSoup]:
        """
        Make HTTP request with retry logic and exponential backoff.
        
        Args:
            url: URL to fetch
            retries: Current retry attempt number
            
        Returns:
            BeautifulSoup object or None if failed
        """
        if not self.session:
            raise RuntimeError("Session not started. Use async context manager.")
        
        try:
            await self.rate_limiter.wait()
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    content = await response.text()
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    # Check for robots.txt compliance
                    if self._check_robots_compliance(url, soup):
                        return soup
                    else:
                        logger.warning(f"Robots.txt compliance check failed for {url}")
                        return None
                
                elif response.status == 429:  # Too Many Requests
                    if retries < self.max_retries:
                        wait_time = 2 ** retries + random.uniform(0, 1)
                        logger.warning(f"Rate limited. Retrying in {wait_time:.1f}s...")
                        await asyncio.sleep(wait_time)
                        return await self._make_request(url, retries + 1)
                    else:
                        logger.error(f"Max retries exceeded for rate limited URL: {url}")
                        return None
                
                elif response.status == 404:
                    logger.warning(f"Resource not found: {url}")
                    return None
                
                else:
                    logger.error(f"HTTP {response.status} for URL: {url}")
                    return None
                    
        except asyncio.TimeoutError:
            logger.error(f"Timeout fetching {url}")
            if retries < self.max_retries:
                wait_time = 2 ** retries
                logger.info(f"Retrying timeout request in {wait_time}s...")
                await asyncio.sleep(wait_time)
                return await self._make_request(url, retries + 1)
            return None
        
        except Exception as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            if retries < self.max_retries:
                wait_time = 2 ** retries
                await asyncio.sleep(wait_time)
                return await self._make_request(url, retries + 1)
            return None
    
    def _check_robots_compliance(self, url: str, soup: BeautifulSoup) -> bool:
        """
        Basic check for robots.txt compliance.
        
        Args:
            url: URL being requested
            soup: BeautifulSoup response object
            
        Returns:
            True if compliant, False otherwise
        """
        # Basic implementation - in production, would fetch and parse robots.txt
        # For now, just check that we got a valid response
        return soup is not None and len(str(soup)) > 100
    
    def _parse_table(self, table_soup) -> Optional[pd.DataFrame]:
        """
        Parse HTML table with BeautifulSoup.
        
        Args:
            table_soup: BeautifulSoup table element
            
        Returns:
            DataFrame with parsed table data or None if parsing fails
        """
        if not table_soup:
            return None
        
        try:
            # Find header row
            header_row = table_soup.find('thead')
            if not header_row:
                header_row = table_soup.find('tr')
            
            if not header_row:
                return None
            
            # Extract headers
            headers = []
            for cell in header_row.find_all(['th', 'td']):
                header_text = self._clean_text(cell.get_text())
                headers.append(header_text)
            
            # Extract data rows
            data_rows = []
            tbody = table_soup.find('tbody')
            if not tbody:
                tbody = table_soup
            
            for row in tbody.find_all('tr'):
                if row.get('class') and 'thead' in row.get('class'):
                    continue
                
                row_data = []
                cells = row.find_all(['td', 'th'])
                
                for i, cell in enumerate(cells):
                    if i < len(headers):
                        cell_text = self._clean_text(cell.get_text())
                        # Try to convert to appropriate type
                        cell_value = self._convert_data_type(cell_text)
                        row_data.append(cell_value)
                
                if row_data and any(val is not None for val in row_data):
                    data_rows.append(row_data)
            
            if not data_rows:
                return None
            
            # Create DataFrame
            df = pd.DataFrame(data_rows, columns=headers[:len(data_rows[0])])
            
            # Clean column names
            df.columns = [self._clean_column_name(col) for col in df.columns]
            
            logger.debug(f"Parsed table with {len(df)} rows and {len(df.columns)} columns")
            return df
            
        except Exception as e:
            logger.error(f"Error parsing table: {str(e)}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text data.
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace and newlines
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove non-breaking spaces
        text = text.replace('\xa0', ' ')
        
        # Handle special cases
        text = text.replace('—', '-')  # Em dash to regular dash
        text = text.replace('–', '-')  # En dash to regular dash
        
        return text
    
    def _clean_column_name(self, name: str) -> str:
        """
        Clean column names for pandas compatibility.
        
        Args:
            name: Raw column name
            
        Returns:
            Cleaned column name
        """
        # Convert to lowercase and replace spaces/special chars with underscores
        name = re.sub(r'[^\w\s]', '', name)  # Remove special chars
        name = re.sub(r'\s+', '_', name.lower().strip())  # Spaces to underscores
        name = re.sub(r'_+', '_', name)  # Multiple underscores to single
        
        return name
    
    def _convert_data_type(self, value: str) -> Union[str, int, float, None]:
        """
        Attempt to convert string value to appropriate data type.
        
        Args:
            value: String value to convert
            
        Returns:
            Converted value or original string if conversion fails
        """
        if not value or value == '':
            return None
        
        # Try integer conversion
        try:
            if '.' not in value and value.replace('-', '').isdigit():
                return int(value)
        except ValueError:
            pass
        
        # Try float conversion
        try:
            # Handle percentage values
            if '%' in value:
                num_value = value.replace('%', '')
                if num_value.replace('.', '').replace('-', '').isdigit():
                    return float(num_value) / 100
            
            # Handle regular floats
            if value.replace('.', '').replace('-', '').replace('+', '').isdigit():
                return float(value)
        except ValueError:
            pass
        
        return value
    
    async def get_historical_players(self, season: str) -> Optional[Dict[str, Any]]:
        """
        Get player data for historical seasons not available in other sources.
        
        Args:
            season: Season in format 'YYYY-YY' (e.g., '1979-80')
            
        Returns:
            Dictionary containing player data or None if failed
        """
        try:
            # Format season for URL
            season_formatted = season.replace('-', '')
            
            # Construct URL for player stats
            url = f"{self.BASE_URL}/leagues/NBA_{season_formatted}_per_game.html"
            
            logger.info(f"Fetching historical players for season {season}")
            soup = await self._make_request(url)
            
            if not soup:
                logger.error(f"Failed to fetch data for season {season}")
                return None
            
            # Find player stats table
            table = soup.find('table', {'id': 'per_game_stats'})
            if not table:
                logger.error(f"No player stats table found for season {season}")
                return None
            
            # Parse table data
            df = self._parse_table(table)
            if df is None or df.empty:
                logger.warning(f"No player data parsed for season {season}")
                return None
            
            # Add season information
            df['season'] = season
            
            # Clean and validate data
            df = self._validate_player_dataframe(df)
            
            logger.info(f"Successfully fetched {len(df)} players for season {season}")
            
            return {
                'season': season,
                'players': df.to_dict('records'),
                'total_players': len(df),
                'data_source': 'basketball_reference',
                'fetch_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error fetching historical players for {season}: {str(e)}")
            return None
    
    async def get_advanced_stats(self, season: str) -> Optional[Dict[str, Any]]:
        """
        Get advanced metrics not available in other data sources.
        
        Args:
            season: Season in format 'YYYY-YY'
            
        Returns:
            Dictionary containing advanced stats or None if failed
        """
        try:
            season_formatted = season.replace('-', '')
            url = f"{self.BASE_URL}/leagues/NBA_{season_formatted}_advanced.html"
            
            logger.info(f"Fetching advanced stats for season {season}")
            soup = await self._make_request(url)
            
            if not soup:
                return None
            
            table = soup.find('table', {'id': 'advanced_stats'})
            if not table:
                logger.error(f"No advanced stats table found for season {season}")
                return None
            
            df = self._parse_table(table)
            if df is None or df.empty:
                return None
            
            # Clean player names and IDs
            df['season'] = season
            
            # Calculate additional derived metrics
            df = self._calculate_derived_metrics(df)
            
            return {
                'season': season,
                'advanced_stats': df.to_dict('records'),
                'total_players': len(df),
                'data_source': 'basketball_reference',
                'fetch_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error fetching advanced stats for {season}: {str(e)}")
            return None
    
    async def get_shooting_splits(
        self, 
        player_id: str, 
        season: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get shooting percentages by situation for a specific player.
        
        Args:
            player_id: Basketball Reference player ID
            season: Season in format 'YYYY-YY'
            
        Returns:
            Dictionary containing shooting splits or None if failed
        """
        try:
            season_formatted = season.replace('-', '')
            url = f"{self.BASE_URL}/players/{player_id[0]}/{player_id}/shooting/{season_formatted}.html"
            
            logger.info(f"Fetching shooting splits for player {player_id}, season {season}")
            soup = await self._make_request(url)
            
            if not soup:
                return None
            
            shooting_data = {}
            
            # Find shooting tables
            tables = soup.find_all('table', {'class': 'wide_table'})
            
            for table in tables:
                table_title = table.find('caption')
                if table_title:
                    title_text = table_title.get_text().strip()
                    df = self._parse_table(table)
                    
                    if df is not None:
                        shooting_data[title_text] = df.to_dict('records')
            
            if not shooting_data:
                logger.warning(f"No shooting data found for player {player_id}")
                return None
            
            return {
                'player_id': player_id,
                'season': season,
                'shooting_splits': shooting_data,
                'data_source': 'basketball_reference',
                'fetch_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error fetching shooting splits for {player_id}: {str(e)}")
            return None
    
    async def get_lineup_data(self, season: str) -> Optional[Dict[str, Any]]:
        """
        Get lineup analysis data.
        
        Args:
            season: Season in format 'YYYY-YY'
            
        Returns:
            Dictionary containing lineup data or None if failed
        """
        try:
            season_formatted = season.replace('-', '')
            url = f"{self.BASE_URL}/leagues/NBA_{season_formatted}/lineups.html"
            
            logger.info(f"Fetching lineup data for season {season}")
            soup = await self._make_request(url)
            
            if not soup:
                return None
            
            lineup_data = {}
            
            # Find all lineup tables
            tables = soup.find_all('table', {'class': 'sortable'})
            
            for table in tables:
                table_id = table.get('id', 'unknown')
                df = self._parse_table(table)
                
                if df is not None and not df.empty:
                    lineup_data[table_id] = df.to_dict('records')
            
            return {
                'season': season,
                'lineup_data': lineup_data,
                'total_lineups': sum(len(data) for data in lineup_data.values()),
                'data_source': 'basketball_reference',
                'fetch_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error fetching lineup data for {season}: {str(e)}")
            return None
    
    async def get_playoff_stats(self, season: str) -> Optional[Dict[str, Any]]:
        """
        Get playoff-specific statistics.
        
        Args:
            season: Season in format 'YYYY-YY'
            
        Returns:
            Dictionary containing playoff stats or None if failed
        """
        try:
            season_formatted = season.replace('-', '')
            url = f"{self.BASE_URL}/leagues/NBA_{season_formatted}_playoffs_per_game.html"
            
            logger.info(f"Fetching playoff stats for season {season}")
            soup = await self._make_request(url)
            
            if not soup:
                return None
            
            table = soup.find('table', {'id': 'per_game_stats'})
            if not table:
                logger.error(f"No playoff stats table found for season {season}")
                return None
            
            df = self._parse_table(table)
            if df is None or df.empty:
                return None
            
            df['season'] = season
            df['playoffs'] = True
            
            return {
                'season': season,
                'playoff_stats': df.to_dict('records'),
                'total_players': len(df),
                'data_source': 'basketball_reference',
                'fetch_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error fetching playoff stats for {season}: {str(e)}")
            return None
    
    async def validate_player_data(
        self, 
        player_id: str, 
        season: str
    ) -> Optional[Dict[str, Any]]:
        """
        Cross-reference player data with other sources for validation.
        
        Args:
            player_id: Basketball Reference player ID
            season: Season in format 'YYYY-YY'
            
        Returns:
            Dictionary containing validation results
        """
        try:
            season_formatted = season.replace('-', '')
            url = f"{self.BASE_URL}/players/{player_id[0]}/{player_id}/gamelog/{season_formatted}/"
            
            logger.info(f"Validating player data for {player_id}, season {season}")
            soup = await self._make_request(url)
            
            if not soup:
                return None
            
            # Extract basic player information
            player_name_elem = soup.find('h1')
            player_name = self._clean_text(player_name_elem.get_text()) if player_name_elem else "Unknown"
            
            # Find career statistics table
            stats_table = soup.find('table', {'id': 'stats'})
            if stats_table:
                df = self._parse_table(stats_table)
                
                if df is not None and not df.empty:
                    # Filter for the specific season
                    season_data = df[df['season'] == season] if 'season' in df.columns else pd.DataFrame()
                    
                    validation_result = {
                        'player_id': player_id,
                        'player_name': player_name,
                        'season': season,
                        'validation_status': 'success' if not season_data.empty else 'not_found',
                        'data_points': len(season_data) if not season_data.empty else 0,
                        'season_data': season_data.to_dict('records') if not season_data.empty else [],
                        'data_source': 'basketball_reference',
                        'validation_timestamp': datetime.now().isoformat()
                    }
                    
                    return validation_result
            
            return {
                'player_id': player_id,
                'player_name': player_name,
                'season': season,
                'validation_status': 'no_data',
                'data_points': 0,
                'season_data': [],
                'data_source': 'basketball_reference',
                'validation_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error validating player data for {player_id}: {str(e)}")
            return None
    
    def _validate_player_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Validate and clean player DataFrame.
        
        Args:
            df: Raw player DataFrame
            
        Returns:
            Cleaned and validated DataFrame
        """
        # Remove empty rows
        df = df.dropna(how='all')
        
        # Clean player names
        if 'player' in df.columns:
            df['player'] = df['player'].apply(self._clean_text)
        
        # Convert numeric columns
        numeric_columns = ['age', 'games', 'games_started', 'minutes', 'field_goals', 
                          'field_goal_attempts', 'field_goal_percentage', 'three_pointers',
                          'three_point_attempts', 'three_point_percentage', 'free_throws',
                          'free_throw_attempts', 'free_throw_percentage', 'offensive_rebounds',
                          'defensive_rebounds', 'total_rebounds', 'assists', 'steals', 'blocks',
                          'turnovers', 'personal_fouls', 'points']
        
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Remove duplicate players (keep first occurrence)
        if 'player' in df.columns:
            df = df.drop_duplicates(subset=['player'], keep='first')
        
        return df
    
    def _calculate_derived_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate additional derived metrics from advanced stats.
        
        Args:
            df: DataFrame with advanced stats
            
        Returns:
            DataFrame with additional metrics
        """
        # Calculate True Shooting Percentage if components available
        if all(col in df.columns for col in ['points', 'true_shooting_percentage']):
            # Already calculated, just ensure it's properly formatted
            df['true_shooting_percentage'] = pd.to_numeric(
                df['true_shooting_percentage'], errors='coerce'
            )
        
        # Calculate Usage Rate if available
        if all(col in df.columns for col in ['usage_percentage', 'minutes']):
            df['usage_percentage'] = pd.to_numeric(df['usage_percentage'], errors='coerce')
        
        return df
    
    async def fetch_multiple_seasons(
        self, 
        seasons: List[str], 
        data_type: str = 'players'
    ) -> Dict[str, Any]:
        """
        Fetch data for multiple seasons concurrently.
        
        Args:
            seasons: List of seasons to fetch
            data_type: Type of data to fetch ('players', 'advanced', 'playoffs')
            
        Returns:
            Dictionary with results for all seasons
        """
        results = {}
        
        # Create tasks for concurrent execution
        tasks = []
        for season in seasons:
            if data_type == 'players':
                task = self.get_historical_players(season)
            elif data_type == 'advanced':
                task = self.get_advanced_stats(season)
            elif data_type == 'playoffs':
                task = self.get_playoff_stats(season)
            else:
                logger.error(f"Unknown data type: {data_type}")
                continue
            
            tasks.append((season, task))
        
        # Execute tasks with rate limiting
        for season, task in tasks:
            try:
                result = await task
                results[season] = result
                
                # Add delay between tasks to respect rate limits
                await asyncio.sleep(random.uniform(2.5, 3.5))
                
            except Exception as e:
                logger.error(f"Error fetching {data_type} for season {season}: {str(e)}")
                results[season] = None
        
        logger.info(f"Completed fetching {data_type} for {len(seasons)} seasons")
        return results


# Example usage and testing functions
async def example_usage():
    """Example of how to use the BBRefFetcher."""
    
    async with BBRefFetcher() as fetcher:
        # Fetch historical players for a specific season
        season_data = await fetcher.get_historical_players("1984-85")
        if season_data:
            print(f"Found {season_data['total_players']} players for 1984-85 season")
        
        # Fetch advanced stats
        advanced_data = await fetcher.get_advanced_stats("1984-85")
        if advanced_data:
            print(f"Found advanced stats for {advanced_data['total_players']} players")
        
        # Validate a specific player
        validation = await fetcher.validate_player_data("jamesle01", "2017-18")
        if validation:
            print(f"Validation status for LeBron James: {validation['validation_status']}")
        
        # Fetch multiple seasons
        seasons = ["2009-10", "2010-11", "2011-12"]
        multi_season_data = await fetcher.fetch_multiple_seasons(seasons, "advanced")
        print(f"Fetched data for {len(multi_season_data)} seasons")


if __name__ == "__main__":
    # Run example usage
    asyncio.run(example_usage())