# StatW FastAPI Backend

Comprehensive REST API for WNBA statistics platform built with FastAPI, PostgreSQL, Redis, and SQLAlchemy.

## Features

- 50+ API endpoints across 8 resource groups
- JWT authentication with Free/Premium/Admin tiers
- Redis caching layer with intelligent TTL
- Rate limiting (100 req/min free, 1000 req/min premium)
- Full type safety with Pydantic schemas
- Optimized SQLAlchemy ORM queries
- Comprehensive pytest test suite
- OpenAPI/Swagger documentation

## Tech Stack

- **Framework**: FastAPI 0.104+
- **Database**: PostgreSQL with asyncpg
- **ORM**: SQLAlchemy 2.0+ (async)
- **Caching**: Redis 5.0+
- **Authentication**: JWT (python-jose)
- **Testing**: pytest with pytest-asyncio
- **Data Processing**: pandas, numpy
- **Sports Data**: wehoop, sportsdataverse

## Installation

### Prerequisites

- Python 3.10+
- PostgreSQL 14+
- Redis 5.0+

### Setup

1. Install dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Run database migrations:
```bash
alembic upgrade head
```

4. Start Redis:
```bash
redis-server
```

5. Run the application:
```bash
# Development
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## API Documentation

Once running, access interactive API documentation:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc
- **OpenAPI JSON**: http://localhost:8000/api/openapi.json

## API Endpoints

### Authentication (Public)
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login with credentials
- `POST /api/v1/auth/refresh` - Refresh access token

### Players (8 endpoints)
- `GET /api/v1/players` - List all players with filters
- `GET /api/v1/players/{id}` - Get player profile
- `GET /api/v1/players/{id}/stats` - Season stats
- `GET /api/v1/players/{id}/game-log` - Game-by-game log
- `GET /api/v1/players/{id}/shot-chart` - Shot chart data
- `GET /api/v1/players/{id}/trends` - Recent performance trends
- `GET /api/v1/players/{id}/splits` - Home/away splits
- `GET /api/v1/players/compare` - Compare multiple players

### Teams (4 endpoints)
- `GET /api/v1/teams` - List all teams
- `GET /api/v1/teams/{id}` - Get team details
- `GET /api/v1/teams/{id}/roster` - Team roster
- `GET /api/v1/teams/{id}/stats` - Team statistics

### Games (3 endpoints)
- `GET /api/v1/games` - Game schedule/results
- `GET /api/v1/games/{id}` - Game details with box score
- `GET /api/v1/games/live` - Live games

### Statistics (4 endpoints)
- `GET /api/v1/stats/leaders` - Stat leaderboards
- `GET /api/v1/stats/advanced` - Advanced metrics (TS%, PER, BPM)
- `GET /api/v1/stats/potential-assists` - Potential assists leaders
- `GET /api/v1/stats/play-types` - Play type efficiency

### User (6 endpoints - Authenticated)
- `GET /api/v1/user/favorites` - User's favorite players
- `POST /api/v1/user/favorites/{id}` - Add favorite
- `DELETE /api/v1/user/favorites/{id}` - Remove favorite
- `GET /api/v1/user/comparison-history` - Past comparisons
- `POST /api/v1/user/comparison-history` - Save comparison
- `GET /api/v1/user/alerts` - Custom alerts
- `POST /api/v1/user/alerts` - Create alert

### Fantasy (4 endpoints)
- `GET /api/v1/fantasy/rankings` - Fantasy rankings
- `GET /api/v1/fantasy/projections/{id}` - Player projections
- `GET /api/v1/fantasy/matchups` - Matchup analysis
- `POST /api/v1/fantasy/trade-analyzer` - Trade analyzer

### Betting (3 endpoints - Premium)
- `GET /api/v1/betting/props/{id}` - Prop performance
- `GET /api/v1/betting/matchup-stats` - Head-to-head stats
- `GET /api/v1/betting/trends` - Hot/cold streaks

### Search (1 endpoint)
- `GET /api/v1/search` - Unified search

## Testing

### Run All Tests
```bash
cd backend
pytest tests/test_api_*.py -v
```

### Run Specific Test Suite
```bash
# Authentication tests
pytest tests/test_api_auth.py -v

# Player endpoints tests
pytest tests/test_api_players.py -v

# Coverage report
pytest tests/test_api_*.py --cov=app --cov-report=html
```

### Test Database Setup
Tests use a separate test database `statw_test`. Configure in `conftest_api.py`.

## Architecture

```
backend/
├── app/
│   ├── api/
│   │   └── v1/              # API endpoints
│   │       ├── auth.py
│   │       ├── players.py
│   │       ├── teams.py
│   │       ├── games.py
│   │       ├── stats.py
│   │       ├── user.py
│   │       ├── fantasy.py
│   │       ├── betting.py
│   │       └── search.py
│   ├── core/                # Core functionality
│   │   ├── config.py        # Settings
│   │   ├── database.py      # DB connection
│   │   ├── redis.py         # Cache layer
│   │   ├── security.py      # Auth utilities
│   │   ├── auth.py          # Auth dependencies
│   │   └── middleware.py    # Rate limiting
│   ├── models/              # Data models
│   │   └── database.py      # SQLAlchemy models
│   ├── schemas/             # Pydantic schemas
│   │   ├── user.py
│   │   ├── player.py
│   │   ├── team.py
│   │   ├── game.py
│   │   ├── stats.py
│   │   └── fantasy.py
│   ├── services/            # Business logic
│   │   ├── user_service.py
│   │   ├── player_service.py
│   │   ├── team_service.py
│   │   ├── game_service.py
│   │   ├── stats_service.py
│   │   └── fantasy_service.py
│   └── main.py              # Application entry
└── tests/                   # Test suite
    ├── conftest_api.py      # Test fixtures
    ├── test_api_auth.py
    ├── test_api_players.py
    ├── test_api_teams.py
    ├── test_api_games.py
    ├── test_api_stats.py
    ├── test_api_user.py
    ├── test_api_fantasy.py
    ├── test_api_betting.py
    └── test_api_search.py
```

## Authentication Tiers

### Free Tier
- Rate limit: 100 requests/minute
- Access to: players, teams, games, basic stats
- Limited leaderboards (top 5 only)

### Premium Tier
- Rate limit: 1000 requests/minute
- All free tier features
- Fantasy tools and projections
- Betting analytics and prop performance
- Advanced matchup analysis

### Admin Tier
- Rate limit: 10000 requests/minute
- All premium features
- Admin endpoints for data management

## Caching Strategy

- **Players**: 1 hour TTL
- **Teams**: 1 hour TTL
- **Games**: 5 minutes TTL
- **Stats**: 30 minutes TTL
- **Live Data**: 1 minute TTL

## Error Handling

API returns consistent error responses:

```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE"
}
```

Common status codes:
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `429` - Rate Limit Exceeded
- `500` - Internal Server Error

## Performance

- Optimized database queries with proper indexing
- N+1 query prevention with SQLAlchemy joinedload
- Redis caching for frequently accessed data
- Connection pooling for database efficiency
- Async/await for non-blocking I/O

## Development

### Code Quality
```bash
# Format code
black app tests

# Sort imports
isort app tests

# Lint
flake8 app tests
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Production Deployment

### Environment Variables
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_HOST` - Redis host
- `REDIS_PORT` - Redis port
- `SECRET_KEY` - JWT secret key
- `ENVIRONMENT` - production/development

### Docker Deployment
```bash
docker-compose up -d
```

## License

MIT License
