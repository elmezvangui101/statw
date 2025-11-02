"""Data Pipeline Fetchers Package.

This package provides base classes and utilities for data fetching operations.
"""

from .base_fetcher import (
    BaseFetcher,
    FetcherConfig,
    FetcherMetrics,
    FetcherError,
    RateLimitError,
    ValidationError,
    TimeoutError,
    RateLimiter
)

from .wehoop_fetcher import (
    WehoopFetcher,
    WehoopConfig,
    Team,
    Player,
    Game,
    PlayByPlay,
    BoxScore,
    ShotChart,
    Season,
    create_wehoop_fetcher
)

from .espn_fetcher import (
    EspnFetcher,
    create_espn_fetcher
)

from .bbref_fetcher import (
    BbrefFetcher,
    create_bbref_fetcher
)

__all__ = [
    # Base classes
    'BaseFetcher',
    'FetcherConfig',
    'FetcherMetrics',
    'FetcherError',
    'RateLimitError',
    'ValidationError',
    'TimeoutError',
    'RateLimiter',
    
    # WNBA Fetchers
    'WehoopFetcher',
    'WehoopConfig',
    'Team',
    'Player',
    'Game',
    'PlayByPlay',
    'BoxScore',
    'ShotChart',
    'Season',
    'create_wehoop_fetcher',
    
    # ESPN Fetchers
    'EspnFetcher',
    'create_espn_fetcher',
    
    # Basketball Reference Fetchers
    'BbrefFetcher',
    'create_bbref_fetcher'
]

__version__ = '1.0.0'
