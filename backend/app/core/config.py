"""Application configuration management."""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import validator


class Settings(BaseSettings):
    """Application settings."""
    
    # Application
    APP_NAME: str = "StatW API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/statw"
    )
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    
    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")
    
    # Cache TTL (in seconds)
    CACHE_TTL_PLAYERS: int = 60 * 60  # 1 hour
    CACHE_TTL_TEAMS: int = 60 * 60  # 1 hour
    CACHE_TTL_GAMES: int = 60 * 5  # 5 minutes (more frequent updates)
    CACHE_TTL_STATS: int = 60 * 30  # 30 minutes
    CACHE_TTL_LIVE: int = 60  # 1 minute for live data
    
    # Rate Limiting
    RATE_LIMIT_FREE: int = 100  # requests per minute
    RATE_LIMIT_PREMIUM: int = 1000  # requests per minute
    RATE_LIMIT_ADMIN: int = 10000  # requests per minute
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:19006",  # Expo
        "https://statw.com",
        "https://www.statw.com",
    ]
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
