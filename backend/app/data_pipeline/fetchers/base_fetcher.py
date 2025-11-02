"""Base Fetcher Class - Abstract base class for all data fetchers.

This module provides a comprehensive base class with common functionality including:
- Retry logic with exponential backoff
- Rate limiting implementation
- HTTP client setup with proper headers
- Logging configuration
- Data validation utilities
- Error handling patterns
- Async operation support
- Monitoring and health check capabilities
"""

import asyncio
import logging
import time
import json
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union, AsyncGenerator
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from pathlib import Path
import aiohttp
import aiofiles
from bs4 import BeautifulSoup
import jsonschema
from jsonschema import validate


@dataclass
class FetcherConfig:
    """Configuration class for fetcher settings."""
    # HTTP Configuration
    timeout: int = 30
    max_retries: int = 3
    retry_backoff_factor: float = 2.0
    retry_backoff_max: float = 60.0
    retry_jitter: bool = True
    
    # Rate Limiting
    rate_limit_requests: int = 10
    rate_limit_window: int = 60  # seconds
    rate_limit_enabled: bool = True
    
    # Headers
    user_agent: str = "DataPipeline-Fetcher/1.0"
    default_headers: Dict[str, str] = field(default_factory=dict)
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Monitoring
    health_check_interval: int = 300  # 5 minutes
    metrics_enabled: bool = True
    
    # Response Formats
    preferred_formats: List[str] = field(default_factory=lambda: ["json", "html", "text"])
    
    # Resource Management
    max_connections: int = 100
    cleanup_on_exit: bool = True


@dataclass
class FetcherMetrics:
    """Metrics collection for pipeline monitoring."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_bytes_downloaded: int = 0
    average_response_time: float = 0.0
    last_request_time: Optional[datetime] = None
    last_error_time: Optional[datetime] = None
    last_error_message: Optional[str] = None
    rate_limit_hits: int = 0
    
    def update_success(self, response_time: float, bytes_downloaded: int = 0):
        """Update metrics for successful request."""
        self.successful_requests += 1
        self.total_requests += 1
        self.last_request_time = datetime.now()
        
        # Update average response time
        if self.average_response_time == 0:
            self.average_response_time = response_time
        else:
            self.average_response_time = (self.average_response_time + response_time) / 2
        
        self.total_bytes_downloaded += bytes_downloaded
    
    def update_failure(self, error_message: str):
        """Update metrics for failed request."""
        self.failed_requests += 1
        self.total_requests += 1
        self.last_error_time = datetime.now()
        self.last_error_message = error_message
    
    def update_rate_limit_hit(self):
        """Update metrics for rate limit hit."""
        self.rate_limit_hits += 1
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100


class RateLimiter:
    """Rate limiter implementation using token bucket algorithm."""
    
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = []
        self._lock = asyncio.Lock()
    
    async def acquire(self) -> bool:
        """Acquire permission to make a request."""
        async with self._lock:
            now = time.time()
            
            # Remove old requests outside the window
            self.requests = [req_time for req_time in self.requests 
                           if now - req_time < self.window_seconds]
            
            # Check if we can make a request
            if len(self.requests) < self.max_requests:
                self.requests.append(now)
                return True
            
            return False
    
    async def wait_for_slot(self) -> None:
        """Wait for an available slot."""
        while not await self.acquire():
            # Calculate wait time until oldest request expires
            if self.requests:
                oldest_request = min(self.requests)
                wait_time = self.window_seconds - (time.time() - oldest_request)
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
            else:
                # Should not happen, but fallback
                await asyncio.sleep(1)


class FetcherError(Exception):
    """Base exception for fetcher errors."""
    pass


class RateLimitError(FetcherError):
    """Raised when rate limit is exceeded."""
    pass


class ValidationError(FetcherError):
    """Raised when data validation fails."""
    pass


class TimeoutError(FetcherError):
    """Raised when request times out."""
    pass


class BaseFetcher(ABC):
    """Abstract base class for all data fetchers."""
    
    def __init__(self, config: FetcherConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or self._setup_logger()
        self.metrics = FetcherMetrics()
        self._rate_limiter = None
        self._session = None
        self._health_check_last_run = None
        self._stop_event = asyncio.Event()
        
        if config.rate_limit_enabled:
            self._rate_limiter = RateLimiter(
                config.rate_limit_requests,
                config.rate_limit_window
            )
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logger for the fetcher."""
        logger = logging.getLogger(f"{self.__class__.__name__}")
        logger.setLevel(getattr(logging, self.config.log_level.upper()))
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(self.config.log_format)
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit with cleanup."""
        await self.cleanup()
    
    async def initialize(self) -> None:
        """Initialize the fetcher - override in subclasses if needed."""
        if not self._session:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            connector = aiohttp.TCPConnector(
                limit=self.config.max_connections,
                limit_per_host=10
            )
            
            headers = {
                'User-Agent': self.config.user_agent,
                **self.config.default_headers
            }
            
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                connector=connector,
                headers=headers
            )
            
            self.logger.info(f"Initialized fetcher: {self.__class__.__name__}")
    
    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.config.cleanup_on_exit:
            if self._session:
                await self._session.close()
                self._session = None
            self.logger.info(f"Cleaned up fetcher: {self.__class__.__name__}")
    
    async def _apply_rate_limit(self) -> None:
        """Apply rate limiting if enabled."""
        if self._rate_limiter:
            if not await self._rate_limiter.acquire():
                self.metrics.update_rate_limit_hit()
                self.logger.warning("Rate limit exceeded, waiting...")
                await self._rate_limiter.wait_for_slot()
    
    async def _retry_request(self, method: str, url: str, **kwargs) -> aiohttp.ClientResponse:
        """Execute request with retry logic and exponential backoff."""
        last_exception = None
        
        for attempt in range(self.config.max_retries + 1):
            try:
                start_time = time.time()
                
                await self._apply_rate_limit()
                
                async with self._session.request(method, url, **kwargs) as response:
                    response_time = time.time() - start_time
                    
                    # Check for HTTP errors
                    if response.status >= 400:
                        error_msg = f"HTTP {response.status}: {response.reason}"
                        self.metrics.update_failure(error_msg)
                        
                        # Don't retry client errors (4xx) except 429 (rate limit)
                        if 400 <= response.status < 500 and response.status != 429:
                            raise FetcherError(error_msg)
                        
                        # Retry server errors (5xx) and rate limit errors (429)
                        if attempt < self.config.max_retries:
                            self.logger.warning(f"Request failed (attempt {attempt + 1}): {error_msg}")
                            await self._wait_with_backoff(attempt)
                            continue
                        else:
                            raise FetcherError(error_msg)
                    
                    # Success
                    content_length = 0
                    if response.headers.get('content-length'):
                        try:
                            content_length = int(response.headers.get('content-length'))
                        except ValueError:
                            pass
                    
                    self.metrics.update_success(response_time, content_length)
                    return response
                    
            except asyncio.TimeoutError as e:
                last_exception = TimeoutError(f"Request timed out after {self.config.timeout}s")
                self.logger.warning(f"Timeout (attempt {attempt + 1}): {str(e)}")
                
            except aiohttp.ClientError as e:
                last_exception = FetcherError(f"Client error: {str(e)}")
                self.logger.warning(f"Client error (attempt {attempt + 1}): {str(e)}")
                
            except Exception as e:
                last_exception = FetcherError(f"Unexpected error: {str(e)}")
                self.logger.error(f"Unexpected error (attempt {attempt + 1}): {str(e)}")
            
            if attempt < self.config.max_retries:
                await self._wait_with_backoff(attempt)
        
        # All retries exhausted
        if last_exception:
            raise last_exception
        else:
            raise FetcherError("All retry attempts exhausted")
    
    async def _wait_with_backoff(self, attempt: int) -> None:
        """Wait with exponential backoff."""
        if attempt >= self.config.max_retries:
            return
        
        delay = min(
            self.config.retry_backoff_factor ** attempt,
            self.config.retry_backoff_max
        )
        
        if self.config.retry_jitter:
            import random
            delay *= (0.5 + random.random() * 0.5)  # Add 0-50% jitter
        
        self.logger.info(f"Waiting {delay:.2f}s before retry...")
        await asyncio.sleep(delay)
    
    def validate_data(self, data: Any, schema: Optional[Dict] = None) -> Any:
        """Validate data against schema."""
        if schema:
            try:
                validate(instance=data, schema=schema)
                self.logger.debug("Data validation successful")
                return data
            except jsonschema.ValidationError as e:
                error_msg = f"Data validation failed: {e.message}"
                self.logger.error(error_msg)
                raise ValidationError(error_msg)
        return data
    
    async def fetch_text(self, url: str, **kwargs) -> str:
        """Fetch text content from URL."""
        response = await self._retry_request('GET', url, **kwargs)
        return await response.text()
    
    async def fetch_json(self, url: str, schema: Optional[Dict] = None, **kwargs) -> Dict:
        """Fetch JSON content from URL."""
        response = await self._retry_request('GET', url, **kwargs)
        data = await response.json()
        return self.validate_data(data, schema)
    
    async def fetch_html(self, url: str, **kwargs) -> BeautifulSoup:
        """Fetch HTML content from URL."""
        text_content = await self.fetch_text(url, **kwargs)
        return BeautifulSoup(text_content, 'html.parser')
    
    async def fetch_binary(self, url: str, output_path: Optional[Path] = None, **kwargs) -> bytes:
        """Fetch binary content from URL."""
        response = await self._retry_request('GET', url, **kwargs)
        content = await response.read()
        
        if output_path:
            async with aiofiles.open(output_path, 'wb') as f:
                await f.write(content)
            self.logger.info(f"Downloaded content to {output_path}")
        
        return content
    
    async def fetch_multiple(
        self, 
        urls: List[str], 
        format_type: str = "text",
        **kwargs
    ) -> AsyncGenerator[Union[str, Dict, BeautifulSoup], None]:
        """Fetch multiple URLs concurrently."""
        tasks = []
        
        for url in urls:
            if format_type == "json":
                task = self.fetch_json(url, **kwargs)
            elif format_type == "html":
                task = self.fetch_html(url, **kwargs)
            else:
                task = self.fetch_text(url, **kwargs)
            
            tasks.append(task)
        
        # Execute all requests concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Request failed: {str(result)}")
                yield None
            else:
                yield result
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on the fetcher."""
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "total_requests": self.metrics.total_requests,
                "success_rate": self.metrics.success_rate,
                "failed_requests": self.metrics.failed_requests,
                "rate_limit_hits": self.metrics.rate_limit_hits,
                "average_response_time": self.metrics.average_response_time,
            },
            "config": {
                "rate_limiting_enabled": self.config.rate_limit_enabled,
                "max_retries": self.config.max_retries,
                "timeout": self.config.timeout,
            }
        }
        
        # Check session health
        if not self._session or self._session.closed:
            health_status["status"] = "unhealthy"
            health_status["error"] = "HTTP session not initialized or closed"
        
        # Check error rate
        if self.metrics.total_requests > 0:
            error_rate = (self.metrics.failed_requests / self.metrics.total_requests) * 100
            if error_rate > 50:  # More than 50% failure rate
                health_status["status"] = "degraded"
                health_status["warning"] = f"High error rate: {error_rate:.1f}%"
        
        return health_status
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        return {
            "total_requests": self.metrics.total_requests,
            "successful_requests": self.metrics.successful_requests,
            "failed_requests": self.metrics.failed_requests,
            "success_rate": self.metrics.success_rate,
            "total_bytes_downloaded": self.metrics.total_bytes_downloaded,
            "average_response_time": self.metrics.average_response_time,
            "rate_limit_hits": self.metrics.rate_limit_hits,
            "last_request_time": self.metrics.last_request_time.isoformat() if self.metrics.last_request_time else None,
            "last_error_time": self.metrics.last_error_time.isoformat() if self.metrics.last_error_time else None,
            "last_error_message": self.metrics.last_error_message,
        }
    
    def reset_metrics(self) -> None:
        """Reset all metrics."""
        self.metrics = FetcherMetrics()
        self.logger.info("Metrics reset")
    
    @abstractmethod
    async def fetch(self, *args, **kwargs) -> Any:
        """Abstract method to be implemented by subclasses."""
        pass
    
    async def stop(self) -> None:
        """Stop the fetcher gracefully."""
        self._stop_event.set()
        await self.cleanup()
    
    async def wait_for_stop(self) -> None:
        """Wait for stop signal."""
        await self._stop_event.wait()
