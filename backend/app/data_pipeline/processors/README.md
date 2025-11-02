# WNBA Data Pipeline - Processors

This module contains data processing components for the WNBA statistics pipeline, with a focus on comprehensive data validation and quality checks.

## Overview

The `processors` package provides robust data validation for WNBA basketball statistics, ensuring data quality through business rule validation, statistical outlier detection, and consistency checks.

## Core Components

### DataValidator

The main `DataValidator` class provides comprehensive validation capabilities:

```python
from processors import DataValidator, ValidationConfig, ValidationLevel

# Basic usage
validator = DataValidator()
summary = validator.validate_player_stats(player_stats)

# Advanced configuration
config = ValidationConfig(
    level=ValidationLevel.STRICT,
    enable_business_rules=True,
    enable_outlier_detection=True
)
validator = DataValidator(config)
```

## Key Features

### 1. Player Statistics Validation

Validates individual player statistics for:

- **Shooting Percentages**: FG%, 3P%, FT% must be between 0-100%
- **Points Consistency**: Points cannot exceed theoretical maximum based on attempts
- **Assists Logic**: Assists cannot exceed reasonable ratio to field goals made
- **Defensive Stats**: Steals + Blocks must be realistic compared to possessions
- **Minutes Played**: Cannot exceed game duration
- **Negative Values**: All statistics must be non-negative

```python
# Validate player stats
player_stats = {
    'pts': 15.2,
    'reb': 6.8,
    'ast': 4.1,
    'fg_pct': 0.485,
    'minutes': 28.5
}

summary = validator.validate_player_stats(player_stats)
print(f"Validation passed: {summary.errors == 0}")
```

### 2. Game Data Validation

Validates game-level consistency:

- **Final Scores**: Must be reasonable for WNBA (typically 120-200 total points)
- **Game Duration**: Must make sense (90-300 minutes)
- **Team Stats**: Must sum to reasonable game totals
- **No Negative Values**: All game statistics must be positive

```python
# Validate game data
game_info = {
    'home_score': 78,
    'away_score': 72,
    'duration_minutes': 125,
    'home_team_stats': {'fg_a': 65, 'ft_a': 18},
    'away_team_stats': {'fg_a': 62, 'ft_a': 22}
}

summary = validator.validate_game_data(game_info)
```

### 3. Season Totals Validation

Cross-season validation for career consistency:

- **Age Progression**: Ages must increase logically between seasons
- **Career Totals**: Must match sum of individual seasons
- **Performance Trends**: Checks for impossible improvement/decline patterns

```python
# Validate career progression
career_stats = [
    {'season': '2021', 'age': 22, 'pts_per_game': 8.5},
    {'season': '2022', 'age': 23, 'pts_per_game': 12.8},
    {'season': '2023', 'age': 24, 'pts_per_game': 15.2}
]

summary = validator.validate_season_totals(career_stats)
```

### 4. Statistical Outlier Detection

Identifies unusual patterns:

- **Z-Score Outliers**: Detects values beyond configurable threshold
- **Unusual Streaks**: Identifies suspiciously regular patterns
- **Performance Inconsistencies**: Flags dramatic changes in related stats

```python
# Detect outliers in dataset
stats_list = [
    {'pts': 15, 'reb': 6}, {'pts': 18, 'reb': 7},
    {'pts': 50, 'reb': 20},  # Outlier
    {'pts': 14, 'reb': 5}
]

summary = validator.detect_statistical_outliers(stats_list)
```

## Validation Levels

### Lenient Validation
- Allows more variation in statistics
- Only flags critical errors
- Suitable for preliminary data review

### Normal Validation (Default)
- Standard business rules
- Balanced sensitivity
- Recommended for most use cases

### Strict Validation
- More restrictive thresholds
- Flags potential issues early
- Suitable for quality-critical applications

```python
# Quick validators
from processors import create_strict_validator, create_lenient_validator

strict_validator = create_strict_validator()
lenient_validator = create_lenient_validator()
```

## Quick Validation Functions

For simple checks, use the convenience functions:

```python
from processors import validate_player_quick, validate_game_quick

# Quick player validation
if validate_player_quick(player_stats):
    print("Player stats look good")

# Quick game validation
if validate_game_quick(game_info):
    print("Game data is valid")
```

## Configuration Options

Customize validation behavior with `ValidationConfig`:

```python
from processors import ValidationConfig, ValidationLevel

config = ValidationConfig(
    level=ValidationLevel.STRICT,
    enable_business_rules=True,
    enable_outlier_detection=True,
    enable_performance_optimization=True,
    statistical_thresholds={
        'max_points_per_game': 45,
        'z_score_outlier': 2.5
    },
    business_rule_limits={
        'max_possessions_per_game': 100,
        'season_games': 36
    },
    custom_rules={
        'my_custom_rule': my_validation_function
    }
)

validator = DataValidator(config)
```

## Reports and Suggestions

### Generate Validation Reports

```python
# Detailed validation report
report = validator.generate_validation_report(summary)
print(report)
```

### Data Correction Suggestions

```python
# Get correction suggestions
corrections = validator.suggest_data_corrections(stats_dict, summary)
for correction in corrections:
    print(f"Fix {correction['field']}: {correction['suggestion']}")
```

## Performance Optimization

For large datasets, use optimized batch processing:

```python
# Batch validation for large datasets
large_dataset = [player_stats_list1, player_stats_list2, ...]
summary = validator.optimize_for_large_datasets(large_dataset)
```

## Error Handling

The validator provides detailed error information:

```python
for result in summary.results:
    if not result.is_valid:
        print(f"Error: {result.message}")
        print(f"Suggestion: {result.suggestion}")
        if result.data_value:
            print(f"Problematic value: {result.data_value}")
```

## Custom Validation Rules

Add your own validation rules:

```python
def custom_age_validation(stats):
    age = stats.get('age')
    if age and age < 18:
        return ValidationResult(
            is_valid=False,
            category=ValidationCategory.BUSINESS_LOGIC,
            rule_name="too_young",
            message="Player too young for WNBA",
            severity="error"
        )
    return ValidationResult(
        is_valid=True,
        category=ValidationCategory.BUSINESS_LOGIC,
        rule_name="age_ok",
        message="Age validation passed",
        severity="info"
    )

config = ValidationConfig(custom_rules={'age_check': custom_age_validation})
```

## Testing

Run the test suite to verify functionality:

```bash
cd processors/
python test_data_validator.py
```

## Best Practices

1. **Choose Appropriate Validation Level**: Use strict for critical applications, lenient for exploratory analysis
2. **Review Suggestions**: Always check correction suggestions for invalid data
3. **Batch Processing**: Use optimized methods for large datasets
4. **Custom Rules**: Implement domain-specific validation rules as needed
5. **Regular Validation**: Integrate validation into your data pipeline

## Example Usage in Pipeline

```python
# In your data processing pipeline
from processors import DataValidator, create_lenient_validator

def process_player_data(raw_stats):
    validator = create_lenient_validator()
    
    # Validate data
    summary = validator.validate_player_stats(raw_stats)
    
    if summary.errors > 0:
        # Log validation issues
        logger.warning(f"Validation errors: {summary.errors}")
        
        # Apply corrections or flag for manual review
        corrections = validator.suggest_data_corrections(raw_stats, summary)
        for correction in corrections:
            if correction['severity'] == 'error':
                raw_stats = apply_correction(raw_stats, correction)
    
    return raw_stats, summary
```

## Dependencies

- `numpy` - for statistical calculations
- `logging` - for comprehensive logging
- `dataclasses` - for structured data containers
- `enum` - for type-safe enumerations

## License

Part of the WNBA Statistics Pipeline project.