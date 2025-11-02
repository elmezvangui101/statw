# Data Fetcher Test Suite Documentation

## Overview

This comprehensive test suite covers all data fetcher implementations in the WNBA data pipeline:

- **BaseFetcher**: Abstract base class with common functionality
- **WehoopFetcher**: Wehoop API integration for historical WNBA data
- **ESPN Fetcher**: ESPN API integration for live game data
- **Basketball Reference Fetcher**: Web scraping for advanced metrics

## Test Coverage

### Base Fetcher Tests (`TestBaseFetcher`)
- ✅ Configuration and initialization
- ✅ Rate limiting functionality
- ✅ Metrics collection and reporting
- ✅ Data validation with JSON schemas
- ✅ HTTP request methods (text, JSON, HTML, binary)
- ✅ Concurrent request handling
- ✅ Retry logic with exponential backoff
- ✅ Error handling and recovery
- ✅ Health check functionality
- ✅ Context manager support

### Wehoop Fetcher Tests (`TestWehoopFetcher`)
- ✅ Configuration validation
- ✅ Team data fetching and validation
- ✅ Player data fetching for specific seasons
- ✅ Game data retrieval
- ✅ Play-by-play data processing
- ✅ Box score data validation
- ✅ Shot chart data handling
- ✅ Season information retrieval
- ✅ Team roster fetching
- ✅ Error handling for invalid inputs
- ✅ Retry logic with wehoop API

### ESPN Fetcher Tests (`TestESPNWNBAFetcher`)
- ✅ Live game data fetching
- ✅ Game score updates
- ✅ Player game logs
- ✅ Team standings
- ✅ Team rosters
- ✅ Injury reports
- ✅ Schedule data
- ✅ Rate limiting implementation
- ✅ HTTP error handling
- ✅ Response parsing and validation

### Basketball Reference Fetcher Tests (`TestBBRefFetcher`)
- ✅ HTML table parsing
- ✅ Text cleaning and normalization
- ✅ Data type conversion
- ✅ Historical player data
- ✅ Advanced statistics
- ✅ Shooting splits
- ✅ Lineup analysis
- ✅ Playoff statistics
- ✅ Player data validation
- ✅ Rate limiting for respectful scraping
- ✅ Concurrent season processing

### Integration Tests (`TestIntegrationScenarios`)
- ✅ Complete workflow testing
- ✅ Error recovery scenarios
- ✅ Concurrent request handling
- ✅ Large dataset processing
- ✅ Cross-fetcher data consistency

### Performance Tests (`TestPerformanceTests`)
- ✅ Rate limiter performance
- ✅ Concurrent fetcher operations
- ✅ Memory usage with large datasets
- ✅ Timeout handling performance
- ✅ Load testing scenarios

## Running the Tests

### Using the Test Runner

The easiest way to run tests is using the provided test runner:

```bash
# Run all tests
python run_tests.py

# Run only data fetcher tests
python run_tests.py --fetchers

# Run specific fetcher tests
python run_tests.py --wehoop
python run_tests.py --espn
python run_tests.py --bbref
python run_tests.py --base-fetcher

# Run integration tests
python run_tests.py --integration
python run_tests.py --fetcher-integration

# Run performance tests
python run_tests.py --performance
python run_tests.py --fetcher-performance

# Run with coverage
python run_tests.py --coverage

# Run specific test patterns
python run_tests.py --specific "test_get_teams"

# Debug mode
python run_tests.py --debug
```

### Direct pytest Usage

You can also run tests directly with pytest:

```bash
# Run all fetcher tests
pytest test_data_fetchers.py -v

# Run with coverage
pytest test_data_fetchers.py --cov=app.data_pipeline.fetchers --cov-report=html

# Run specific test classes
pytest test_data_fetchers.py::TestWehoopFetcher -v

# Run specific test methods
pytest test_data_fetchers.py::TestWehoopFetcher::test_get_teams_success -v

# Run with markers
pytest test_data_fetchers.py -m "not slow" -v
pytest test_data_fetchers.py -m integration -v
pytest test_data_fetchers.py -m performance -v

# Parallel execution
pytest test_data_fetchers.py -n 4

# Verbose output with durations
pytest test_data_fetchers.py -v --durations=10
```

## Test Configuration

### Environment Variables

The tests can be configured with environment variables:

```bash
# Set test timeout (default: 300 seconds)
export TEST_TIMEOUT=600

# Set parallel workers (default: 1)
export TEST_PARALLEL_WORKERS=4

# Enable verbose logging
export TEST_LOG_LEVEL=DEBUG
```

### Test Markers

Tests are organized using pytest markers:

- `@pytest.mark.asyncio` - Async test methods
- `@pytest.mark.slow` - Slow-running tests (can be skipped with `-m "not slow"`)
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.performance` - Performance tests
- `@pytest.mark.unit` - Unit tests

### Configuration Options

Test behavior can be controlled through configuration:

```python
# Test fixtures accept configuration parameters
@pytest.fixture
def fetcher_config():
    return FetcherConfig(
        timeout=30,
        max_retries=3,
        rate_limit_requests=10,
        # ... other options
    )
```

## Test Data and Mocking

### Mock Responses

The test suite includes comprehensive mock responses for all APIs:

```python
@pytest.fixture
def mock_wehoop_responses():
    return {
        "teams": {...},
        "players": {...},
        "games": {...},
        # ... other mock data
    }

@pytest.fixture
def mock_espn_responses():
    return {
        "live_games": {...},
        "game_scores": {...},
        # ... other mock data
    }
```

### Test Data Generation

Helper functions for generating test data:

```python
# Generate large datasets for performance testing
test_data = generate_test_data(1000, "player")

# Create mock HTTP responses
mock_response = create_mock_response(status=200, data=test_data)
```

## Coverage Goals

The test suite aims for high code coverage:

- **Base Fetcher**: >95% coverage
- **Wehoop Fetcher**: >90% coverage
- **ESPN Fetcher**: >85% coverage
- **Basketball Reference Fetcher**: >80% coverage

Run coverage analysis:

```bash
python run_tests.py --coverage
# Coverage report will be in htmlcov/index.html
```

## Error Testing Scenarios

The test suite includes comprehensive error scenarios:

### Network Errors
- Connection timeouts
- DNS resolution failures
- Connection refused
- SSL/TLS errors

### HTTP Errors
- 4xx client errors (400, 404, 429, etc.)
- 5xx server errors (500, 502, 503, etc.)
- Rate limiting (429 responses)

### Data Errors
- Invalid JSON responses
- Malformed HTML
- Missing required fields
- Type conversion failures
- Schema validation failures

### API-Specific Errors
- Wehoop API rate limits
- ESPN endpoint changes
- Basketball Reference blocking
- Invalid season formats
- Player/team ID validation

## Performance Testing

### Load Testing
- Concurrent request handling
- Rate limiting under load
- Memory usage with large datasets
- Timeout performance

### Benchmark Testing
- Response time measurements
- Throughput testing
- Concurrent operation performance
- Rate limiter efficiency

## Continuous Integration

The test suite is designed for CI/CD integration:

```yaml
# Example GitHub Actions workflow
- name: Run Data Fetcher Tests
  run: |
    cd backend
    python tests/run_tests.py --fetchers --coverage
    
- name: Upload Coverage
  uses: codecov/codecov-action@v3
  with:
    file: ./htmlcov/coverage.xml
```

## Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   pip install -r tests/requirements-test.txt
   ```

2. **Async Test Failures**
   ```bash
   # Ensure pytest-asyncio is installed
   pip install pytest-asyncio
   ```

3. **Mock Failures**
   ```bash
   # Run with more verbose output
   python run_tests.py --debug
   ```

4. **Timeout Issues**
   ```bash
   # Increase timeout
   export TEST_TIMEOUT=600
   python run_tests.py --fetchers
   ```

### Debug Mode

Run tests with detailed debugging:

```bash
python run_tests.py --debug
pytest test_data_fetchers.py -v -s --log-level=DEBUG
```

### Test Isolation

Each test runs in isolation with proper cleanup:

- Sessions are properly closed
- Temporary files are cleaned up
- Mock states are reset between tests
- Async event loops are properly managed

## Contributing

When adding new tests:

1. **Follow naming conventions**: `test_<functionality>_with_<scenario>`
2. **Use appropriate markers**: `@pytest.mark.asyncio`, `@pytest.mark.slow`, etc.
3. **Mock external dependencies**: Use `unittest.mock` for API calls
4. **Test edge cases**: Include error scenarios and boundary conditions
5. **Document complex tests**: Add docstrings explaining complex scenarios
6. **Update this documentation**: Keep docs current with new tests

### Adding New Fetcher Tests

To test a new fetcher:

1. Create test class inheriting from appropriate base
2. Add configuration and mock fixtures
3. Test initialization and configuration
4. Test each public method with success/error scenarios
5. Add integration tests for workflows
6. Add performance tests if needed

### Test Template

```python
class TestNewFetcher:
    """Test suite for NewFetcher."""
    
    @pytest.fixture
    def new_fetcher(self):
        return NewFetcher(config)
    
    @pytest.mark.asyncio
    async def test_initialization(self, new_fetcher):
        """Test fetcher initialization."""
        assert new_fetcher.config is not None
    
    @pytest.mark.asyncio
    async def test_fetch_data_success(self, new_fetcher, mock_response):
        """Test successful data fetching."""
        with patch('external_api.call') as mock_call:
            mock_call.return_value = mock_response
            result = await new_fetcher.fetch_data()
            assert result is not None
            assert len(result) > 0
    
    @pytest.mark.asyncio
    async def test_fetch_data_error(self, new_fetcher):
        """Test error handling."""
        with patch('external_api.call') as mock_call:
            mock_call.side_effect = Exception("API Error")
            with pytest.raises(Exception):
                await new_fetcher.fetch_data()
```

## Summary

This test suite provides comprehensive coverage of all data fetcher functionality:

- **2,700+ lines** of test code
- **100+ test methods** covering all scenarios
- **Multiple test types**: Unit, Integration, Performance, Edge Cases
- **Complete mocking** of external dependencies
- **Performance testing** with realistic scenarios
- **Error recovery** testing
- **Coverage reporting** and analysis
- **CI/CD ready** with proper configuration

The tests ensure reliability, performance, and maintainability of the data fetching pipeline across all data sources.
