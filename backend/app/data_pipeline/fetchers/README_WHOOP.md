# WehoopFetcher - WNBA Data Fetcher

A comprehensive async data fetching module for WNBA historical data using the SportsDataverse wehoop library.

## Features

- **Async/Await Support**: Fully compatible with FastAPI and async Python frameworks
- **Comprehensive Error Handling**: Robust error handling with retry logic and exponential backoff
- **Data Validation**: Uses Pydantic models for data validation and type safety
- **Rate Limiting**: Built-in rate limiting for respectful API usage
- **Logging**: Detailed logging for monitoring and debugging
- **Rich Data Models**: Type-safe models for Teams, Players, Games, Play-by-Play, Box Scores, Shot Charts, and Seasons

## Installation

Add to requirements.txt:

```bash
wehoop>=3.0.0,<4.0.0
sportsdataverse>=7.3.0,<8.0.0
```

## Quick Start

### Basic Usage

```python
from app.data_pipeline.fetchers.wehoop_fetcher import WehoopFetcher
import asyncio

async def main():
    # Create fetcher instance
    async with WehoopFetcher() as fetcher:
        # Get all teams
        teams = await fetcher.get_teams()
        print(f"Found {len(teams)} teams")
        
        # Get players for a season
        players = await fetcher.get_players(season="2023")
        print(f"Found {len(players)} players")
        
        # Get games for a season
        games = await fetcher.get_games(season="2023")
        print(f"Found {len(games)} games")

asyncio.run(main())
```

### Custom Configuration

```python
from app.data_pipeline.fetchers.wehoop_fetcher import WehoopFetcher, WehoopConfig

# Create custom config
config = WehoopConfig(
    max_retries=5,
    retry_delay=2.0,
    rate_limit_delay=1.0,
    timeout=60,
    max_concurrent_requests=10
)

# Use custom config
async with WehoopFetcher(config=config) as fetcher:
    teams = await fetcher.get_teams()
```

## API Reference

### Classes

#### WehoopFetcher

Main class for fetching WNBA data.

**Methods:**

- `get_teams() -> List[Team]` - Fetch all WNBA teams
- `get_players(season: str) -> List[Player]` - Get players for a season
- `get_games(season: str) -> List[Game]` - Get games for a season
- `get_play_by_play(game_id: int) -> List[PlayByPlay]` - Get play-by-play data
- `get_box_scores(game_id: int) -> List[BoxScore]` - Get box score data
- `get_shot_charts(game_id: int) -> List[ShotChart]` - Get shot location data
- `get_seasons() -> List[Season]` - Get available seasons (2002-2024)
- `get_team_roster(team_id: int, season: str) -> List[Player]` - Get team roster

#### WehoopConfig

Configuration class for the fetcher.

**Fields:**
- `max_retries: int` - Maximum retry attempts (default: 3)
- `retry_delay: float` - Initial retry delay in seconds (default: 1.0)
- `rate_limit_delay: float` - Delay between requests in seconds (default: 0.5)
- `timeout: int` - Request timeout in seconds (default: 30)
- `max_concurrent_requests: int` - Maximum concurrent requests (default: 5)

#### Data Models

- `Team` - WNBA team information
- `Player` - Player details with team affiliation
- `Game` - Game metadata and scores
- `PlayByPlay` - Individual game events
- `BoxScore` - Player statistics
- `ShotChart` - Shot location data with x/y coordinates
- `Season` - Season metadata

### Examples

#### Fetch All Teams

```python
async with WehoopFetcher() as fetcher:
    teams = await fetcher.get_teams()
    
    for team in teams:
        print(f"{team.city} {team.team_nickname}")
        print(f"  ID: {team.team_id}")
        print(f"  Conference: {team.conference}")
        print(f"  Division: {team.division}")
```

#### Get Players by Season

```python
async with WehoopFetcher() as fetcher:
    # Get all players from 2023 season
    players = await fetcher.get_players("2023")
    
    # Filter by team
    for player in players:
        if player.team_name == "Las Vegas Aces":
            print(f"{player.full_name} - {player.position}")
```

#### Get Games and Detailed Stats

```python
async with WehoopFetcher() as fetcher:
    # Get games for 2023
    games = await fetcher.get_games("2023")
    
    for game in games[:5]:  # First 5 games
        print(f"\nGame {game.game_id}: {game.game_date}")
        
        # Get play-by-play
        plays = await fetcher.get_play_by_play(game.game_id)
        print(f"  Play-by-play events: {len(plays)}")
        
        # Get box scores
        box_scores = await fetcher.get_box_scores(game.game_id)
        print(f"  Box score records: {len(box_scores)}")
        
        # Get shot charts
        shots = await fetcher.get_shot_charts(game.game_id)
        print(f"  Shot attempts: {len(shots)}")
```

#### Analyze Shot Charts

```python
async with WehoopFetcher() as fetcher:
    games = await fetcher.get_games("2023")
    if games:
        shots = await fetcher.get_shot_charts(games[0].game_id)
        
        # Analyze shot locations
        for shot in shots[:10]:
            print(f"{shot.player_name}: {shot.shot_result}")
            print(f"  Location: ({shot.x_coordinate}, {shot.y_coordinate})")
            print(f"  Shot Type: {shot.shot_type}")
            print(f"  Area: {shot.area}")
```

#### Get Team Roster

```python
async with WehoopFetcher() as fetcher:
    teams = await fetcher.get_teams()
    
    # Get roster for first team
    if teams:
        roster = await fetcher.get_team_roster(
            team_id=teams[0].team_id,
            season="2023"
        )
        
        print(f"\n{teams[0].team_name} Roster:")
        for player in roster:
            print(f"  {player.full_name} - {player.position}")
```

## Error Handling

The fetcher includes comprehensive error handling:

```python
try:
    teams = await fetcher.get_teams()
except ValueError as e:
    print(f"Invalid input: {e}")
except Exception as e:
    print(f"Failed to fetch data: {e}")
```

### Common Errors

- `ValueError` - Invalid input parameters (e.g., bad season format)
- `aiohttp.ClientError` - Network-related errors
- `ValidationError` - Data validation failures
- Various exceptions from sportsdataverse library

## Rate Limiting

The fetcher includes built-in rate limiting:

- Configurable delay between requests
- Configurable maximum concurrent requests
- Automatic backoff on rate limit responses

Example configuration:

```python
config = WehoopConfig(
    rate_limit_delay=1.0,  # Wait 1 second between requests
    max_concurrent_requests=3  # Max 3 simultaneous requests
)
```

## Logging

Enable detailed logging:

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('app.data_pipeline.fetchers.wehoop_fetcher')
```

Log levels:
- `DEBUG` - Detailed request/response information
- `INFO` - Successful operations
- `WARNING` - Retries and warnings
- `ERROR` - Failed operations

## Performance Considerations

### Async Usage

Always use async context manager:

```python
async with WehoopFetcher() as fetcher:  # ✓ Correct
    teams = await fetcher.get_teams()

# Don't do this:
# fetcher = WehoopFetcher()  # ✗ Wrong
# teams = await fetcher.get_teams()
```

### Batch Operations

For multiple operations, reuse the same fetcher instance:

```python
async with WehoopFetcher() as fetcher:
    # Good: Reuse instance
    for season in ["2020", "2021", "2022", "2023"]:
        games = await fetcher.get_games(season)
```

### Caching

Consider caching frequently accessed data:

```python
import redis

async def get_cached_teams(redis_client):
    # Try cache first
    cached = await redis_client.get("wnba_teams")
    if cached:
        return json.loads(cached)
    
    # Fetch from API if not cached
    async with WehoopFetcher() as fetcher:
        teams = await fetcher.get_teams()
        await redis_client.set("wnba_teams", json.dumps([t.dict() for t in teams]))
        return teams
```

## Data Validation

All data is validated using Pydantic models:

```python
# If data doesn't match expected schema, ValidationError is raised
try:
    teams = await fetcher.get_teams()
except ValidationError as e:
    print(f"Data validation failed: {e}")
```

## Testing

Run the test file:

```bash
cd /workspace/backend/app/data_pipeline/fetchers/
python test_wehoop.py
```

This will test all major functionality:
- Fetching teams
- Fetching seasons
- Fetching games
- Fetching players
- Fetching detailed game data
- Fetching team rosters

## Dependencies

Core dependencies:
- `sportsdataverse` - Sports data API client
- `aiohttp` - Async HTTP client
- `pydantic` - Data validation and serialization
- `asyncio` - Async support (built-in)

## License

This module is part of the StatW project.

## Troubleshooting

### Common Issues

1. **Connection Timeout**
   - Increase timeout in config
   - Check network connectivity

2. **Rate Limiting**
   - Increase `rate_limit_delay` in config
   - Reduce `max_concurrent_requests`

3. **Data Validation Errors**
   - Check if API response format changed
   - Contact SportsDataverse support

4. **Memory Issues with Large Datasets**
   - Process data in batches
   - Implement pagination if supported

### Getting Help

- Check logs for detailed error messages
- Review SportsDataverse documentation
- Verify network connectivity
- Test with smaller datasets first
