"""Run all API tests."""
import sys
import pytest


def main():
    """Run API test suite."""
    args = [
        "tests/test_api_*.py",
        "-v",
        "--tb=short",
        "--color=yes",
    ]
    
    # Add coverage if requested
    if "--coverage" in sys.argv:
        args.extend([
            "--cov=app",
            "--cov-report=html",
            "--cov-report=term",
        ])
    
    # Add specific test file if provided
    if len(sys.argv) > 1 and sys.argv[1].startswith("test_"):
        args = [f"tests/{sys.argv[1]}", "-v", "--tb=short"]
    
    return pytest.main(args)


if __name__ == "__main__":
    sys.exit(main())
