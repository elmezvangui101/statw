"""Main FastAPI application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db, close_db
from app.core.redis import redis_client
from app.core.middleware import RateLimitMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    print("Starting up StatW API...")
    
    # Initialize Redis
    try:
        await redis_client.connect()
        print("Redis connected successfully")
    except Exception as e:
        print(f"Redis connection failed: {e}")
    
    yield
    
    # Shutdown
    print("Shutting down StatW API...")
    await redis_client.disconnect()
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Comprehensive WNBA Statistics API",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.APP_VERSION}


# Import and include API routers
from app.api.v1 import players, teams, games, stats, user, fantasy, betting, search, auth
from app.api.admin import router as admin_router

app.include_router(auth.router, prefix=settings.API_V1_PREFIX, tags=["Authentication"])
app.include_router(players.router, prefix=settings.API_V1_PREFIX, tags=["Players"])
app.include_router(teams.router, prefix=settings.API_V1_PREFIX, tags=["Teams"])
app.include_router(games.router, prefix=settings.API_V1_PREFIX, tags=["Games"])
app.include_router(stats.router, prefix=settings.API_V1_PREFIX, tags=["Statistics"])
app.include_router(user.router, prefix=settings.API_V1_PREFIX, tags=["User"])
app.include_router(fantasy.router, prefix=settings.API_V1_PREFIX, tags=["Fantasy"])
app.include_router(betting.router, prefix=settings.API_V1_PREFIX, tags=["Betting"])
app.include_router(search.router, prefix=settings.API_V1_PREFIX, tags=["Search"])

# Include admin routers
app.include_router(admin_router, prefix="/api")


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error_code": "INTERNAL_ERROR"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
