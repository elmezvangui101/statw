#!/usr/bin/env python3
"""
Test Runner Script for WNBA Data Pipeline Integration Tests

This script provides easy execution of integration tests with various
configuration options and reporting capabilities.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_tests(test_pattern=None, verbose=False, markers=None, output_dir="test_reports"):
    """Run integration tests with specified options."""
    
    # Base command
    cmd = ["python", "-m", "pytest"]
    
    # Test file
    test_file = Path(__file__).parent / "test_integration.py"
    cmd.append(str(test_file))
    
    # Test pattern (specific test class or method)
    if test_pattern:
        cmd.append(f"-k {test_pattern}")
    
    # Verbosity
    if verbose:
        cmd.append("-v")
        cmd.append("--tb=short")
        cmd.append("--capture=no")
    else:
        cmd.append("-q")
    
    # Markers
    if markers:
        for marker in markers:
            cmd.append(f"-m {marker}")
    
    # Output directory for reports
    os.makedirs(output_dir, exist_ok=True)
    
    # HTML report
    cmd.append(f"--html={output_dir}/report.html")
    cmd.append("--self-contained-html")
    
    # JSON report
    cmd.append(f"--json-report")
    cmd.append(f"--json-report-file={output_dir}/report.json")
    
    # Coverage report
    cmd.append("--cov=app")
    cmd.append("--cov-report=html")
    cmd.append("--cov-report=xml")
    
    # Timeout
    cmd.append("--timeout=600")
    
    # Parallel execution (if pytest-xdist is available)
    try:
        import pytest_xdist
        cmd.extend(["-n", "auto"])
    except ImportError:
        pass
    
    print("=" * 80)
    print("WNBA Data Pipeline Integration Test Suite")
    print("=" * 80)
    print(f"Command: {' '.join(cmd)}")
    print("=" * 80)
    
    # Execute tests
    result = subprocess.run(cmd, capture_output=not verbose, text=True)
    
    if not verbose:
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
    
    return result.returncode


def main():
    """Main test runner."""
    parser = argparse.ArgumentParser(
        description="Run WNBA Data Pipeline Integration Tests",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run all integration tests
  python run_tests.py
  
  # Run specific test class
  python run_tests.py --pattern "TestFullPipelineExecution"
  
  # Run performance tests only
  python run_tests.py --markers performance
  
  # Run with verbose output
  python run_tests.py --verbose
  
  # Run specific test method
  python run_tests.py --pattern "test_full_pipeline_execution_success"
        """
    )
    
    parser.add_argument(
        "--pattern",
        help="Test pattern to match (class or method name)",
        default=None
    )
    
    parser.add_argument(
        "--markers",
        nargs="+",
        help="Test markers to filter tests",
        choices=[
            "integration",
            "performance", 
            "stress",
            "slow"
        ],
        default=None
    )
    
    parser.add_argument(
        "--verbose", "-v",
        help="Verbose output",
        action="store_true"
    )
    
    parser.add_argument(
        "--output-dir", "-o",
        help="Output directory for test reports",
        default="test_reports"
    )
    
    parser.add_argument(
        "--coverage",
        help="Generate coverage report",
        action="store_true"
    )
    
    parser.add_argument(
        "--benchmark",
        help="Run performance benchmarks only",
        action="store_true"
    )
    
    args = parser.parse_args()
    
    # Set markers
    markers = args.markers or []
    if args.benchmark:
        markers.append("performance")
    
    # Run tests
    exit_code = run_tests(
        test_pattern=args.pattern,
        verbose=args.verbose,
        markers=markers,
        output_dir=args.output_dir
    )
    
    # Print summary
    print("\n" + "=" * 80)
    if exit_code == 0:
        print("✅ All tests passed successfully!")
    else:
        print("❌ Some tests failed. Check the reports for details.")
    
    print(f"📊 Reports generated in: {args.output_dir}/")
    print("=" * 80)
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
