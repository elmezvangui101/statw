# StatW FastAPI Backend - Quick Start Guide

## Prerequisites
- Python 3.10+
- PostgreSQL 14+
- Redis 5.0+

## Installation (5 minutes)

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
nano .env
```

Required settings:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_HOST`: Redis server host
- `SECRET_KEY`: JWT secret key (generate strong random string)

### 3. Initialize Database
```bash
# Run migrations to create tables
alembic upgrade head
```

### 4. Start Redis
```bash
# Start Redis server (if not already running)
redis-server
```

### 5. Run Application
```bash
# Development mode (with auto-reload)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## Access API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc
- **Health Check**: http://localhost:8000/health

## Test the API

### 1. Register a User
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "testuser",
    "password": "password123"
  }'
```

### 2. Get Access Token
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123"
  }'
```

### 3. Make Authenticated Request
```bash
# Use token from login response
TOKEN="your-access-token"

curl -X GET "http://localhost:8000/api/v1/players" \
  -H "Authorization: Bearer $TOKEN"
```

## Run Tests

```bash
# Run all tests
pytest tests/test_api_*.py -v

# Run specific test file
pytest tests/test_api_auth.py -v

# Run with coverage
pytest tests/test_api_*.py --cov=app --cov-report=html
```

## Common Issues

### Port Already in Use
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

### Database Connection Failed
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env
- Verify database exists: `psql -c "CREATE DATABASE statw;"`

### Redis Connection Failed
- Ensure Redis is running: `redis-cli ping`
- Check REDIS_HOST and REDIS_PORT in .env

## API Endpoints Quick Reference

### Public (No Auth)
- `POST /api/v1/auth/register` - Register
- `POST /api/v1/auth/login` - Login
- `GET /api/v1/players` - List players
- `GET /api/v1/teams` - List teams
- `GET /api/v1/games` - List games

### Authenticated (Free Tier)
- `GET /api/v1/players/{id}` - Player details
- `GET /api/v1/players/{id}/stats` - Player stats
- `GET /api/v1/user/favorites` - User favorites
- `GET /api/v1/fantasy/rankings` - Fantasy rankings

### Premium Tier Only
- `GET /api/v1/betting/props/{id}` - Prop performance
- `GET /api/v1/betting/trends` - Betting trends

## Next Steps

1. **Populate Database**: Run data ingestion pipeline to load WNBA data
2. **Configure CORS**: Update ALLOWED_ORIGINS in .env for frontend
3. **Set Up Monitoring**: Configure Sentry or similar for error tracking
4. **Enable SSL**: Use nginx or similar for HTTPS in production
5. **Scale**: Add more Gunicorn workers or use Kubernetes

## Support

For detailed documentation, see:
- `README_API.md` - Complete API documentation
- `FASTAPI_IMPLEMENTATION_SUMMARY.md` - Technical implementation details
- OpenAPI docs at `/api/docs` when server is running
