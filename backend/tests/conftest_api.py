"""Test configuration and fixtures."""
import pytest
import asyncio
from typing import AsyncGenerator, Generator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from httpx import AsyncClient

from app.main import app
from app.core.database import Base, get_db
from app.core.redis import redis_client
from app.core.security import create_access_token
from app.models.database import User, Team, Player, Game, PlayerStats


# Test database URL
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/statw_test"


# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=NullPool,
)

TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client."""
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user."""
    from app.core.security import hash_password
    
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash=hash_password("testpassword123"),
        subscription_tier="free",
        is_active=True
    )
    
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    
    return user


@pytest.fixture
async def premium_user(db_session: AsyncSession) -> User:
    """Create a premium test user."""
    from app.core.security import hash_password
    
    user = User(
        email="premium@example.com",
        username="premiumuser",
        password_hash=hash_password("testpassword123"),
        subscription_tier="premium",
        is_active=True
    )
    
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    
    return user


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    """Create an admin test user."""
    from app.core.security import hash_password
    
    user = User(
        email="admin@example.com",
        username="adminuser",
        password_hash=hash_password("testpassword123"),
        subscription_tier="admin",
        is_active=True
    )
    
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    
    return user


@pytest.fixture
def auth_headers(test_user: User) -> dict:
    """Get authentication headers for test user."""
    token = create_access_token(data={"sub": str(test_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def premium_auth_headers(premium_user: User) -> dict:
    """Get authentication headers for premium user."""
    token = create_access_token(data={"sub": str(premium_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_team(db_session: AsyncSession) -> Team:
    """Create a test team."""
    team = Team(
        name="Test Storm",
        city="Seattle",
        abbreviation="SEA",
        conference="Western",
        division="Western",
        is_active=True
    )
    
    db_session.add(team)
    await db_session.flush()
    await db_session.refresh(team)
    
    return team


@pytest.fixture
async def test_player(db_session: AsyncSession, test_team: Team) -> Player:
    """Create a test player."""
    from datetime import date
    
    player = Player(
        name="Test Player",
        team_id=test_team.id,
        position="G",
        jersey_number=10,
        height_inches=72,
        weight_lbs=150,
        birth_date=date(1995, 1, 1),
        is_active=True
    )
    
    db_session.add(player)
    await db_session.flush()
    await db_session.refresh(player)
    
    return player


@pytest.fixture
async def test_game(db_session: AsyncSession, test_team: Team) -> Game:
    """Create a test game."""
    from datetime import datetime
    
    # Create another team for the game
    away_team = Team(
        name="Test Aces",
        city="Las Vegas",
        abbreviation="LV",
        conference="Western",
        division="Western",
        is_active=True
    )
    db_session.add(away_team)
    await db_session.flush()
    
    game = Game(
        home_team_id=test_team.id,
        away_team_id=away_team.id,
        game_date=datetime(2025, 6, 1, 19, 0),
        season=2025,
        game_type="regular",
        status="completed",
        home_score=85,
        away_score=78
    )
    
    db_session.add(game)
    await db_session.flush()
    await db_session.refresh(game)
    
    return game


@pytest.fixture
async def test_player_stats(
    db_session: AsyncSession,
    test_player: Player,
    test_game: Game
) -> PlayerStats:
    """Create test player stats."""
    from datetime import date
    from decimal import Decimal
    
    stats = PlayerStats(
        player_id=test_player.id,
        game_id=test_game.id,
        season=2025,
        game_date=date(2025, 6, 1),
        minutes_played=Decimal("32.5"),
        points=25,
        rebounds=8,
        assists=6,
        steals=2,
        blocks=1,
        turnovers=3,
        field_goals_made=10,
        field_goals_attempted=20,
        three_pointers_made=3,
        three_pointers_attempted=8,
        free_throws_made=2,
        free_throws_attempted=2
    )
    
    db_session.add(stats)
    await db_session.flush()
    await db_session.refresh(stats)
    
    return stats
