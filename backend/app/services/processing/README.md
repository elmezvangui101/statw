# Async Processing and Caching Infrastructure

Comprehensive async processing and caching infrastructure for the StatW API with Celery task queue, intelligent cache management, and comprehensive monitoring.

## Features

### 🔄 Async Task Processing
- **Celery-based task queue** with Redis backend
- **Multiple task types**: Data processing, calculations, fantasy optimization, data refresh
- **Priority queues**: High, normal, and low priority task routing
- **Progress tracking** with real-time updates
- **Automatic retry mechanisms** with exponential backoff
- **Task monitoring** and health checks

### 🚀 Advanced Caching
- **Intelligent cache invalidation** based on data dependencies
- **Multi-level cache hierarchy**: Memory → Redis → Database
- **Smart cache warming** for frequently accessed data
- **Cache strategies**: Write-through, Write-behind, Cache-aside, Write-around
- **Pattern-based invalidation** with wildcard support
- **Cache performance monitoring** with hit rate analysis

### 📊 Performance Monitoring
- **Real-time metrics collection** for tasks and system performance
- **Performance alerting** with customizable thresholds
- **Cache analytics** including hit rates and memory usage
- **Task execution analytics** with duration tracking
- **System health monitoring** including CPU, memory, and Redis health
- **Export capabilities** for Prometheus and Redis

### 🔧 Admin Endpoints
- **Manual task triggers** for all processing operations
- **Cache management** with invalidation and warming
- **System monitoring** with health checks and performance metrics
- **Task status monitoring** with progress tracking
- **Performance dashboards** with real-time updates

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                       │
│                                                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐ │
│  │   Admin API     │  │   Public API    │  │  Monitoring  │ │
│  │   Processing    │  │   Endpoints     │  │  Endpoints   │ │
│  └─────────────────┘  └─────────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Async Processing Layer                    │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │   Celery     │  │   Task       │  │   Background       │ │
│  │   Workers    │  │  Management  │  │   Tasks            │ │
│  └──────────────┘  └──────────────┘  └────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Caching Layer                          │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │    Cache     │  │  Smart       │  │   Performance      │ │
│  │  Management  │  │ Invalidation │  │   Monitoring       │ │
│  └──────────────┘  └──────────────┘  └────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    External Systems                         │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │   Redis      │  │  Database    │  │   External APIs    │ │
│  │   (Cache)    │  │ (PostgreSQL) │  │   (Data Sources)   │ │
│  └──────────────┘  └──────────────┘  └────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## Installation and Setup

### 1. Install Dependencies

```bash
pip install celery kombu prometheus-client
```

### 2. Configure Environment Variables

```bash
# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 3. Start Redis Server

```bash
redis-server
```

### 4. Start Celery Worker

```bash
# Start worker with monitoring
python worker.py worker --concurrency=4 --loglevel=INFO

# Start scheduler
python worker.py beat

# Start monitoring dashboard (optional)
python worker.py flower
```

### 5. Start FastAPI Application

```bash
uvicorn app.main:app --reload
```

## API Usage

### Task Management

#### Trigger Player Stats Calculation

```python
import httpx

response = await httpx.post(
    "http://localhost:8000/api/admin/processing/tasks/player-stats/calculate",
    headers={"Authorization": "Bearer admin-token"},
    json={
        "parameters": {
            "season": "2024",
            "force_recalc": True
        },
        "priority": "high"
    }
)

task_id = response.json()["task_id"]
print(f"Task started: {task_id}")
```

#### Check Task Status

```python
response = await httpx.get(
    f"http://localhost:8000/api/admin/processing/tasks/{task_id}/status",
    headers={"Authorization": "Bearer admin-token"}
)

status = response.json()
print(f"Status: {status['status']} - Progress: {status['progress']}%")
```

### Cache Management

#### Invalidate Cache Pattern

```python
response = await httpx.post(
    "http://localhost:8000/api/admin/processing/cache/invalidate",
    headers={"Authorization": "Bearer admin-token"},
    json={
        "pattern": "player_stats:2024:*",
        "reason": "manual_recalculation"
    }
)
```

#### Warm Critical Cache

```python
response = await httpx.post(
    "http://localhost:8000/api/admin/processing/cache/warm-critical",
    headers={"Authorization": "Bearer admin-token"}
)
```

### Monitoring

#### Get System Health

```python
response = await httpx.get(
    "http://localhost:8000/api/admin/processing/monitoring/health",
    headers={"Authorization": "Bearer admin-token"}
)

health = response.json()
print(f"System Status: {health['overall_status']}")
```

#### Get Cache Metrics

```python
response = await httpx.get(
    "http://localhost:8000/api/admin/processing/monitoring/cache",
    headers={"Authorization": "Bearer admin-token"}
)

metrics = response.json()
print(f"Cache Hit Rate: {metrics['hit_rate']}%")
```

## Task Types

### Data Processing Tasks

1. **Player Stats Calculation**
   - Calculates comprehensive player statistics
   - Supports force recalculation
   - Handles batch processing with progress tracking

2. **Team Performance Calculation**
   - Calculates team-level performance metrics
   - Supports specific team or all teams
   - Updates cache automatically

3. **Fantasy Optimization**
   - Generates fantasy team optimization recommendations
   - Supports league-specific optimization
   - Caches results for performance

4. **Data Refresh**
   - Refreshes data from external sources
   - Handles multiple data sources
   - Reports on success/failure rates

### Background Tasks

1. **Daily Stats Recalculation**
   - Automatically recalculates daily statistics
   - Runs on scheduled intervals
   - Updates cache timestamps

2. **Health Check**
   - Comprehensive system health monitoring
   - Checks database, Redis, and external APIs
   - Generates health reports

3. **Performance Monitoring**
   - Collects performance metrics
   - Generates alerts for performance issues
   - Provides optimization recommendations

4. **Data Quality Check**
   - Validates data completeness and consistency
   - Detects anomalies and duplicates
   - Provides quality scores

### Cache Management Tasks

1. **Cache Invalidation**
   - Invalidates cache based on patterns
   - Supports wildcard patterns
   - Provides detailed invalidation reports

2. **Cache Warming**
   - Pre-loads frequently accessed data
   - Supports specific data types
   - Improves cache hit rates

3. **Cache Monitoring**
   - Monitors cache performance
   - Tracks hit rates and memory usage
   - Generates optimization recommendations

## Configuration

### Cache TTL Configuration

```python
# In app/core/config.py
CACHE_TTL_PLAYERS = 3600      # 1 hour
CACHE_TTL_TEAMS = 3600        # 1 hour
CACHE_TTL_GAMES = 300         # 5 minutes
CACHE_TTL_STATS = 1800        # 30 minutes
CACHE_TTL_LIVE = 60           # 1 minute
```

### Task Queue Configuration

```python
# In app/services/processing/celery_app.py
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    task_time_limit=30 * 60,    # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    result_expires=3600,        # 1 hour
)
```

### Monitoring Configuration

```python
# In app/services/processing/metrics.py
thresholds = {
    "task_duration_warning": 300,     # 5 minutes
    "task_duration_critical": 600,    # 10 minutes
    "memory_usage_warning": 500,      # MB
    "memory_usage_critical": 1000,    # MB
    "cache_hit_rate_warning": 70,     # %
    "queue_length_warning": 100,
    "error_rate_warning": 10,         # %
}
```

## Monitoring and Alerts

### Metrics Collection

The system automatically collects:
- Task execution times and success rates
- System resource usage (CPU, memory)
- Cache performance metrics
- Error rates and failure patterns
- Queue lengths and worker status

### Alerting

Alerts are generated for:
- Long-running tasks
- High memory usage
- Low cache hit rates
- High error rates
- System health issues

### Performance Dashboards

Access performance dashboards at:
- **Task Status**: `/api/admin/processing/tasks/active`
- **System Health**: `/api/admin/processing/monitoring/health`
- **Cache Metrics**: `/api/admin/processing/monitoring/cache`
- **Performance**: `/api/admin/processing/monitoring/performance`

## Best Practices

### Task Design

1. **Keep tasks focused** - Each task should have a single responsibility
2. **Use appropriate time limits** - Set reasonable timeouts for tasks
3. **Handle retries gracefully** - Implement proper error handling
4. **Track progress** - Update progress for long-running tasks

### Cache Management

1. **Use appropriate TTLs** - Set cache expiration based on data volatility
2. **Invalidate strategically** - Use dependency-based invalidation
3. **Monitor performance** - Track cache hit rates and adjust TTLs
4. **Warm critical data** - Pre-load frequently accessed data

### Monitoring

1. **Set appropriate thresholds** - Configure alert thresholds based on your workload
2. **Monitor regularly** - Check system health and performance metrics
3. **Address alerts promptly** - Respond to performance issues quickly
4. **Export metrics** - Use metrics for capacity planning and optimization

## Troubleshooting

### Common Issues

1. **Redis Connection Issues**
   ```bash
   # Check Redis status
   redis-cli ping
   
   # Check Redis logs
   tail -f /var/log/redis/redis-server.log
   ```

2. **Celery Worker Issues**
   ```bash
   # Check worker status
   python worker.py status
   
   # Restart workers
   python worker.py shutdown
   python worker.py worker --concurrency=4
   ```

3. **Cache Performance Issues**
   ```bash
   # Check Redis memory usage
   redis-cli info memory
   
   # Monitor Redis performance
   redis-cli --latency-history
   ```

### Debug Commands

```bash
# Check task queue status
python worker.py status

# Purge task queue
python worker.py purge --queue=default

# Monitor task execution
celery -A app.services.processing.celery_app:celery_app events

# Check cache metrics
redis-cli info stats
```

## Performance Tuning

### Worker Configuration

```bash
# Adjust worker concurrency based on CPU cores
python worker.py worker --concurrency=8

# Use separate queues for different task types
python worker.py worker --queues=high,default,low
```

### Redis Configuration

```bash
# Increase Redis maxmemory for better caching
redis-cli config set maxmemory 2gb

# Enable Redis persistence
redis-cli config set save "900 1 300 10 60 10000"
```

### Database Optimization

- Use connection pooling for database operations
- Optimize queries for large datasets
- Consider read replicas for heavy read workloads

## Security Considerations

1. **Admin endpoints require authentication** - Use proper tokens
2. **Redis access control** - Configure Redis authentication
3. **Task input validation** - Validate all task parameters
4. **Resource limits** - Set appropriate time and memory limits

## Contributing

When adding new tasks:

1. **Inherit from appropriate base class** - Use `ResilientTask` for robust tasks
2. **Add proper error handling** - Include retry logic and error reporting
3. **Implement progress tracking** - Update progress for long-running tasks
4. **Add monitoring** - Include metrics collection and alerting
5. **Update documentation** - Add API documentation and examples

## License

This infrastructure is part of the StatW API project.