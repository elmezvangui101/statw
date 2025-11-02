# StatW API Endpoints Reference

## Base URL
`http://localhost:8000/api/v1`

## Authentication Endpoints (Public)

### Register New User
```
POST /auth/register
Body: {
  "email": "user@example.com",
  "username": "username",
  "password": "password123"
}
Response: { "access_token", "refresh_token", "token_type", "expires_in" }
```

### Login
```
POST /auth/login
Body: {
  "email": "user@example.com",
  "password": "password123"
}
Response: { "access_token", "refresh_token", "token_type", "expires_in" }
```

### Refresh Token
```
POST /auth/refresh
Body: { "refresh_token": "..." }
Response: { "access_token", "refresh_token", "token_type", "expires_in" }
```

## Player Endpoints (8)

### 1. List Players
```
GET /players
Query Params:
  - team_id: Filter by team
  - position: Filter by position (G, F, C, PG, SG, SF, PF)
  - is_active: Filter active players
  - is_rookie: Filter rookies
  - search: Search by name
  - page: Page number (default: 1)
  - page_size: Items per page (default: 20)
```

### 2. Get Player Profile
```
GET /players/{player_id}
Query Params:
  - season: Season for stats (optional)
Response: Full player profile with season and career stats
```

### 3. Get Player Stats
```
GET /players/{player_id}/stats
Query Params:
  - season: Season year (optional)
Response: Aggregated season statistics
```

### 4. Get Player Game Log
```
GET /players/{player_id}/game-log
Query Params:
  - season: Season year (optional)
  - limit: Number of games (default: 20)
Response: Game-by-game performance
```

### 5. Get Player Shot Chart
```
GET /players/{player_id}/shot-chart
Query Params:
  - season: Season year (optional)
  - zone: Filter by shot zone (optional)
  - game_id: Filter by specific game (optional)
Response: Shot location data with zone aggregates
```

### 6. Get Player Trends
```
GET /players/{player_id}/trends
Query Params:
  - games: Number of recent games (default: 10)
Response: Recent performance trends with indicators
```

### 7. Get Player Splits
```
GET /players/{player_id}/splits
Query Params:
  - season: Season year (required)
Response: Stats split by home/away, opponent, month
```

### 8. Compare Players
```
GET /players/compare
Query Params:
  - player_ids: Comma-separated IDs (2-6 players)
  - season: Season year (required)
Response: Side-by-side player comparison
```

## Team Endpoints (4)

### 1. List Teams
```
GET /teams
Query Params:
  - is_active: Filter active teams
Response: All WNBA teams
```

### 2. Get Team Details
```
GET /teams/{team_id}
Response: Team information
```

### 3. Get Team Roster
```
GET /teams/{team_id}/roster
Query Params:
  - season: Season for player stats (optional)
Response: Current roster with stats
```

### 4. Get Team Stats
```
GET /teams/{team_id}/stats
Query Params:
  - season: Season year (required)
Response: Team aggregate statistics
```

## Game Endpoints (3)

### 1. List Games
```
GET /games
Query Params:
  - team_id: Filter by team
  - season: Filter by season
  - game_type: Filter by type (regular, playoff, preseason)
  - status: Filter by status (scheduled, in_progress, completed)
  - date_from: Filter from date
  - date_to: Filter to date
  - page: Page number
  - page_size: Items per page
```

### 2. Get Game Details
```
GET /games/{game_id}
Response: Game details with box score and play-by-play
```

### 3. Get Live Games
```
GET /games/live
Response: Currently in-progress games with real-time stats
```

## Statistics Endpoints (4)

### 1. Get Stat Leaders
```
GET /stats/leaders
Query Params:
  - stat_type: points, rebounds, assists, steals, blocks
  - season: Season year (required)
  - limit: Number of leaders (default: 10)
Response: Top performers in selected category
```

### 2. Get Advanced Metrics Leaders
```
GET /stats/advanced
Query Params:
  - season: Season year (required)
  - limit: Number of leaders (default: 10)
Response: Leaders in TS%, PER, BPM, usage rate
```

### 3. Get Potential Assists Leaders (UNIQUE)
```
GET /stats/potential-assists
Query Params:
  - season: Season year (required)
  - limit: Number of leaders (default: 10)
Response: Leaders in potential assists and hockey assists
```

### 4. Get Play Type Efficiency (UNIQUE)
```
GET /stats/play-types
Query Params:
  - play_type: isolation, pick_and_roll, post_up, spot_up, transition
  - season: Season year (required)
  - limit: Number of leaders (default: 10)
Response: Efficiency leaders by play type
```

## User Endpoints (6) - Requires Authentication

### 1. Get Favorites
```
GET /user/favorites
Headers: { "Authorization": "Bearer <token>" }
Response: User's favorite players
```

### 2. Add Favorite
```
POST /user/favorites/{player_id}
Headers: { "Authorization": "Bearer <token>" }
Response: Success message
```

### 3. Remove Favorite
```
DELETE /user/favorites/{player_id}
Headers: { "Authorization": "Bearer <token>" }
Response: Success message
```

### 4. Get Comparison History
```
GET /user/comparison-history
Headers: { "Authorization": "Bearer <token>" }
Response: Past player comparisons
```

### 5. Save Comparison
```
POST /user/comparison-history
Headers: { "Authorization": "Bearer <token>" }
Query Params:
  - player_ids: List of player IDs
  - comparison_type: Type of comparison
Response: Success message
```

### 6. Get Alerts
```
GET /user/alerts
Headers: { "Authorization": "Bearer <token>" }
Response: User's custom stat alerts
```

### 7. Create Alert
```
POST /user/alerts
Headers: { "Authorization": "Bearer <token>" }
Query Params:
  - player_id: Player ID
  - alert_type: Type of alert
  - stat_type: Stat to monitor
  - threshold_value: Alert threshold
Response: Success message
```

## Fantasy Endpoints (4)

### 1. Get Fantasy Rankings
```
GET /fantasy/rankings
Query Params:
  - season: Season year (required)
  - scoring_format: standard, points, categories
  - limit: Number of rankings (default: 50)
Response: Fantasy basketball rankings
```

### 2. Get Player Projections
```
GET /fantasy/projections/{player_id}
Query Params:
  - season: Season year (required)
Response: Rest-of-season projections
```

### 3. Get Matchup Analysis
```
GET /fantasy/matchups
Query Params:
  - date_from: Start date
  - date_to: End date
Response: Upcoming game matchup analysis
```

### 4. Analyze Trade
```
POST /fantasy/trade-analyzer
Headers: { "Authorization": "Bearer <token>" }
Body: {
  "team_a_players": [1, 2],
  "team_b_players": [3, 4],
  "scoring_format": "standard"
}
Response: Trade value analysis with winner
```

## Betting Endpoints (3) - Requires Premium Subscription

### 1. Get Prop Performance
```
GET /betting/props/{player_id}
Headers: { "Authorization": "Bearer <premium-token>" }
Query Params:
  - season: Season year (required)
  - stat_type: points, rebounds, assists
  - line: Prop line value
Response: Historical over/under performance
```

### 2. Get Matchup Stats
```
GET /betting/matchup-stats
Headers: { "Authorization": "Bearer <premium-token>" }
Query Params:
  - game_id: Upcoming game ID
Response: Head-to-head stats for betting
```

### 3. Get Betting Trends
```
GET /betting/trends
Headers: { "Authorization": "Bearer <premium-token>" }
Query Params:
  - season: Season year (required)
Response: Hot/cold streaks for betting context
```

## Search Endpoint (1)

### Unified Search
```
GET /search
Query Params:
  - q: Search query (min 2 characters)
Response: Players and teams matching query
```

## Response Format

### Success Response
```json
{
  "data": [...],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5,
  "has_next": true,
  "has_previous": false
}
```

### Error Response
```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE"
}
```

## HTTP Status Codes
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found
- `422` - Validation Error
- `429` - Rate Limit Exceeded
- `500` - Internal Server Error

## Rate Limits
- Free tier: 100 requests/minute
- Premium tier: 1000 requests/minute
- Admin tier: 10000 requests/minute

Rate limit info in response headers:
- `X-RateLimit-Limit`: Maximum requests allowed
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Reset timestamp
