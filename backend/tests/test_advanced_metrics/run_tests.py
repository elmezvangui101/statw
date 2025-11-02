#!/usr/bin/env python3
"""
Test Runner for Advanced Basketball Metrics Testing Suite

This script provides a comprehensive test runner for all advanced metrics tests
including unit tests, integration tests, edge cases, and performance benchmarks.

Usage:
    python run_advanced_metrics_tests.py --help
    python run_advanced_metrics_tests.py --all
    python run_advanced_metrics_tests.py --unit
    python run_advanced_metrics_tests.py --integration
    python run_advanced_metrics_tests.py --edge-cases
    python run_advanced_metrics_tests.py --performance
    python run_advanced_metrics_tests.py --coverage

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import os
import sys
import argparse
import subprocess
import time
import json
from typing import Dict, List, Optional
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AdvancedMetricsTestRunner:
    """Comprehensive test runner for advanced metrics suite."""
    
    def __init__(self, test_dir: str = None):
        self.test_dir = test_dir or os.path.dirname(os.path.abspath(__file__))
        self.test_files = {
            'unit': 'test_algorithms_comprehensive.py',
            'edge_cases': 'test_edge_cases.py', 
            'integration': 'test_integration.py',
            'performance': 'test_performance.py'
        }
        
        # Test result tracking
        self.results = {}
        
    def run_command(self, cmd: List[str], description: str) -> Dict:
        """Run a command and capture results."""
        logger.info(f"Running: {description}")
        logger.info(f"Command: {' '.join(cmd)}")
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.test_dir
            )
            
            execution_time = time.time() - start_time
            
            # Parse test results
            test_summary = self._parse_test_output(result.stdout)
            
            return {
                'success': result.returncode == 0,
                'execution_time': execution_time,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'test_summary': test_summary
            }
            
        except Exception as e:
            logger.error(f"Error running command: {e}")
            return {
                'success': False,
                'execution_time': time.time() - start_time,
                'error': str(e),
                'test_summary': {}
            }
    
    def _parse_test_output(self, output: str) -> Dict:
        """Parse pytest output to extract test summary."""
        summary = {
            'tests_run': 0,
            'passed': 0,
            'failed': 0,
            'errors': 0,
            'skipped': 0,
            'warnings': 0
        }
        
        lines = output.split('\n')
        for line in lines:
            line = line.strip()
            
            # Parse pytest summary line
            if 'passed' in line and 'failed' in line:
                # Example: "3 passed, 1 failed in 2.34s"
                parts = line.replace(',', '').split()
                for i, part in enumerate(parts):
                    if part == 'passed':
                        try:
                            summary['passed'] = int(parts[i-1])
                        except (ValueError, IndexError):
                            pass
                    elif part == 'failed':
                        try:
                            summary['failed'] = int(parts[i-1])
                        except (ValueError, IndexError):
                            pass
                    elif part == 'errors':
                        try:
                            summary['errors'] = int(parts[i-1])
                        except (ValueError, IndexError):
                            pass
                    elif part == 'skipped':
                        try:
                            summary['skipped'] = int(parts[i-1])
                        except (ValueError, IndexError):
                            pass
            elif '===' in line and 'warnings' in line:
                # Example: "=== warnings ==="
                try:
                    warning_count = int(parts[i+1]) if 'warnings' in line else 0
                    summary['warnings'] = warning_count
                except (ValueError, IndexError):
                    pass
        
        summary['tests_run'] = (summary['passed'] + summary['failed'] + 
                               summary['errors'] + summary['skipped'])
        
        return summary
    
    def run_unit_tests(self) -> Dict:
        """Run unit tests for all algorithms."""
        cmd = [
            sys.executable, "-m", "pytest",
            self.test_files['unit'],
            "-v",
            "--tb=short",
            "--disable-warnings",
            "-m", "unit"
        ]
        
        return self.run_command(cmd, "Unit Tests (Algorithms)")
    
    def run_edge_case_tests(self) -> Dict:
        """Run edge case tests."""
        cmd = [
            sys.executable, "-m", "pytest",
            self.test_files['edge_cases'],
            "-v", 
            "--tb=short",
            "--disable-warnings",
            "-m", "edge_case or not performance"
        ]
        
        return self.run_command(cmd, "Edge Case Tests")
    
    def run_integration_tests(self) -> Dict:
        """Run integration tests."""
        cmd = [
            sys.executable, "-m", "pytest", 
            self.test_files['integration'],
            "-v",
            "--tb=short", 
            "--disable-warnings",
            "-m", "integration or async_test"
        ]
        
        return self.run_command(cmd, "Integration Tests")
    
    def run_performance_tests(self) -> Dict:
        """Run performance tests."""
        cmd = [
            sys.executable, "-m", "pytest",
            self.test_files['performance'],
            "-v",
            "--tb=short",
            "--disable-warnings", 
            "-m", "performance"
        ]
        
        return self.run_command(cmd, "Performance Tests")
    
    def run_all_tests(self) -> Dict:
        """Run all test categories."""
        results = {}
        
        # Run unit tests
        results['unit'] = self.run_unit_tests()
        
        # Run edge case tests  
        results['edge_cases'] = self.run_edge_case_tests()
        
        # Run integration tests
        results['integration'] = self.run_integration_tests()
        
        # Run performance tests
        results['performance'] = self.run_performance_tests()
        
        return results
    
    def run_coverage_analysis(self) -> Dict:
        """Run tests with coverage analysis."""
        cmd = [
            sys.executable, "-m", "pytest",
            os.path.join(self.test_dir, "test_algorithms_comprehensive.py"),
            os.path.join(self.test_dir, "test_edge_cases.py"),
            os.path.join(self.test_dir, "test_integration.py"), 
            "-v",
            "--tb=short",
            "--cov=data_pipeline.processors.stats_calculator",
            "--cov-report=term-missing:skip-covered",
            "--cov-report=html:htmlcov",
            "--cov-report=xml:coverage.xml",
            "--cov-fail-under=90",
            "--disable-warnings"
        ]
        
        return self.run_command(cmd, "Coverage Analysis")
    
    def run_quick_validation(self) -> Dict:
        """Run quick validation tests."""
        cmd = [
            sys.executable, "-m", "pytest",
            os.path.join(self.test_dir, "test_algorithms_comprehensive.py"),
            "-v",
            "--tb=short",
            "--disable-warnings",
            "-x",  # Stop on first failure
            "-q"   # Quiet mode
        ]
        
        return self.run_command(cmd, "Quick Validation")
    
    def generate_test_report(self, results: Dict) -> str:
        """Generate comprehensive test report."""
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("ADVANCED METRICS - COMPREHENSIVE TEST REPORT")
        report_lines.append("=" * 80)
        report_lines.append("")
        
        # Summary statistics
        total_tests = 0
        total_passed = 0
        total_failed = 0
        total_time = 0
        
        for category, result in results.items():
            if 'test_summary' in result:
                summary = result['test_summary']
                total_tests += summary.get('tests_run', 0)
                total_passed += summary.get('passed', 0)
                total_failed += summary.get('failed', 0)
                total_time += result.get('execution_time', 0)
        
        report_lines.append(f"📊 TEST SUMMARY:")
        report_lines.append(f"   Total Tests Run: {total_tests}")
        report_lines.append(f"   Passed: {total_passed} ({total_passed/max(total_tests,1)*100:.1f}%)")
        report_lines.append(f"   Failed: {total_failed} ({total_failed/max(total_tests,1)*100:.1f}%)")
        report_lines.append(f"   Total Time: {total_time:.2f}s")
        report_lines.append("")
        
        # Detailed results by category
        for category, result in results.items():
            report_lines.append(f"🔍 {category.upper().replace('_', ' ')} TESTS:")
            
            if 'test_summary' in result:
                summary = result['test_summary']
                report_lines.append(f"   Tests: {summary.get('tests_run', 0)}")
                report_lines.append(f"   Passed: {summary.get('passed', 0)}")
                report_lines.append(f"   Failed: {summary.get('failed', 0)}")
                report_lines.append(f"   Errors: {summary.get('errors', 0)}")
                report_lines.append(f"   Skipped: {summary.get('skipped', 0)}")
                report_lines.append(f"   Time: {result.get('execution_time', 0):.2f}s")
                
                if result['success']:
                    report_lines.append(f"   Status: ✅ PASSED")
                else:
                    report_lines.append(f"   Status: ❌ FAILED")
                    if result.get('stderr'):
                        report_lines.append(f"   Error: {result['stderr'][:100]}...")
            else:
                report_lines.append(f"   Status: ❌ NO RESULTS")
            
            report_lines.append("")
        
        # Test categories covered
        report_lines.append("🎯 ALGORITHMS TESTED:")
        algorithms = [
            "True Shooting Percentage (TS%)",
            "Usage Rate (USG%)", 
            "Assist Rate (AST%)",
            "Rebound Rate (DRB%/ORB%)",
            "Player Efficiency Rating (PER)",
            "Box Plus/Minus (BPM)",
            "Potential Assists",
            "Hockey Assists (Secondary Assists)",
            "Play Type Categorization"
        ]
        for algorithm in algorithms:
            report_lines.append(f"   ✓ {algorithm}")
        report_lines.append("")
        
        # Coverage areas
        report_lines.append("📋 COVERAGE AREAS:")
        coverage_areas = [
            "Unit Tests - Individual algorithm validation",
            "Integration Tests - Cross-algorithm consistency",
            "Edge Case Tests - Boundary conditions and error handling", 
            "Performance Tests - Large dataset and concurrent processing",
            "Realistic Data Tests - WNBA player profiles and scenarios",
            "Database Integration Tests - Async processing and caching",
            "Error Condition Tests - Invalid data and failure scenarios"
        ]
        for area in coverage_areas:
            report_lines.append(f"   ✓ {area}")
        report_lines.append("")
        
        # Performance targets
        report_lines.append("⚡ PERFORMANCE TARGETS:")
        targets = [
            "Process 1000+ player calculations in <5 seconds",
            "Handle 1000+ play-by-play entries efficiently", 
            "Concurrent processing with 4+ worker threads",
            "Memory usage increase <100MB for large datasets",
            "Edge case handling with <1ms overhead",
            "Database integration with <100ms latency",
            "Redis caching with 95%+ hit rate"
        ]
        for target in targets:
            report_lines.append(f"   ✓ {target}")
        report_lines.append("")
        
        report_lines.append("=" * 80)
        
        return "\n".join(report_lines)
    
    def save_results(self, results: Dict, filename: str = "test_results.json"):
        """Save test results to JSON file."""
        # Convert non-serializable items
        serializable_results = {}
        for category, result in results.items():
            serializable_results[category] = {
                'success': result.get('success', False),
                'execution_time': result.get('execution_time', 0),
                'return_code': result.get('return_code', -1),
                'test_summary': result.get('test_summary', {})
            }
            if result.get('error'):
                serializable_results[category]['error'] = result['error']
        
        with open(filename, 'w') as f:
            json.dump(serializable_results, f, indent=2)
        
        logger.info(f"Test results saved to {filename}")


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(
        description="Advanced Metrics Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s --all              # Run all tests
    %(prog)s --unit             # Run unit tests only
    %(prog)s --integration      # Run integration tests only
    %(prog)s --edge-cases       # Run edge case tests only
    %(prog)s --performance      # Run performance tests only
    %(prog)s --coverage         # Run with coverage analysis
    %(prog)s --quick            # Quick validation test
        """
    )
    
    parser.add_argument('--all', action='store_true',
                       help='Run all test categories')
    parser.add_argument('--unit', action='store_true',
                       help='Run unit tests')
    parser.add_argument('--integration', action='store_true', 
                       help='Run integration tests')
    parser.add_argument('--edge-cases', action='store_true',
                       help='Run edge case tests')
    parser.add_argument('--performance', action='store_true',
                       help='Run performance tests')
    parser.add_argument('--coverage', action='store_true',
                       help='Run with coverage analysis')
    parser.add_argument('--quick', action='store_true',
                       help='Quick validation test')
    parser.add_argument('--output', type=str, default='test_results.json',
                       help='Output file for results (default: test_results.json)')
    parser.add_argument('--report', type=str, default='test_report.txt',
                       help='Output file for report (default: test_report.txt)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    
    args = parser.parse_args()
    
    # Create test runner
    runner = AdvancedMetricsTestRunner()
    
    # Determine what tests to run
    if not any([args.all, args.unit, args.integration, args.edge_cases, 
                args.performance, args.coverage, args.quick]):
        parser.print_help()
        return 1
    
    results = {}
    overall_success = True
    
    try:
        # Run requested tests
        if args.all or args.unit:
            results['unit'] = runner.run_unit_tests()
            overall_success &= results['unit']['success']
        
        if args.all or args.edge_cases:
            results['edge_cases'] = runner.run_edge_case_tests()
            overall_success &= results['edge_cases']['success']
        
        if args.all or args.integration:
            results['integration'] = runner.run_integration_tests()
            overall_success &= results['integration']['success']
        
        if args.all or args.performance:
            results['performance'] = runner.run_performance_tests()
            overall_success &= results['performance']['success']
        
        if args.coverage:
            results['coverage'] = runner.run_coverage_analysis()
            overall_success &= results['coverage']['success']
        
        if args.quick:
            results['quick'] = runner.run_quick_validation()
            overall_success &= results['quick']['success']
        
        # Generate and save report
        if results:
            report = runner.generate_test_report(results)
            
            # Save report
            with open(args.report, 'w') as f:
                f.write(report)
            
            # Print report to console
            print(report)
            
            # Save detailed results
            runner.save_results(results, args.output)
            
            # Print summary
            print(f"\n📁 Results saved:")
            print(f"   Report: {args.report}")
            print(f"   Data: {args.output}")
            
            if overall_success:
                print(f"\n✅ All tests PASSED!")
                return 0
            else:
                print(f"\n❌ Some tests FAILED!")
                return 1
        else:
            print("No tests were run.")
            return 1
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user.")
        return 1
    except Exception as e:
        logger.error(f"Error running tests: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
