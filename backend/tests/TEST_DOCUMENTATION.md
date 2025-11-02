# WNBA Statistics Calculator - Test Suite Documentation

## Overview

This comprehensive test suite provides extensive coverage for all calculator functions in the WNBA Statistics Calculator module. The tests cover unit tests, integration tests, performance tests, and edge cases with realistic WNBA data.

## Test Categories

### 1. Core Statistical Calculations
- **True Shooting Percentage (TS%)** - Tests shooting efficiency calculations
- **Usage Rate (USG%)** - Tests possession usage calculations
- **Assist Rate (AST%)** - Tests assist rate calculations
- **Rebound Rate (DRB%/ORB%)** - Tests defensive and offensive rebound rates
- **Player Efficiency Rating (PER)** - Tests comprehensive player rating
- **Box Plus/Minus (BPM)** - Tests impact measurement calculations

### 2. Advanced Analytics
- **Potential Assists** - Tests play-by-play parsing for potential assists
- **Hockey Assists** - Tests secondary assist tracking
- **Play Type Categorization** - Tests play classification (transition, pick-and-roll, etc.)

### 3. Data Validation
- **Statistical Validation** - Tests impossible statistics detection
- **Input Validation** - Tests edge cases and error handling
- **Data Type Validation** - Tests various input formats

### 4. Performance & Integration
- **Performance Tests** - Tests with large datasets (1000+ players)
- **Integration Tests** - Tests interaction between calculator functions
- **Async Support** - Tests asynchronous processing capabilities

## Quick Start

### Installation

1. **Install Dependencies:**
   ```bash
   cd /workspace/backend/tests
   pip install -r requirements-test.txt
   ```

2. **Run All Tests:**
   ```bash
   python run_tests.py
   ```

3. **Run Specific Test Types:**
   ```bash
   python run_tests.py --unit           # Unit tests only
   python run_tests.py --performance    # Performance tests only
   python run_tests.py --integration    # Integration tests only
   python run_tests.py --coverage       # With coverage report
   ```

### Using Pytest Directly

```bash
# Run all tests
pytest test_stats_calculator.py -v

# Run specific test class
pytest test_stats_calculator.py::TestTrueShooting -v

# Run specific test method
pytest test_stats_calculator.py::TestTrueShooting::test_calculate_true_shooting_basic -v

# Run with coverage
pytest test_stats_calculator.py --cov=data_pipeline.processors.stats_calculator --cov-report=html

# Run performance tests
pytest test_stats_calculator.py -m performance --benchmark-only

# Run with async support
pytest test_stats_calculator.py -m async_test
```

## Test Fixtures

### Player Statistics Fixtures

The test suite includes realistic WNBA player statistics:

- **Elite Player**: High-scoring wing/forward (A'ja Wilson type)
- **Role Player**: Moderate usage contributor
- **Center**: Paint-focused big player (Breanna Stewart type)
- **Point Guard**: Assist-focused guard (Sue Bird type)

### Sample Data

```python
@pytest.fixture
def elite_player_stats():
    return PlayerStats(
        minutes=35.0,
        field_goals_made=12,
        field_goals_attempted=20,
        three_pointers_made=4,
        three_pointers_attempted=8,
        free_throws_made=7,
        free_throws_attempted=8,
        points=35,
        rebounds=8,
        assists=6,
        turnovers=3,
        steals=2,
        blocks=1,
        personal_fouls=2
    )
```

### Play-by-Play Data

Realistic play-by-play data for testing assist and play type categorization:

```python
@pytest.fixture
def realistic_pbp_data():
    return [
        {
            'quarter': 1, 'time': '11:30', 'play_type': 'pass', 
            'player': 'Sue Bird', 'description': 'Sue Bird passes to Breanna Stewart'
        },
        {
            'quarter': 1, 'time': '11:25', 'play_type': 'miss', 
            'player': 'Breanna Stewart', 'description': 'Breanna Stewart missed three'
        },
        # ... more plays
    ]
```

## Test Data Generators

### TestDataGenerator Class

Provides reproducible test data for consistent testing:

```python
# Generate scaled player stats
player_stats = TestDataGenerator.generate_player_stats(multiplier=2.0)

# Generate play-by-play data
pbp_data = TestDataGenerator.generate_pbp_data(num_plays=20)
```

## Edge Cases Testing

### Numerical Edge Cases
- Zero values (no attempts, no minutes)
- Negative values (should raise errors)
- Extremely large values (overtime minutes, high stats)
- Division by zero scenarios

### Data Validation
- Made > attempted scenarios
- Impossible shooting percentages
- Invalid time values (>48 minutes in regulation)
- Missing required fields

### Performance Edge Cases
- Large datasets (1000+ players)
- Empty datasets
- Concurrent processing

## Integration Tests

### TS% + Usage Rate Integration
Tests the relationship between shooting efficiency and possession usage.

### PER + BPM Integration
Tests consistency between different player rating systems.

### Assist Chain Integration
Tests the flow from potential assists to hockey assists.

## Performance Testing

### Benchmarking

The test suite includes performance benchmarks for:

- **Batch Processing**: 1000+ players in under 5 seconds
- **Single Calculations**: Individual metric calculations
- **Memory Usage**: Efficient handling of large datasets

### Performance Test Example

```python
def test_batch_processing_performance(self, calculator, large_dataset, benchmark):
    def batch_process():
        return calculator.batch_process_players(large_dataset)
    
    result = benchmark.pedantic(batch_process, rounds=5, iterations=1)
    assert len(result) == len(large_dataset)
```

## Async Testing

### Async Support

Tests asynchronous processing capabilities:

```python
@pytest.mark.asyncio
async def test_async_batch_processing(self, calculator, large_dataset):
    async def async_batch_process():
        # Simulate async operations
        results = []
        for chunk in chunks:
            chunk_results = calculator.batch_process_players(chunk)
            results.extend(chunk_results)
            await asyncio.sleep(0.01)  # Simulate async I/O
        return results
    
    results = await async_batch_process()
    assert len(results) == len(large_dataset)
```

## Logging and Debugging

### Comprehensive Logging

All tests include detailed logging for debugging:

```python
logger.info("Testing basic true shooting calculation...")
logger.info(f"✓ Elite shooter TS%: {ts:.3f}")
logger.warning(f"TS% of {ts:.3f} is unusually high/low")
logger.error(f"Error calculating true shooting: {e}")
```

### Debug Mode

Run tests with full debug output:

```bash
python run_tests.py --debug
```

## Coverage Reporting

### Coverage Targets

- **Unit Test Coverage**: >80%
- **Function Coverage**: 100% of public functions
- **Edge Case Coverage**: All identified edge cases

### Coverage Reports

```bash
# Generate HTML coverage report
python run_tests.py --coverage

# View coverage in terminal
pytest test_stats_calculator.py --cov=data_pipeline.processors.stats_calculator --cov-report=term-missing

# Generate XML report for CI/CD
pytest test_stats_calculator.py --cov=data_pipeline.processors.stats_calculator --cov-report=xml
```

## Code Quality

### Linting and Formatting

Run code quality checks:

```bash
python run_tests.py --lint
```

Includes checks for:
- **PEP 8 compliance** (flake8)
- **Code formatting** (black)
- **Import sorting** (isort)
- **Type hints** (mypy - optional)

### Automated Formatting

```bash
# Format code automatically
black test_stats_calculator.py
isort test_stats_calculator.py
```

## Test Report Generation

### HTML Reports

Generate comprehensive HTML test reports:

```bash
python run_tests.py --report
```

Reports include:
- Test results and timing
- Coverage analysis
- Performance benchmarks
- Failure analysis

## Continuous Integration

### GitHub Actions Integration

Example CI workflow:

```yaml
name: Test Suite
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    - name: Install dependencies
      run: |
        pip install -r requirements-test.txt
    - name: Run tests
      run: python run_tests.py --coverage
    - name: Upload coverage
      uses: codecov/codecov-action@v1
```

### Pre-commit Hooks

Example pre-commit configuration:

```yaml
repos:
- repo: local
  hooks:
  - id: tests
    name: Run tests
    entry: python tests/run_tests.py --unit
    language: system
    pass_filenames: false
    always_run: true
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure Python path includes the backend directory
2. **Missing Dependencies**: Run `pip install -r requirements-test.txt`
3. **Slow Performance**: Consider running tests in parallel with `-n auto`
4. **Memory Issues**: Use `--maxfail=1` to stop on first failure

### Debug Commands

```bash
# Run single failing test
pytest test_stats_calculator.py::TestTrueShooting::test_calculate_true_shooting_basic -v -s

# Run with pdb on failure
pytest test_stats_calculator.py --pdb

# Show slowest tests
pytest test_stats_calculator.py --durations=0

# Verbose output
pytest test_stats_calculator.py -vvv
```

## Test Maintenance

### Adding New Tests

1. **Follow naming conventions**: `test_function_name_scenario`
2. **Include comprehensive docstrings**
3. **Add appropriate fixtures**
4. **Test both success and failure cases**
5. **Include realistic data examples**

### Updating Tests

When updating calculator functions:

1. **Update corresponding tests first**
2. **Verify all edge cases still work**
3. **Update fixture data if needed**
4. **Run full test suite**
5. **Update documentation**

## Best Practices

### Test Organization

- **Group related tests in classes**
- **Use descriptive test names**
- **Follow the Arrange-Act-Assert pattern**
- **Keep tests independent**

### Data Management

- **Use fixtures for shared data**
- **Generate test data programmatically**
- **Avoid hardcoded values where possible**
- **Include both valid and invalid data**

### Performance

- **Mark slow tests with `@pytest.mark.performance`**
- **Use appropriate assertions**
- **Clean up resources after tests**
- **Consider parallel execution for large test suites**

## Support and Contributions

### Getting Help

1. Check this documentation
2. Review test output and logs
3. Run debug mode for detailed information
4. Check existing issues and test cases

### Contributing

When contributing new tests:

1. Follow existing patterns and conventions
2. Include comprehensive test coverage
3. Add appropriate documentation
4. Ensure all tests pass
5. Update this documentation if needed

---

**Last Updated**: 2025-10-31  
**Test Suite Version**: 1.0.0  
**Python Version**: 3.9+  
**Dependencies**: See requirements-test.txt