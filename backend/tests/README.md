# Scheduler Test Suite

## Overview

Comprehensive test suite for the WNBA Data Pipeline Scheduler system. This test suite provides thorough coverage of all scheduler functionality including APScheduler integration, job execution, error handling, timezone-aware operations, and more.

## Test Structure

### Test Classes

#### 1. TestJobMetrics
Tests for the `JobMetrics` class that tracks job execution metrics.

**Coverage:**
- Recording successful job executions
- Recording failed job executions  
- Multiple execution aggregation
- Thread safety during concurrent recordings
- Non-existent job metrics handling

**Key Tests:**
- `test_record_execution_success`
- `test_record_execution_failure`
- `test_multiple_executions`
- `test_metrics_thread_safety`

#### 2. TestJobStateManager
Tests for the `JobStateManager` class that manages job state persistence and locking.

**Coverage:**
- Job state storage and retrieval
- Redis connection handling
- Lock acquisition and release
- Graceful Redis unavailability handling

**Key Tests:**
- `test_set_and_get_job_state`
- `test_acquire_job_lock_success`
- `test_acquire_job_lock_already_held`
- `test_job_state_manager_without_redis`

#### 3. TestJobDecorators
Tests for job decorator functions including timeout, retry, and metrics decorators.

**Coverage:**
- Job timeout handling
- Job retry logic with configurable attempts
- Job metrics and logging
- Decorator combination and error scenarios

**Key Tests:**
- `test_job_timeout_handler_success`
- `test_job_timeout_handler_timeout`
- `test_job_retry_handler_success_after_retries`
- `test_job_retry_handler_max_retries_exceeded`
- `test_job_metrics_and_logging`

#### 4. TestWNBAScheduler
Tests for the main `WNBAScheduler` class including all job scheduling and execution methods.

**Coverage:**
- Scheduler initialization
- Database session management
- Job wrapper execution with state management
- Individual job executions (daily, live, weekly, annual)
- Job scheduling for all trigger types
- Scheduler lifecycle (start/stop)
- Manual job triggering
- Health monitoring

**Key Tests:**
- `test_scheduler_initialization`
- `test_schedule_daily_updates`
- `test_schedule_live_updates`
- `test_schedule_weekly_aggregates`
- `test_schedule_annual_ingestion`
- `test_start_stop_scheduler`
- `test_manual_job_trigger`
- `test_job_status_monitoring`

#### 5. TestSchedulerIntegration
Integration tests covering complete workflow scenarios.

**Coverage:**
- Full scheduler lifecycle
- Manual job execution integration
- Concurrent job execution with locking
- Job timeout integration
- Database integration scenarios

**Key Tests:**
- `test_full_scheduler_lifecycle`
- `test_manual_job_execution_integration`
- `test_concurrent_job_execution`
- `test_job_timeout_integration`

#### 6. TestSchedulerEdgeCases
Tests for edge cases and error scenarios.

**Coverage:**
- Redis connection failures and recovery
- Job state persistence
- Timezone-aware scheduling
- Configuration handling
- Multiple decorator combinations
- Error scenario handling

**Key Tests:**
- `test_redis_connection_failure_recovery`
- `test_job_state_persistence`
- `test_timezone_aware_scheduling`
- `test_multiple_decorators_combination`

#### 7. TestSchedulerPerformance
Performance tests for scheduler operations.

**Coverage:**
- Job scheduling performance
- Concurrent status check performance
- Metrics recording performance with high volumes
- Resource cleanup verification

**Key Tests:**
- `test_job_scheduling_performance`
- `test_concurrent_job_status_checks`
- `test_job_metrics_performance`

#### 8. TestGlobalSchedulerFunctions
Tests for global scheduler management functions.

**Coverage:**
- Global instance creation and reuse
- Scheduler start/stop functions
- Health check endpoint
- Instance management

**Key Tests:**
- `test_get_scheduler_creates_instance`
- `test_get_scheduler_reuses_instance`
- `test_start_scheduler_creates_and_starts`
- `test_stop_global_scheduler`

## Test Functions

The test suite includes all required test functions:

1. **test_schedule_daily_updates()** - Tests daily update scheduling with CronTrigger
2. **test_schedule_live_updates()** - Tests live update scheduling with IntervalTrigger
3. **test_schedule_weekly_aggregates()** - Tests weekly job scheduling for Sunday 3AM ET
4. **test_schedule_annual_ingestion()** - Tests annual job scheduling for November 1st
5. **test_start_stop_scheduler()** - Tests complete scheduler lifecycle
6. **test_job_status_monitoring()** - Tests job health checking and status reporting
7. **test_manual_job_trigger()** - Tests manual job execution functionality
8. **test_job_failure_recovery()** - Tests error handling and retry logic
9. **test_timezone_handling()** - Tests Eastern Time scheduling accuracy

## Key Features Tested

### Job Scheduling Accuracy
- Correct trigger configuration (CronTrigger, IntervalTrigger)
- Timezone-aware scheduling using Eastern Time
- Proper job IDs and names
- Replace existing job functionality
- Max instances and coalesce settings

### Timezone Conversion
- All scheduling uses Eastern Time (US/Eastern)
- Proper timezone configuration in APScheduler
- Date/time calculations account for timezone differences
- Consistent datetime handling across all job types

### Job Failure and Retry Logic
- Configurable retry attempts (default 3)
- Retry delay between attempts (default 60 seconds)
- Proper error logging and tracking
- State management for failed jobs
- Graceful degradation when Redis is unavailable

### Concurrent Job Execution
- Job locking prevents concurrent execution
- State checks prevent duplicate jobs
- Lock timeout handling (default 300 seconds)
- Thread-safe metrics recording

### Job State Persistence
- Redis-based job state storage
- JSON serialization of state data
- State tracking for running, completed, and failed jobs
- Lock expiration handling

### Resource Cleanup
- Proper Redis connection cleanup
- Lock release in finally blocks
- Database session management
- Scheduler shutdown with wait=True

### Configuration Loading
- Environment variable support for all schedules
- Default configuration values
- Configuration validation
- Dynamic scheduling adjustments

### Metrics Collection
- Execution time tracking
- Success/failure counts
- Success rate calculations
- Average execution time calculations
- Thread-safe metric recording

## Mocking Strategy

### APScheduler Mocking
- `AsyncIOScheduler` is fully mocked
- `CronTrigger` and `IntervalTrigger` are mocked
- Job addition and removal operations are mocked
- Scheduler start/stop operations are mocked

### Database Mocking
- `Session` objects are mocked
- Database session factories are mocked
- Transaction handling is simulated

### Redis Mocking
- `redis.Redis` connections are mocked
- Async Redis operations are mocked with AsyncMock
- Connection failures are simulated
- State storage operations are verified

### External Dependencies Mocked
- `GameDataUpdater` import and usage
- `StatsAggregator` import and usage
- `DataIngestion` import and usage
- All external API calls and database operations

## Running Tests

### Prerequisites

Install test dependencies:
```bash
pip install -r tests/requirements-test.txt
```

### Run All Tests

```bash
# From the backend directory
cd /workspace/backend
pytest tests/test_scheduler.py -v

# Or run with coverage
pytest tests/test_scheduler.py --cov=app.data_pipeline.scheduler --cov-report=html
```

### Run Specific Test Classes

```bash
# Run only scheduler lifecycle tests
pytest tests/test_scheduler.py::TestSchedulerIntegration -v

# Run only job metrics tests
pytest tests/test_scheduler.py::TestJobMetrics -v

# Run only performance tests
pytest tests/test_scheduler.py::TestSchedulerPerformance -v
```

### Run Specific Test Functions

```bash
# Test daily updates scheduling
pytest tests/test_scheduler.py::TestWNBAScheduler::test_schedule_daily_updates -v

# Test job timeout handling
pytest tests/test_scheduler.py::TestJobDecorators::test_job_timeout_handler_timeout -v

# Test timezone handling
pytest tests/test_scheduler.py::TestSchedulerEdgeCases::test_timezone_aware_scheduling -v
```

### Run with Async Mode

The test suite uses pytest-asyncio for async support:

```bash
# Run with auto async mode detection
pytest tests/test_scheduler.py --asyncio-mode=auto

# Or explicitly specify async mode
pytest tests/test_scheduler.py --asyncio-mode=event_loop
```

### Run with Coverage Report

```bash
# Generate HTML coverage report
pytest tests/test_scheduler.py --cov=app.data_pipeline.scheduler --cov-report=html --cov-report=term

# View HTML report
open htmlcov/index.html
```

### Run Performance Tests

```bash
# Run only performance tests
pytest tests/test_scheduler.py::TestSchedulerPerformance -v

# Run with verbose output
pytest tests/test_scheduler.py::TestSchedulerPerformance -v -s
```

## Test Markers

The test suite uses pytest markers for categorization:

- `@pytest.mark.asyncio` - Marks async tests
- Custom markers can be added for test categorization

## Fixtures

### Global Fixtures

- `event_loop` - Event loop for async tests
- `reset_scheduler_instance` - Resets global scheduler state before tests

### Per-Class Fixtures

- `mock_db_session` - Mock database session factory
- `mock_scheduler` - Complete scheduler instance with all mocks
- `mock_redis` - Mock Redis client

## Error Scenarios Tested

### Redis Connection Issues
- Connection failures during initialization
- Connection failures during operation
- Graceful degradation without Redis
- Lock acquisition failures

### Job Execution Errors
- Job timeout scenarios
- Job retry exhausted scenarios
- Database connection failures
- Import/module errors

### Scheduler State Errors
- Starting scheduler when already running
- Stopping scheduler when not running
- Invalid job names/IDs
- Job state corruption scenarios

### Concurrent Execution Issues
- Lock contention scenarios
- Race conditions in state management
- Concurrent metrics recording
- Database session conflicts

## Performance Benchmarks

### Expected Performance Characteristics

- **Scheduler startup**: < 1 second
- **Job scheduling**: < 0.1 seconds per job
- **Status checks**: < 0.5 seconds for 10 concurrent checks
- **Metrics recording**: < 5 seconds for 100 concurrent recordings
- **Lock acquisition**: < 0.01 seconds

### Performance Tests

All performance tests include timing assertions to ensure the scheduler performs within acceptable limits.

## Coverage Areas

### Code Coverage Goals

- **Job Metrics**: 100% coverage
- **Job State Manager**: 100% coverage
- **Job Decorators**: 100% coverage
- **WNBAScheduler**: >95% coverage
- **Global Functions**: 100% coverage

### Integration Coverage

- End-to-end workflow testing
- Cross-component interaction testing
- Error propagation testing
- Resource cleanup verification

## Future Enhancements

### Potential Test Additions

1. **Load Testing**: High-volume job execution scenarios
2. **Chaos Engineering**: Random failure injection testing
3. **Benchmarking**: Performance regression testing
4. **Security Testing**: Input validation and sanitization
5. **API Testing**: Scheduler REST API integration tests

### Test Data Management

- Test data fixtures for different scenarios
- Mock data generators for realistic testing
- Database seeding for integration tests

## Troubleshooting

### Common Issues

1. **Async Mode Errors**: Ensure pytest-asyncio is installed and `--asyncio-mode=auto` is used
2. **Import Errors**: Ensure PYTHONPATH includes the app directory
3. **Redis Mock Issues**: Verify AsyncMock is used for all Redis operations
4. **Fixture Conflicts**: Use `reset_scheduler_instance` fixture to isolate tests

### Debug Mode

Run tests with verbose output:
```bash
pytest tests/test_scheduler.py -v -s --tb=long
```

## Best Practices

1. **Isolate Tests**: Each test should be independent
2. **Use Fixtures**: Leverage pytest fixtures for setup/teardown
3. **Mock External Dependencies**: Always mock Redis, database, and external APIs
4. **Test Edge Cases**: Include error scenarios and boundary conditions
5. **Performance Tests**: Include timing assertions for critical operations
6. **Clean Up**: Ensure proper cleanup in fixtures and tests

## Maintenance

### Regular Tasks

1. **Update Test Dependencies**: Keep pytest, pytest-asyncio, and freezegun up to date
2. **Review Coverage**: Check coverage reports for untested code paths
3. **Performance Monitoring**: Run performance tests to detect regressions
4. **Documentation**: Update test documentation when adding new tests

### Test Review Checklist

- [ ] All test functions are present
- [ ] All required test functions are implemented
- [ ] Mocking strategy is appropriate
- [ ] Error scenarios are covered
- [ ] Performance tests are included
- [ ] Integration tests verify end-to-end workflows
- [ ] Documentation is accurate and complete
