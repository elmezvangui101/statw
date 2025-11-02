# Makefile for WNBA Statistics Calculator Test Suite
# Provides easy-to-use commands for running tests

.PHONY: help install test test-unit test-integration test-performance test-coverage lint clean report

# Default target
help:
	@echo "WNBA Statistics Calculator Test Suite"
	@echo "====================================="
	@echo ""
	@echo "Available targets:"
	@echo "  make install        - Install test dependencies"
	@echo "  make test           - Run all tests with coverage"
	@echo "  make test-unit      - Run unit tests only"
	@echo "  make test-integration - Run integration tests only"
	@echo "  make test-performance - Run performance tests only"
	@echo "  make test-async     - Run async tests only"
	@echo "  make test-coverage  - Run tests with detailed coverage report"
	@echo "  make lint           - Run code quality checks"
	@echo "  make format         - Format code with black and isort"
	@echo "  make clean          - Clean up test artifacts"
	@echo "  make report         - Generate HTML test report"
	@echo "  make smoke          - Run smoke tests"
	@echo ""
	@echo "Examples:"
	@echo "  make test                    # Run all tests"
	@echo "  make test-coverage           # Run with coverage"
	@echo "  make lint                    # Check code quality"

# Install dependencies
install:
	@echo "Installing test dependencies..."
	pip install -r requirements-test.txt
	@echo "✓ Dependencies installed"

# Run all tests
test:
	@echo "Running all tests..."
	python run_tests.py

# Run unit tests only
test-unit:
	@echo "Running unit tests..."
	python run_tests.py --unit

# Run integration tests only
test-integration:
	@echo "Running integration tests..."
	python run_tests.py --integration

# Run performance tests only
test-performance:
	@echo "Running performance tests..."
	python run_tests.py --performance

# Run async tests only
test-async:
	@echo "Running async tests..."
	python run_tests.py --async_test

# Run tests with coverage
test-coverage:
	@echo "Running tests with coverage analysis..."
	python run_tests.py --coverage

# Run smoke tests
smoke:
	@echo "Running smoke tests..."
	python run_tests.py --smoke

# Run specific test
test-specific:
	@echo "Running specific test..."
	@read -p "Enter test name pattern: " testname; \
	python run_tests.py --specific "$$testname"

# Run tests with debug output
test-debug:
	@echo "Running tests with debug output..."
	python run_tests.py --debug

# Code quality checks
lint:
	@echo "Running code quality checks..."
	python run_tests.py --lint
	@echo "✓ Code quality checks completed"

# Format code
format:
	@echo "Formatting code..."
	black ../app/data_pipeline/processors/stats_calculator.py
	black test_stats_calculator.py
	isort test_stats_calculator.py
	@echo "✓ Code formatted"

# Generate test report
report:
	@echo "Generating test report..."
	python run_tests.py --report
	@echo "✓ Test report generated"

# Clean up test artifacts
clean:
	@echo "Cleaning up test artifacts..."
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf reports/
	rm -rf coverage.xml
	rm -rf .coverage
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete
	@echo "✓ Cleanup completed"

# Install and run full test suite
install-test: install test

# Run tests in parallel (requires pytest-xdist)
test-parallel:
	@echo "Running tests in parallel..."
	pytest test_stats_calculator.py -n auto --cov=data_pipeline.processors.stats_calculator --cov-report=term-missing
	@echo "✓ Parallel tests completed"

# Continuous integration target
ci-test:
	@echo "Running CI test suite..."
	python run_tests.py --install
	python run_tests.py --lint
	python run_tests.py --coverage
	@echo "✓ CI tests completed"

# Quick development test cycle
dev-test:
	@echo "Running quick development tests..."
	pytest test_stats_calculator.py -x --tb=short -q
	@echo "✓ Quick tests completed"

# Generate coverage badge (for README)
coverage-badge:
	@echo "Generating coverage badge..."
	@if [ -f htmlcov/index.html ]; then \
		echo "Coverage report available at htmlcov/index.html"; \
	else \
		echo "Run 'make test-coverage' first to generate coverage report"; \
	fi

# Show test statistics
test-stats:
	@echo "Test suite statistics:"
	@echo "======================"
	@echo "Test file lines: $$(wc -l < test_stats_calculator.py)"
	@echo "Test classes: $$(grep -c '^class Test' test_stats_calculator.py)"
	@echo "Test methods: $$(grep -c '^    def test_' test_stats_calculator.py)"
	@echo "Test fixtures: $$(grep -c '^@pytest.fixture' test_stats_calculator.py)"
	@echo ""
	@echo "Calculator functions tested:"
	@echo "============================="
	@grep -E 'def (calculate_|categorize_)' ../app/data_pipeline/processors/stats_calculator.py | sed 's/def /✓ /' | sed 's/(.*$$//'

# Benchmark comparison (if benchmarks exist)
benchmark:
	@echo "Running benchmark comparison..."
	pytest test_stats_calculator.py -m performance --benchmark-compare
	@echo "✓ Benchmark comparison completed"

# Development setup
setup-dev:
	@echo "Setting up development environment..."
	pip install -r requirements-test.txt
	pre-commit install
	@echo "✓ Development environment setup completed"

# Validate test data
validate-data:
	@echo "Validating test data..."
	python -c "from test_stats_calculator import TestDataGenerator; print('✓ Test data generator works')"
	python -c "from test_stats_calculator import *; print('✓ All imports work')"
	@echo "✓ Test data validation completed"