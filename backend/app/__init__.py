"""
StatW FastAPI Backend Application

This is the main application package for the StatW WNBA statistics platform API.

Features:
- 50+ REST API endpoints
- JWT authentication with tiered access
- Redis caching layer
- Rate limiting
- Comprehensive testing

For documentation, see README_API.md
"""

__version__ = "1.0.0"

from app.main import app

__all__ = ["app"]
