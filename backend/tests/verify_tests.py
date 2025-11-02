#!/usr/bin/env python3
"""
Test Suite Verification Script

This script performs a quick verification that the data fetcher test suite
is properly set up and can run successfully.

Usage:
    python verify_tests.py

Author: WNBA Data Pipeline
Created: 2025-10-31
"""

import sys
import subprocess
from pathlib import Path


def check_imports():
    """Check that all required modules can be imported."""
    print("Checking imports...")
    
    required_modules = [
        "pytest",
        "aiohttp",
        "pandas",
        "beautifulsoup4",
        "asyncio"
    ]
    
    missing_modules = []
    
    for module in required_modules:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError:
            print(f"  ✗ {module} - MISSING")
            missing_modules.append(module)
    
    if missing_modules:
        print(f"\n❌ Missing modules: {', '.join(missing_modules)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    print("✓ All required modules available\n")
    return True


def check_fetcher_imports():
    """Check that fetcher classes can be imported."""
    print("Checking fetcher imports...")
    
    try:
        from app.data_pipeline.fetchers.base_fetcher import BaseFetcher
        print("  ✓ BaseFetcher")
    except ImportError as e:
        print(f"  ✗ BaseFetcher - {e}")
        return False
    
    try:
        from app.data_pipeline.fetchers.wehoop_fetcher import WehoopFetcher
        print("  ✓ WehoopFetcher")
    except ImportError as e:
        print(f"  ✗ WehoopFetcher - {e}")
        return False
    
    try:
        from app.data_pipeline.fetchers.espn_fetcher import ESPNWNBAFetcher
        print("  ✓ ESPNWNBAFetcher")
    except ImportError as e:
        print(f"  ✗ ESPNWNBAFetcher - {e}")
        return False
    
    try:
        from app.data_pipeline.fetchers.bbref_fetcher import BBRefFetcher
        print("  ✓ BBRefFetcher")
    except ImportError as e:
        print(f"  ✗ BBRefFetcher - {e}")
        return False
    
    print("✓ All fetcher classes importable\n")
    return True


def run_quick_test():
    """Run a quick test to verify pytest setup."""
    print("Running quick test...")
    
    cmd = [
        sys.executable, "-m", "pytest",
        "test_data_fetchers.py",
        "-v",
        "-k", "test_fetcher_initialization or test_wehoop_fetcher_initialization",
        "--tb=short",
        "--disable-warnings",
        "-x"  # Stop on first failure
    ]
    
    try:
        result = subprocess.run(
            cmd,
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print("✓ Quick test passed\n")
            return True
        else:
            print("✗ Quick test failed")
            print("STDOUT:", result.stdout[-500:])  # Last 500 chars
            print("STDERR:", result.stderr[-500:])  # Last 500 chars
            return False
            
    except subprocess.TimeoutExpired:
        print("✗ Quick test timed out")
        return False
    except Exception as e:
        print(f"✗ Quick test error: {e}")
        return False


def check_test_structure():
    """Check that test file has proper structure."""
    print("Checking test file structure...")
    
    test_file = Path(__file__).parent / "test_data_fetchers.py"
    
    if not test_file.exists():
        print("✗ test_data_fetchers.py not found")
        return False
    
    content = test_file.read_text()
    
    required_classes = [
        "TestBaseFetcher",
        "TestWehoopFetcher",
        "TestESPNWNBAFetcher",
        "TestBBRefFetcher"
    ]
    
    missing_classes = []
    
    for class_name in required_classes:
        if class_name in content:
            print(f"  ✓ {class_name}")
        else:
            print(f"  ✗ {class_name} - MISSING")
            missing_classes.append(class_name)
    
    if missing_classes:
        print(f"\n❌ Missing test classes: {', '.join(missing_classes)}")
        return False
    
    print("✓ Test file structure looks good\n")
    return True


def main():
    """Main verification function."""
    print("=" * 60)
    print("DATA FETCHER TEST SUITE VERIFICATION")
    print("=" * 60)
    print()
    
    # Change to backend directory
    backend_dir = Path(__file__).parent.parent
    sys.path.insert(0, str(backend_dir))
    
    success = True
    
    # Check imports
    if not check_imports():
        success = False
    
    # Check fetcher imports
    if not check_fetcher_imports():
        success = False
    
    # Check test structure
    if not check_test_structure():
        success = False
    
    # Run quick test
    if not run_quick_test():
        success = False
    
    print("=" * 60)
    
    if success:
        print("✅ ALL CHECKS PASSED!")
        print("\nThe test suite is ready to use.")
        print("\nQuick start:")
        print("  python run_tests.py --fetchers")
        print("  python run_tests.py --wehoop")
        print("  python run_tests.py --coverage")
    else:
        print("❌ SOME CHECKS FAILED!")
        print("\nPlease fix the issues above before running the full test suite.")
    
    print("=" * 60)
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)