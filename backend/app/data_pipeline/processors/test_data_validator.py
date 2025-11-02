"""
Test file for the WNBA Data Validator.

This demonstrates the usage of the data validation module.
"""

from data_validator import (
    DataValidator,
    ValidationConfig,
    ValidationLevel,
    create_strict_validator,
    create_lenient_validator,
    validate_player_quick,
    validate_game_quick
)


def test_player_stats_validation():
    """Test player statistics validation."""
    print("Testing Player Stats Validation...")
    
    # Create validator
    validator = create_lenient_validator()
    
    # Test valid player stats
    valid_stats = {
        'player_name': 'Example Player',
        'season': '2023',
        'games_played': 34,
        'minutes': 28.5,
        'pts': 15.2,
        'reb': 6.8,
        'ast': 4.1,
        'stl': 1.2,
        'blk': 0.8,
        'to': 2.3,
        'pf': 2.1,
        'fg_m': 6.2,
        'fg_a': 12.8,
        'fg_pct': 0.485,  # 48.5%
        'fg_3p_m': 1.8,
        'fg_3p_a': 4.2,
        '3p_pct': 0.429,  # 42.9%
        'ft_m': 1.0,
        'ft_a': 1.2,
        'ft_pct': 0.833   # 83.3%
    }
    
    summary = validator.validate_player_stats(valid_stats)
    print(f"Valid stats - Errors: {summary.errors}, Warnings: {summary.warnings}")
    
    # Test invalid player stats
    invalid_stats = {
        'player_name': 'Problem Player',
        'season': '2023',
        'minutes': 150,  # Impossible
        'pts': 85,       # Unrealistic
        'fg_pct': 1.15,  # Over 100%
        'ast': 25,       # Too many assists
        'stl': -1,       # Negative
    }
    
    summary = validator.validate_player_stats(invalid_stats)
    print(f"Invalid stats - Errors: {summary.errors}, Warnings: {summary.warnings}")
    
    # Generate report
    report = validator.generate_validation_report(summary)
    print("\nValidation Report:")
    print(report)


def test_game_data_validation():
    """Test game data validation."""
    print("\nTesting Game Data Validation...")
    
    validator = create_lenient_validator()
    
    # Test valid game
    valid_game = {
        'game_id': 'G001',
        'home_team': 'Team A',
        'away_team': 'Team B',
        'home_score': 78,
        'away_score': 72,
        'duration_minutes': 125,
        'home_team_stats': {
            'fg_a': 65,
            'fg_m': 32,
            'ft_a': 18,
            'ft_m': 14
        },
        'away_team_stats': {
            'fg_a': 62,
            'fg_m': 29,
            'ft_a': 22,
            'ft_m': 14
        }
    }
    
    summary = validator.validate_game_data(valid_game)
    print(f"Valid game - Errors: {summary.errors}, Warnings: {summary.warnings}")
    
    # Test invalid game
    invalid_game = {
        'game_id': 'G002',
        'home_team': 'Team C',
        'away_team': 'Team D',
        'home_score': -5,    # Negative score
        'away_score': 200,   # Very high score
        'duration_minutes': 45  # Very short game
    }
    
    summary = validator.validate_game_data(invalid_game)
    print(f"Invalid game - Errors: {summary.errors}, Warnings: {summary.warnings}")


def test_season_validation():
    """Test season totals validation."""
    print("\nTesting Season Totals Validation...")
    
    validator = create_lenient_validator()
    
    # Test player career progression
    career_stats = [
        {
            'season': '2021',
            'age': 22,
            'games_played': 32,
            'pts_per_game': 8.5,
            'reb_per_game': 3.2,
            'ast_per_game': 2.1
        },
        {
            'season': '2022',
            'age': 23,
            'games_played': 34,
            'pts_per_game': 12.8,
            'reb_per_game': 4.1,
            'ast_per_game': 3.5,
            'career_total': {
                'games_played': 66,
                'pts_per_game': 10.7,
                'reb_per_game': 3.7,
                'ast_per_game': 2.8
            }
        }
    ]
    
    summary = validator.validate_season_totals(career_stats)
    print(f"Season validation - Errors: {summary.errors}, Warnings: {summary.warnings}")


def test_outlier_detection():
    """Test statistical outlier detection."""
    print("\nTesting Outlier Detection...")
    
    validator = create_lenient_validator()
    
    # Create dataset with outliers
    stats_with_outliers = [
        {'pts': 15, 'reb': 6, 'ast': 4},
        {'pts': 18, 'reb': 7, 'ast': 5},
        {'pts': 16, 'reb': 6, 'ast': 4},
        {'pts': 50, 'reb': 20, 'ast': 15},  # Outlier game
        {'pts': 14, 'reb': 5, 'ast': 3},
        {'pts': 17, 'reb': 8, 'ast': 6}
    ]
    
    summary = validator.detect_statistical_outliers(stats_with_outliers)
    print(f"Outlier detection - Results: {len(summary.results)}")


def test_validation_levels():
    """Test different validation levels."""
    print("\nTesting Validation Levels...")
    
    test_stats = {
        'pts': 35,
        'fg_pct': 0.65,
        'minutes': 42
    }
    
    # Test lenient validation
    lenient_validator = create_lenient_validator()
    lenient_summary = lenient_validator.validate_player_stats(test_stats)
    print(f"Lenient validation - Errors: {lenient_summary.errors}")
    
    # Test strict validation
    strict_validator = create_strict_validator()
    strict_summary = strict_validator.validate_player_stats(test_stats)
    print(f"Strict validation - Errors: {strict_summary.errors}")


def test_quick_validation():
    """Test quick validation functions."""
    print("\nTesting Quick Validation Functions...")
    
    # Test player validation
    valid_player = {'pts': 15, 'reb': 6, 'ast': 4, 'fg_pct': 0.45}
    invalid_player = {'pts': 150, 'fg_pct': 1.5}
    
    print(f"Valid player: {validate_player_quick(valid_player)}")
    print(f"Invalid player: {validate_player_quick(invalid_player)}")
    
    # Test game validation
    valid_game = {'home_score': 78, 'away_score': 72, 'duration_minutes': 120}
    invalid_game = {'home_score': -5, 'away_score': 300, 'duration_minutes': 30}
    
    print(f"Valid game: {validate_game_quick(valid_game)}")
    print(f"Invalid game: {validate_game_quick(invalid_game)}")


def main():
    """Run all tests."""
    print("WNBA Data Validator Test Suite")
    print("=" * 50)
    
    test_player_stats_validation()
    test_game_data_validation()
    test_season_validation()
    test_outlier_detection()
    test_validation_levels()
    test_quick_validation()
    
    print("\n" + "=" * 50)
    print("Test suite completed!")


if __name__ == "__main__":
    main()