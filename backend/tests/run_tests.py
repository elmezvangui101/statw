#!/usr/bin/env python3
"""
Test Runner for WNBA Statistics Calculator

This script provides easy-to-use commands for running different types of tests
for the statistics calculator module.

Usage:
    python run_tests.py                    # Run all tests
    python run_tests.py --unit            # Run only unit tests
    python run_tests.py --performance     # Run only performance tests
    python run_tests.py --integration     # Run only integration tests
    python run_tests.py --coverage        # Run with coverage report
    python run_tests.py --help            # Show help

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


class TestRunner:
    """Main test runner class."""
    
    def __init__(self):
        self.test_dir = Path(__file__).parent
        self.backend_dir = self.test_dir.parent
        self.root_dir = self.backend_dir.parent
        
    def run_command(self, cmd, description):
        """Run a shell command and handle output."""
        print(f"\n{'='*60}")
        print(f"RUNNING: {description}")
        print(f"COMMAND: {' '.join(cmd)}")
        print('='*60)
        
        try:
            result = subprocess.run(cmd, cwd=self.test_dir, check=True, 
                                  capture_output=False, text=True)
            print(f"✓ {description} completed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ {description} failed with exit code {e.returncode}")
            return False
        except Exception as e:
            print(f"✗ {description} failed with error: {e}")
            return False
    
    def install_dependencies(self):
        """Install test dependencies."""
        requirements_file = self.test_dir / "requirements-test.txt"
        
        if requirements_file.exists():
            print("Installing test dependencies...")
            cmd = [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)]
            return self.run_command(cmd, "Installing test dependencies")
        else:
            print("No requirements file found, skipping dependency installation")
            return True
    
    def run_all_tests(self, coverage=False):
        """Run all tests."""
        cmd = [sys.executable, "-m", "pytest", "-v"]
        
        if coverage:
            cmd.extend([
                "--cov=data_pipeline.processors.stats_calculator",
                "--cov=data_pipeline.processors.shot_chart_processor",
                "--cov=data_pipeline.processors.game_log_processor",
                "--cov=data_pipeline.processors.data_validator",
                "--cov=data_pipeline.processors.play_by_play_analyzer",
                "--cov=data_pipeline.fetchers",
                "--cov-report=term-missing",
                "--cov-report=html:htmlcov",
                "--cov-fail-under=70"
            ])
        
        cmd.extend([
            "--tb=short",
            "--durations=10",
            "--strict-markers",
            "test_stats_calculator.py",
            "test_data_processors.py",
            "test_data_fetchers.py"
        ])
        
        return self.run_command(cmd, "All Tests")
    
    def run_unit_tests(self):
        """Run unit tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "not performance and not integration",
            "--tb=short",
            "test_stats_calculator.py"
        ]
        return self.run_command(cmd, "Unit Tests")
    
    def run_performance_tests(self):
        """Run performance tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "performance",
            "--tb=short",
            "--durations=0",  # Show all durations
            "test_stats_calculator.py"
        ]
        return self.run_command(cmd, "Performance Tests")
    
    def run_integration_tests(self):
        """Run integration tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "integration",
            "--tb=short",
            "test_stats_calculator.py"
        ]
        return self.run_command(cmd, "Integration Tests")
    
    def run_async_tests(self):
        """Run async tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "async_test",
            "--tb=short",
            "test_stats_calculator.py",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Async Tests")
    
    def run_fetcher_tests(self):
        """Run data fetcher tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "not integration and not performance",
            "--tb=short",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Data Fetcher Tests")
    
    def run_processor_tests(self):
        """Run data processor tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "not integration and not performance",
            "--tb=short",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Data Processor Tests")
    
    def run_shot_chart_tests(self):
        """Run shot chart processor tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "shot_chart or ShotChart",
            "--tb=short",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Shot Chart Processor Tests")
    
    def run_game_log_tests(self):
        """Run game log processor tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "game_log or GameLog",
            "--tb=short",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Game Log Processor Tests")
    
    def run_validator_tests(self):
        """Run data validator tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "validator or Validator",
            "--tb=short",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Data Validator Tests")
    
    def run_play_by_play_tests(self):
        """Run play-by-play analyzer tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "play_by_play or PlayByPlay",
            "--tb=short",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Play-by-Play Analyzer Tests")
    
    def run_processor_integration_tests(self):
        """Run data processor integration tests."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "integration",
            "--tb=short",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Data Processor Integration Tests")
    
    def run_processor_performance_tests(self):
        """Run data processor performance tests."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "performance",
            "--tb=short",
            "--durations=0",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Data Processor Performance Tests")
    
    def run_wehoop_tests(self):
        """Run Wehoop fetcher tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "wehoop or Wehoop",
            "--tb=short",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Wehoop Fetcher Tests")
    
    def run_espn_tests(self):
        """Run ESPN fetcher tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "espn or ESPN",
            "--tb=short",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "ESPN Fetcher Tests")
    
    def run_bbref_tests(self):
        """Run Basketball Reference fetcher tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "bbref or BBRef",
            "--tb=short",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Basketball Reference Fetcher Tests")
    
    def run_base_fetcher_tests(self):
        """Run base fetcher tests only."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "base or BaseFetcher",
            "--tb=short",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Base Fetcher Tests")
    
    def run_fetcher_integration_tests(self):
        """Run data fetcher integration tests."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "integration",
            "--tb=short",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Data Fetcher Integration Tests")
    
    def run_fetcher_performance_tests(self):
        """Run data fetcher performance tests."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-m", "performance",
            "--tb=short",
            "--durations=0",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Data Fetcher Performance Tests")
    
    def run_specific_test(self, test_name):
        """Run a specific test."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", test_name,
            "--tb=short",
            "test_stats_calculator.py"
        ]
        return self.run_command(cmd, f"Test: {test_name}")
    
    def run_with_debug(self):
        """Run tests with debug output."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-s",  # Disable output capture
            "--tb=long",
            "--log-level=DEBUG",
            "test_stats_calculator.py"
        ]
        return self.run_command(cmd, "Debug Tests")
    
    def run_coverage_analysis(self):
        """Run comprehensive coverage analysis."""
        cmd = [
            sys.executable, "-m", "pytest",
            "--cov=data_pipeline.processors.stats_calculator",
            "--cov=data_pipeline.processors.shot_chart_processor",
            "--cov=data_pipeline.processors.game_log_processor",
            "--cov=data_pipeline.processors.data_validator",
            "--cov=data_pipeline.processors.play_by_play_analyzer",
            "--cov=data_pipeline.fetchers",
            "--cov-report=term-missing",
            "--cov-report=html:htmlcov",
            "--cov-report=xml:coverage.xml",
            "--cov-fail-under=70",
            "--tb=short",
            "test_stats_calculator.py",
            "test_data_processors.py",
            "test_data_fetchers.py"
        ]
        return self.run_command(cmd, "Coverage Analysis")
    
    def lint_code(self):
        """Run code quality checks."""
        print("Running code quality checks...")
        
        # Check if files exist before linting
        calculator_file = self.backend_dir / "app" / "data_pipeline" / "processors" / "stats_calculator.py"
        test_file = self.test_dir / "test_stats_calculator.py"
        
        success = True
        
        if calculator_file.exists():
            cmd = [sys.executable, "-m", "flake8", str(calculator_file)]
            if not self.run_command(cmd, "Linting calculator module"):
                success = False
        else:
            print("Calculator module not found, skipping lint")
        
        if test_file.exists():
            cmd = [sys.executable, "-m", "flake8", str(test_file)]
            if not self.run_command(cmd, "Linting test module"):
                success = False
        
        # Format check
        if calculator_file.exists():
            cmd = [sys.executable, "-m", "black", "--check", str(calculator_file)]
            if not self.run_command(cmd, "Black format check (calculator)"):
                success = False
        
        if test_file.exists():
            cmd = [sys.executable, "-m", "black", "--check", str(test_file)]
            if not self.run_command(cmd, "Black format check (tests)"):
                success = False
        
        return success
    
    def generate_test_report(self):
        """Generate comprehensive test report."""
        print("Generating test report...")
        
        cmd = [
            sys.executable, "-m", "pytest",
            "--html=reports/test_report.html",
            "--self-contained-html",
            "--cov=data_pipeline.processors.stats_calculator",
            "--cov=data_pipeline.processors.shot_chart_processor",
            "--cov=data_pipeline.processors.game_log_processor",
            "--cov=data_pipeline.processors.data_validator",
            "--cov=data_pipeline.processors.play_by_play_analyzer",
            "--cov=data_pipeline.fetchers",
            "--cov-report=html:reports/coverage_html",
            "--tb=short",
            "test_stats_calculator.py",
            "test_data_processors.py",
            "test_data_fetchers.py"
        ]
        
        # Create reports directory
        reports_dir = self.test_dir / "reports"
        reports_dir.mkdir(exist_ok=True)
        
        return self.run_command(cmd, "Test Report Generation")
    
    def run_smoke_tests(self):
        """Run smoke tests to verify basic functionality."""
        cmd = [
            sys.executable, "-m", "pytest", "-v",
            "-k", "test_calculate_true_shooting_basic or test_calculate_per_basic or test_basic_processing",
            "--tb=short",
            "test_stats_calculator.py",
            "test_data_processors.py"
        ]
        return self.run_command(cmd, "Smoke Tests")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Test Runner for WNBA Statistics Calculator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py                    # Run all tests
  python run_tests.py --unit            # Run unit tests only
  python run_tests.py --performance     # Run performance tests only
  python run_tests.py --integration     # Run integration tests only
  python run_tests.py --coverage        # Run with coverage report
  python run_tests.py --smoke           # Run smoke tests
  python run_tests.py --fetchers        # Run data fetcher tests only
  python run_tests.py --wehoop          # Run Wehoop fetcher tests only
  python run_tests.py --espn            # Run ESPN fetcher tests only
  python run_tests.py --bbref           # Run Basketball Reference tests only
  python run_tests.py --base-fetcher    # Run base fetcher tests only
  python run_tests.py --fetcher-integration  # Run fetcher integration tests
  python run_tests.py --fetcher-performance  # Run fetcher performance tests
  python run_tests.py --processors      # Run data processor tests only
  python run_tests.py --shot-chart      # Run shot chart processor tests only
  python run_tests.py --game-log        # Run game log processor tests only
  python run_tests.py --validator       # Run data validator tests only
  python run_tests.py --play-by-play    # Run play-by-play analyzer tests only
  python run_tests.py --processor-integration  # Run processor integration tests
  python run_tests.py --processor-performance  # Run processor performance tests
  python run_tests.py --lint            # Run code quality checks
  python run_tests.py --debug           # Run with debug output
  python run_tests.py --report          # Generate test report
  python run_tests.py --install         # Install dependencies only
        """
    )
    
    # Test type arguments
    parser.add_argument('--unit', action='store_true',
                       help='Run unit tests only')
    parser.add_argument('--performance', action='store_true',
                       help='Run performance tests only')
    parser.add_argument('--integration', action='store_true',
                       help='Run integration tests only')
    parser.add_argument('--async_test', action='store_true',
                       help='Run async tests only')
    parser.add_argument('--smoke', action='store_true',
                       help='Run smoke tests only')
    
    # Fetcher-specific arguments
    parser.add_argument('--fetchers', action='store_true',
                       help='Run data fetcher tests only')
    parser.add_argument('--wehoop', action='store_true',
                       help='Run Wehoop fetcher tests only')
    parser.add_argument('--espn', action='store_true',
                       help='Run ESPN fetcher tests only')
    parser.add_argument('--bbref', action='store_true',
                       help='Run Basketball Reference fetcher tests only')
    parser.add_argument('--base-fetcher', action='store_true',
                       help='Run base fetcher tests only')
    parser.add_argument('--fetcher-integration', action='store_true',
                       help='Run data fetcher integration tests only')
    parser.add_argument('--fetcher-performance', action='store_true',
                       help='Run data fetcher performance tests only')
    
    # Processor-specific arguments
    parser.add_argument('--processors', action='store_true',
                       help='Run data processor tests only')
    parser.add_argument('--shot-chart', action='store_true',
                       help='Run shot chart processor tests only')
    parser.add_argument('--game-log', action='store_true',
                       help='Run game log processor tests only')
    parser.add_argument('--validator', action='store_true',
                       help='Run data validator tests only')
    parser.add_argument('--play-by-play', action='store_true',
                       help='Run play-by-play analyzer tests only')
    parser.add_argument('--processor-integration', action='store_true',
                       help='Run data processor integration tests only')
    parser.add_argument('--processor-performance', action='store_true',
                       help='Run data processor performance tests only')
    
    # Output options
    parser.add_argument('--coverage', action='store_true',
                       help='Run with coverage analysis')
    parser.add_argument('--report', action='store_true',
                       help='Generate comprehensive test report')
    parser.add_argument('--debug', action='store_true',
                       help='Run with debug output')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    
    # Utility options
    parser.add_argument('--install', action='store_true',
                       help='Install test dependencies only')
    parser.add_argument('--lint', action='store_true',
                       help='Run code quality checks only')
    parser.add_argument('--specific', type=str,
                       help='Run specific test (use test name pattern)')
    
    args = parser.parse_args()
    
    # Initialize test runner
    runner = TestRunner()
    
    print("WNBA STATISTICS CALCULATOR - TEST RUNNER")
    print("=" * 50)
    
    success = True
    
    # Handle install option
    if args.install:
        success = runner.install_dependencies()
        sys.exit(0 if success else 1)
    
    # Install dependencies
    if not runner.install_dependencies():
        print("Failed to install dependencies")
        sys.exit(1)
    
    # Handle lint option
    if args.lint:
        success = runner.lint_code()
        sys.exit(0 if success else 1)
    
    # Handle specific test option
    if args.specific:
        success = runner.run_specific_test(args.specific)
        sys.exit(0 if success else 1)
    
    # Run tests based on arguments
    if args.unit:
        success = runner.run_unit_tests()
    elif args.performance:
        success = runner.run_performance_tests()
    elif args.integration:
        success = runner.run_integration_tests()
    elif args.async_test:
        success = runner.run_async_tests()
    elif args.smoke:
        success = runner.run_smoke_tests()
    elif args.fetchers:
        success = runner.run_fetcher_tests()
    elif args.wehoop:
        success = runner.run_wehoop_tests()
    elif args.espn:
        success = runner.run_espn_tests()
    elif args.bbref:
        success = runner.run_bbref_tests()
    elif args.base_fetcher:
        success = runner.run_base_fetcher_tests()
    elif args.fetcher_integration:
        success = runner.run_fetcher_integration_tests()
    elif args.fetcher_performance:
        success = runner.run_fetcher_performance_tests()
    elif args.processors:
        success = runner.run_processor_tests()
    elif args.shot_chart:
        success = runner.run_shot_chart_tests()
    elif args.game_log:
        success = runner.run_game_log_tests()
    elif args.validator:
        success = runner.run_validator_tests()
    elif args.play_by_play:
        success = runner.run_play_by_play_tests()
    elif args.processor_integration:
        success = runner.run_processor_integration_tests()
    elif args.processor_performance:
        success = runner.run_processor_performance_tests()
    elif args.debug:
        success = runner.run_with_debug()
    elif args.coverage:
        success = runner.run_coverage_analysis()
    elif args.report:
        success = runner.generate_test_report()
    else:
        # Run all tests by default
        success = runner.run_all_tests(coverage=True)
    
    # Print summary
    print("\n" + "=" * 60)
    if success:
        print("✓ ALL TESTS COMPLETED SUCCESSFULLY!")
    else:
        print("✗ SOME TESTS FAILED!")
    print("=" * 60)
    
    # Show coverage report if generated
    if args.coverage and success:
        coverage_html = Path("htmlcov/index.html")
        if coverage_html.exists():
            print(f"\nCoverage report available at: {coverage_html.absolute()}")
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()