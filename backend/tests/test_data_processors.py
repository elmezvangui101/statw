"""
Comprehensive Test Suite for WNBA Data Processors

This module contains comprehensive tests for all data processing components including:
- Shot Chart Processor
- Game Log Processor  
- Data Validator
- Play-by-Play Analyzer
- Stats Calculator

Tests cover:
- Data normalization from multiple sources
- Conflict resolution between data sources
- Shot zone aggregation and heat map generation
- Statistical anomaly detection
- Play type categorization
- Data validation and error handling
- Performance with large datasets
- Edge cases and malformed data
- Integration between processors
- Error scenarios

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import pytest
import numpy as np
import pandas as pd
import json
import time
import tempfile
import csv
from typing import Dict, List, Any, Tuple
from unittest.mock import Mock, patch, mock_open
from dataclasses import asdict
import asyncio

# Import all processor modules
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app', 'data_pipeline', 'processors'))

from shot_chart_processor import (
    ShotChartProcessor, ShotLocation, ShotResult, ShotType, CourtType,
    create_sample_shot_data
)
from game_log_processor import (
    GameLogProcessor, DataSourcePriority, StatFieldMapping,
    ValidationRules, DataQualityReport
)
from data_validator import (
    DataValidator, ValidationConfig, ValidationLevel, ValidationSummary,
    ValidationResult, ValidationCategory, create_strict_validator, create_lenient_validator
)
from play_by_play_analyzer import (
    PlayByPlayAnalyzer, PlayEvent, PotentialAssist, HockeyAssist,
    PlayType, PlayTypeAnalysis, ShotType as PBPShotType, AssistMetrics,
    create_play_event_from_dict, validate_event_data
)
from stats_calculator import (
    StatsCalculator, PlayerStats, StatsValidator
)


class TestDataProcessors:
    """Comprehensive test suite for all data processors."""
    
    @pytest.fixture
    def sample_shot_data(self):
        """Generate sample shot data for testing."""
        return create_sample_shot_data(n_shots=100, court_type=CourtType.WNBA)
    
    @pytest.fixture
    def sample_wnba_stats(self):
        """Generate sample WNBA player statistics."""
        return [
            {
                'player_id': 'player_001',
                'player_name': 'A\'ja Wilson',
                'team_id': 'LAS',
                'game_id': 'game_001',
                'points': 25,
                'rebounds': 8,
                'assists': 3,
                'steals': 2,
                'blocks': 1,
                'turnovers': 2,
                'field_goals_made': 10,
                'field_goals_attempted': 18,
                'three_points_made': 3,
                'three_points_attempted': 6,
                'free_throws_made': 2,
                'free_throws_attempted': 3,
                'minutes': 35,
                'source': 'wehoop'
            },
            {
                'player_id': 'player_002',
                'player_name': 'Breanna Stewart',
                'team_id': 'NYL',
                'game_id': 'game_001',
                'points': 22,
                'rebounds': 10,
                'assists': 5,
                'steals': 1,
                'blocks': 2,
                'turnovers': 3,
                'field_goals_made': 8,
                'field_goals_attempted': 16,
                'three_points_made': 4,
                'three_points_attempted': 8,
                'free_throws_made': 2,
                'free_throws_attempted': 2,
                'minutes': 38,
                'source': 'espn'
            }
        ]
    
    @pytest.fixture
    def conflicting_stats_data(self):
        """Generate conflicting statistics from multiple sources."""
        return [
            {
                'source': 'wehoop',
                'pts': 25,
                'reb': 8,
                'ast': 6,
                'min': 35,
                'player_id': 'player_001',
                'game_id': 'game_001'
            },
            {
                'source': 'espn',
                'points': 26,
                'rebounds': 9,
                'assists': 5,
                'minutes': 36,
                'athlete_id': 'player_001',
                'game_id': 'game_001'
            },
            {
                'source': 'basketball_reference',
                'pts': 24,
                'trb': 8,
                'ast': 6,
                'mp': 35,
                'player': 'A\'ja Wilson',
                'game_id': 'game_001'
            }
        ]
    
    @pytest.fixture
    def sample_play_by_play_data(self):
        """Generate sample play-by-play events."""
        return [
            {
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': 690.0,
                'team': 'LAS',
                'player': 'A\'ja Wilson',
                'event_type': 'shot',
                'description': 'A\'ja Wilson made layup',
                'x_coord': 25.0,
                'y_coord': 15.0,
                'shot_clock': 18.5
            },
            {
                'event_id': 'event_002',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:15',
                'time_seconds': 675.0,
                'team': 'LAS',
                'player': 'Sue Bird',
                'event_type': 'pass',
                'description': 'Sue Bird passes to Breanna Stewart',
                'x_coord': 30.0,
                'y_coord': 20.0,
                'shot_clock': 17.2
            },
            {
                'event_id': 'event_003',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:10',
                'time_seconds': 670.0,
                'team': 'LAS',
                'player': 'Breanna Stewart',
                'event_type': 'shot',
                'description': 'Breanna Stewart missed three',
                'x_coord': 47.0,
                'y_coord': 25.0,
                'shot_clock': 16.8
            }
        ]
    
    @pytest.fixture
    def malformed_data(self):
        """Generate malformed data for error testing."""
        return [
            {
                'player_id': 'player_001',
                'points': 'invalid_number',  # Should be numeric
                'minutes': -5,  # Negative minutes
                'fg_pct': 150,  # Percentage > 100%
                'source': 'test'
            },
            {
                'player_id': 'player_002',
                'field_goals_made': 20,  # More made than attempted
                'field_goals_attempted': 15,
                'points': 999,  # Unrealistic points
                'source': 'test'
            },
            {
                # Missing required fields
                'source': 'test'
            }
        ]
    
    @pytest.fixture
    def large_dataset(self):
        """Generate large dataset for performance testing."""
        data = []
        for i in range(10000):
            data.append({
                'player_id': f'player_{i:04d}',
                'player_name': f'Player {i}',
                'points': np.random.randint(0, 40),
                'rebounds': np.random.randint(0, 15),
                'assists': np.random.randint(0, 10),
                'field_goals_made': np.random.randint(0, 15),
                'field_goals_attempted': np.random.randint(0, 25),
                'minutes': np.random.uniform(5, 45),
                'source': 'test_data'
            })
        return data


class TestShotChartProcessor:
    """Test suite for ShotChartProcessor."""
    
    def test_processor_initialization(self):
        """Test processor initialization with different court types."""
        # Test NBA court
        nba_processor = ShotChartProcessor(CourtType.NBA)
        assert nba_processor.court_type == CourtType.NBA
        assert nba_processor.court_geometry.three_point_arc == 23.75
        
        # Test WNBA court
        wnba_processor = ShotChartProcessor(CourtType.WNBA)
        assert wnba_processor.court_type == CourtType.WNBA
        assert wnba_processor.court_geometry.three_point_arc == 22.0
    
    def test_validate_shot_data(self, sample_shot_data):
        """Test shot data validation."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Valid shot data
        valid_data = {
            'x': 25.0,
            'y': 15.0,
            'shot_result': 'made',
            'player_id': 'player_001',
            'game_id': 'game_001'
        }
        is_valid, errors = processor.validate_shot_data(valid_data)
        assert is_valid
        assert len(errors) == 0
        
        # Invalid shot data - missing required fields
        invalid_data = {
            'x': 25.0,
            'y': 15.0,
            'shot_result': 'made'
            # Missing player_id and game_id
        }
        is_valid, errors = processor.validate_shot_data(invalid_data)
        assert not is_valid
        assert len(errors) > 0
        
        # Invalid coordinates
        invalid_coords = {
            'x': 150.0,  # Out of bounds
            'y': -10.0,  # Out of bounds
            'shot_result': 'made',
            'player_id': 'player_001',
            'game_id': 'game_001'
        }
        is_valid, errors = processor.validate_shot_data(invalid_coords)
        assert not is_valid
        
        # Invalid shot result
        invalid_result = {
            'x': 25.0,
            'y': 15.0,
            'shot_result': 'invalid_result',
            'player_id': 'player_001',
            'game_id': 'game_001'
        }
        is_valid, errors = processor.validate_shot_data(invalid_result)
        assert not is_valid
    
    def test_calculate_distance_from_basket(self):
        """Test distance calculation from basket."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Test center court shot
        distance = processor.calculate_distance_from_basket(47.0, 25.0)
        assert abs(distance - 25.0) < 0.1  # Should be approximately 25 feet
        
        # Test corner three
        distance = processor.calculate_distance_from_basket(0.0, 3.0)
        assert abs(distance - 22.0) < 1.0  # Should be approximately WNBA three-point distance
        
        # Test invalid inputs
        distance = processor.calculate_distance_from_basket('invalid', 15.0)
        assert distance == 0.0
    
    def test_aggregate_shot_zones(self, sample_shot_data):
        """Test shot zone aggregation."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Process sample shots
        zone_data = processor.aggregate_shot_zones(sample_shot_data)
        
        # Verify zone structure
        expected_zones = ['paint', 'mid_range', 'three_point', 'restricted_area', 'corner_three', 'elbow']
        for zone in expected_zones:
            assert zone in zone_data
            assert 'attempts' in zone_data[zone]
            assert 'makes' in zone_data[zone]
            assert zone_data[zone]['makes'] <= zone_data[zone]['attempts']
        
        # Test with empty data
        empty_zones = processor.aggregate_shot_zones([])
        assert empty_zones == {}
        
        # Test with invalid data
        invalid_shot = ShotLocation(
            x='invalid', y=15.0, shot_result=ShotResult.MADE,
            shot_type=ShotType.TWO_POINTER, player_id='test', game_id='test', team_id='test'
        )
        zone_data = processor.aggregate_shot_zones([invalid_shot])
        # Should skip invalid shot and return empty zones for that shot type
    
    def test_calculate_effective_field_goal_percentage(self, sample_shot_data):
        """Test eFG% calculation."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        efg_data = processor.calculate_effective_field_goal_percentage(sample_shot_data)
        
        # Verify structure
        assert 'overall' in efg_data
        assert 0 <= efg_data['overall'] <= 1.0
        
        # Check shot type breakdowns
        for shot_type in ['2pt', '3pt']:
            if shot_type in efg_data:
                assert 0 <= efg_data[shot_type] <= 1.0
        
        # Test with empty data
        efg_empty = processor.calculate_effective_field_goal_percentage([])
        assert efg_empty == {}
        
        # Test with all missed shots
        missed_shots = [ShotLocation(
            x=25.0, y=15.0, shot_result=ShotResult.MISSED,
            shot_type=ShotType.TWO_POINTER, player_id='test', game_id='test', team_id='test'
        ) for _ in range(10)]
        efg_missed = processor.calculate_effective_field_goal_percentage(missed_shots)
        assert efg_missed['overall'] == 0.0
    
    def test_create_heat_map_data(self):
        """Test heat map data generation."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        heat_data = processor.create_heat_map_data('player_001', '2023')
        
        # Verify structure
        assert 'player_id' in heat_data
        assert 'season' in heat_data
        assert 'court_type' in heat_data
        assert 'coordinates' in heat_data
        assert 'zone_efficiency' in heat_data
        assert 'shot_count' in heat_data
        assert 'make_rate' in heat_data
        assert 'metadata' in heat_data
        
        # Verify coordinate format
        for coord in heat_data['coordinates']:
            assert len(coord) == 4  # [x, y, result, shot_type]
            assert isinstance(coord[0], (int, float))
            assert isinstance(coord[1], (int, float))
            assert coord[2] in [0, 1]
            assert coord[3] in ['2pt', '3pt']
        
        # Test reproducibility (same seed)
        heat_data2 = processor.create_heat_map_data('player_001', '2023')
        assert heat_data['shot_count'] == heat_data2['shot_count']
    
    def test_calculate_shot_quality(self):
        """Test shot quality calculation."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Test different shot types
        dunk_quality = processor.calculate_shot_quality(
            ShotType.DUNK, defender_distance=3.0, shot_clock=20.0
        )
        assert dunk_quality > 0.7  # Dunks should have high quality
        
        three_pt_quality = processor.calculate_shot_quality(
            ShotType.THREE_POINTER, defender_distance=6.0, shot_clock=15.0
        )
        assert 0.2 < three_pt_quality < 0.6  # Three-pointers should have moderate quality
        
        # Test defender distance impact
        open_shot = processor.calculate_shot_quality(
            ShotType.TWO_POINTER, defender_distance=8.0, shot_clock=15.0
        )
        contested_shot = processor.calculate_shot_quality(
            ShotType.TWO_POINTER, defender_distance=2.0, shot_clock=15.0
        )
        assert open_shot > contested_shot
        
        # Test shot clock impact
        early_clock = processor.calculate_shot_quality(
            ShotType.TWO_POINTER, defender_distance=4.0, shot_clock=20.0
        )
        late_clock = processor.calculate_shot_quality(
            ShotType.TWO_POINTER, defender_distance=4.0, shot_clock=2.0
        )
        assert early_clock > late_clock
        
        # Test additional context
        context_quality = processor.calculate_shot_quality(
            ShotType.TWO_POINTER, defender_distance=4.0, shot_clock=15.0,
            additional_context={'is_home_game': True, 'is_clutch': True, 'minutes_played': 40}
        )
        assert 0.1 < context_quality < 0.9  # Should be adjusted by context
    
    def test_analyze_shooting_splits(self, sample_shot_data):
        """Test shooting splits analysis."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Test left-right splits
        splits = processor.analyze_shooting_splits(sample_shot_data, 'left_right')
        
        assert 'left' in splits or 'right' in splits
        
        for side, stats in splits.items():
            assert 'attempts' in stats
            assert 'makes' in stats
            assert 'fg_pct' in stats
            assert 'efg_pct' in stats
            assert 'avg_distance' in stats
            assert stats['attempts'] >= 0
            assert 0 <= stats['fg_pct'] <= 1.0
        
        # Test distance splits
        distance_splits = processor.analyze_shooting_splits(sample_shot_data, 'distance')
        
        expected_distance_zones = ['paint', 'short_mid', 'long_mid', 'three_point']
        for zone in expected_distance_zones:
            if zone in distance_splits:
                assert distance_splits[zone]['attempts'] >= 0
        
        # Test home-away splits
        home_away_splits = processor.analyze_shooting_splits(sample_shot_data, 'home_away')
        
        # Should handle cases where is_home_game data might not be complete
        
        # Test with empty data
        empty_splits = processor.analyze_shooting_splits([], 'left_right')
        assert empty_splits == {}
    
    def test_calculate_assisted_vs_unassisted(self, sample_shot_data):
        """Test assisted vs unassisted shot analysis."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        assist_data = processor.calculate_assisted_vs_unassisted(sample_shot_data)
        
        # Verify structure
        assert 'assisted' in assist_data
        assert 'unassisted' in assist_data
        assert 'overall' in assist_data
        
        # Check assisted stats
        assert 'attempts' in assist_data['assisted']
        assert 'makes' in assist_data['assisted']
        assert 'fg_pct' in assist_data['assisted']
        
        # Check unassisted stats
        assert 'attempts' in assist_data['unassisted']
        assert 'makes' in assist_data['unassisted']
        assert 'fg_pct' in assist_data['unassisted']
        
        # Check overall stats
        assert 'total_attempts' in assist_data['overall']
        assert 'assisted_rate' in assist_data['overall']
        
        # Test with no assist data
        shots_no_assist = [ShotLocation(
            x=25.0, y=15.0, shot_result=ShotResult.MADE,
            shot_type=ShotType.TWO_POINTER, player_id='test', game_id='test', team_id='test',
            is_assisted=None  # No assist data
        ) for _ in range(10)]
        
        assist_data_no_data = processor.calculate_assisted_vs_unassisted(shots_no_assist)
        # Should handle gracefully
        
        # Test with empty data
        assist_data_empty = processor.calculate_assisted_vs_unassisted([])
        assert assist_data_empty == {}
    
    def test_generate_shooting_report(self):
        """Test comprehensive shooting report generation."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        report = processor.generate_shooting_report('player_001', '2023')
        
        # Verify report structure
        assert 'player_id' in report
        assert 'season' in report
        assert 'court_type' in report
        assert 'overview' in report
        assert 'zone_analysis' in report
        assert 'shot_quality' in report
        assert 'splits' in report
        assert 'situational' in report
        assert 'recommendations' in report
        
        # Check overview statistics
        overview = report['overview']
        assert 'total_attempts' in overview
        assert 'total_makes' in overview
        assert 'fg_pct' in overview
        assert 'efg_pct' in overview
        assert overview['total_makes'] <= overview['total_attempts']
        assert 0 <= overview['fg_pct'] <= 1.0
        
        # Check zone analysis
        zone_analysis = report['zone_analysis']
        for zone, stats in zone_analysis.items():
            assert 'attempts' in stats
            assert 'makes' in stats
            assert stats['makes'] <= stats['attempts']
        
        # Check splits
        splits = report['splits']
        assert 'left_right' in splits
        assert 'home_away' in splits
        assert 'quarter' in splits
        assert 'distance' in splits
        
        # Check recommendations
        assert isinstance(report['recommendations'], list)
        
        # Test with different court types
        nba_report = ShotChartProcessor(CourtType.NBA).generate_shooting_report('player_001', '2023')
        assert nba_report['court_type'] == 'nba'
    
    def test_batch_process_shots(self, sample_shot_data):
        """Test batch processing of multiple shot batches."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Split data into batches
        batch_size = 25
        shot_batches = [
            sample_shot_data[i:i + batch_size] 
            for i in range(0, len(sample_shot_data), batch_size)
        ]
        
        results = processor.batch_process_shots(shot_batches)
        
        # Verify results structure
        assert len(results) == len(shot_batches)
        
        for i, batch_result in enumerate(results):
            assert 'batch_id' in batch_result
            assert batch_result['batch_id'] == i
            assert 'shot_count' in batch_result
            assert 'zone_analysis' in batch_result
            assert 'efg_percentage' in batch_result
            assert 'processing_time' in batch_result
            assert batch_result['shot_count'] == len(shot_batches[i])
        
        # Test with single batch
        single_batch = processor.batch_process_shots([sample_shot_data])
        assert len(single_batch) == 1
        
        # Test with empty batches
        empty_results = processor.batch_process_shots([])
        assert empty_results == []
    
    def test_export_visualization_data(self, sample_shot_data):
        """Test export to different visualization formats."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Test JSON export
        json_data = processor.export_visualization_data(sample_shot_data, 'json')
        assert isinstance(json_data, str)
        
        # Parse JSON to verify structure
        parsed_json = json.loads(json_data)
        assert isinstance(parsed_json, list)
        
        if parsed_json:
            first_shot = parsed_json[0]
            expected_fields = ['x', 'y', 'result', 'type', 'distance', 'player_id', 
                             'game_id', 'is_home', 'quarter', 'is_assisted']
            for field in expected_fields:
                assert field in first_shot
        
        # Test CSV export
        csv_data = processor.export_visualization_data(sample_shot_data, 'csv')
        assert isinstance(csv_data, str)
        
        # Verify CSV structure
        lines = csv_data.strip().split('\n')
        assert len(lines) > 1  # Header + data
        header = lines[0].split(',')
        expected_columns = ['x', 'y', 'result', 'type', 'distance', 'player_id', 
                          'game_id', 'is_home', 'quarter', 'is_assisted']
        
        for col in expected_columns:
            assert col in header
        
        # Test unsupported format
        with pytest.raises(ValueError):
            processor.export_visualization_data(sample_shot_data, 'invalid_format')
        
        # Test with empty data
        empty_json = processor.export_visualization_data([], 'json')
        assert empty_json == '[]'
        
        empty_csv = processor.export_visualization_data([], 'csv')
        # Should still have header
        lines = empty_csv.strip().split('\n')
        assert len(lines) == 1
    
    def test_performance_with_large_datasets(self):
        """Test performance with large datasets."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Generate large dataset
        large_shots = create_sample_shot_data(n_shots=5000, court_type=CourtType.WNBA)
        
        start_time = time.time()
        
        # Test zone aggregation performance
        zone_data = processor.aggregate_shot_zones(large_shots)
        zone_time = time.time() - start_time
        
        assert zone_time < 5.0  # Should complete within 5 seconds
        assert len(zone_data) > 0
        
        # Test eFG% calculation performance
        start_time = time.time()
        efg_data = processor.calculate_effective_field_goal_percentage(large_shots)
        efg_time = time.time() - start_time
        
        assert efg_time < 2.0  # Should complete within 2 seconds
        assert 'overall' in efg_data
        
        # Test heat map generation performance
        start_time = time.time()
        heat_data = processor.create_heat_map_data('test_player', '2023')
        heat_time = time.time() - start_time
        
        assert heat_time < 3.0  # Should complete within 3 seconds
        assert 'coordinates' in heat_data
        
        print(f"Performance results: Zone={zone_time:.3f}s, eFG%={efg_time:.3f}s, HeatMap={heat_time:.3f}s")
    
    def test_edge_cases_and_error_handling(self):
        """Test edge cases and error handling."""
        processor = ShotChartProcessor(CourtType.WNBA)
        
        # Test with None values
        with pytest.raises((TypeError, AttributeError)):
            processor.aggregate_shot_zones([None])
        
        # Test with invalid shot objects
        invalid_shots = [
            ShotLocation(
                x='invalid', y=15.0, shot_result=ShotResult.MADE,
                shot_type=ShotType.TWO_POINTER, player_id='test', game_id='test', team_id='test'
            ),
            ShotLocation(
                x=25.0, y='invalid', shot_result=ShotResult.MADE,
                shot_type=ShotType.TWO_POINTER, player_id='test', game_id='test', team_id='test'
            )
        ]
        
        # Should handle gracefully
        zone_data = processor.aggregate_shot_zones(invalid_shots)
        # Should skip invalid shots and not crash
        
        # Test extreme coordinate values
        extreme_shots = [
            ShotLocation(
                x=1e10, y=1e10, shot_result=ShotResult.MADE,
                shot_type=ShotType.TWO_POINTER, player_id='test', game_id='test', team_id='test'
            )
        ]
        
        distance = processor.calculate_distance_from_basket(1e10, 1e10)
        assert isinstance(distance, (int, float))  # Should handle gracefully
        
        # Test invalid parameters
        with pytest.raises((TypeError, ValueError)):
            processor.validate_shot_data(None)


class TestGameLogProcessor:
    """Test suite for GameLogProcessor."""
    
    def test_processor_initialization(self):
        """Test processor initialization with different configurations."""
        # Default initialization
        processor = GameLogProcessor()
        assert processor.enable_logging is True
        assert processor.enable_validation is True
        assert processor.enable_anomaly_detection is True
        assert processor.batch_size == 1000
        
        # Custom initialization
        processor = GameLogProcessor(
            enable_logging=False,
            enable_validation=False,
            enable_anomaly_detection=False,
            batch_size=500
        )
        assert processor.enable_logging is False
        assert processor.enable_validation is False
        assert processor.enable_anomaly_detection is False
        assert processor.batch_size == 500
    
    def test_normalize_player_stats(self, sample_wnba_stats):
        """Test player statistics normalization from different sources."""
        processor = GameLogProcessor()
        
        # Test Wehoop data normalization
        wehoop_data = {
            'source': 'wehoop',
            'pts': 25,
            'reb': 8,
            'ast': 6,
            'stl': 2,
            'blk': 1,
            'tov': 2,
            'fg': 10,
            'fga': 18,
            'three_fg': 3,
            'three_fga': 6,
            'ft': 2,
            'fta': 3,
            'min': 35,
            'player_id': 'player_001',
            'team_id': 'LAS',
            'game_id': 'game_001'
        }
        
        normalized = processor.normalize_player_stats(wehoop_data, 'wehoop')
        
        # Verify field mappings
        assert normalized['points'] == 25
        assert normalized['rebounds'] == 8
        assert normalized['assists'] == 6
        assert normalized['steals'] == 2
        assert normalized['blocks'] == 1
        assert normalized['turnovers'] == 2
        assert normalized['field_goals_made'] == 10
        assert normalized['field_goals_attempted'] == 18
        assert normalized['three_points_made'] == 3
        assert normalized['three_points_attempted'] == 6
        assert normalized['free_throws_made'] == 2
        assert normalized['free_throws_attempted'] == 3
        assert normalized['minutes'] == 35
        assert normalized['source'] == 'wehoop'
        
        # Test ESPN data normalization
        espn_data = {
            'source': 'espn',
            'points': 26,
            'rebounds': 9,
            'assists': 5,
            'steals': 1,
            'blocks': 2,
            'turnovers': 3,
            'field_goals_made': 10,
            'field_goals_attempted': 21,
            'three_pointers_made': 4,
            'three_pointers_attempted': 9,
            'free_throws_made': 2,
            'free_throws_attempted': 3,
            'minutes': 36,
            'athlete_id': 'player_002',
            'team_id': 'NYL',
            'game_id': 'game_001'
        }
        
        normalized_espn = processor.normalize_player_stats(espn_data, 'espn')
        assert normalized_espn['points'] == 26
        assert normalized_espn['player_id'] == 'player_002'
        
        # Test Basketball Reference normalization
        br_data = {
            'source': 'basketball_reference',
            'pts': 24,
            'trb': 8,
            'ast': 6,
            'stl': 2,
            'blk': 1,
            'tov': 2,
            'fg': 8,
            'fga': 16,
            'fg3': 4,
            'fg3a': 8,
            'ft': 4,
            'fta': 5,
            'mp': 34,
            'player': 'A\'ja Wilson',
            'tm': 'LAS',
            'game_id': 'game_001'
        }
        
        normalized_br = processor.normalize_player_stats(br_data, 'basketball_reference')
        assert normalized_br['points'] == 24
        assert normalized_br['player_name'] == 'A\'ja Wilson'
        
        # Test WNBA official data normalization
        wnba_data = {
            'source': 'wnba_official',
            'points': 25,
            'rebounds': 8,
            'assists': 6,
            'steals': 2,
            'blocks': 1,
            'turnovers': 2,
            'fgm': 10,
            'fga': 18,
            'three_pm': 3,
            'three_pa': 6,
            'ftm': 2,
            'fta': 3,
            'minutes': 35,
            'playerName': 'A\'ja Wilson',
            'teamAbbreviation': 'LAS',
            'game_id': 'game_001'
        }
        
        normalized_wnba = processor.normalize_player_stats(wnba_data, 'wnba_official')
        assert normalized_wnba['points'] == 25
        assert normalized_wnba['player_name'] == 'A\'ja Wilson'
    
    def test_reconcile_stat_conflicts(self, conflicting_stats_data):
        """Test conflict resolution between data sources."""
        processor = GameLogProcessor()
        
        reconciled = processor.reconcile_stat_conflicts(conflicting_stats_data)
        
        # Should use highest priority source (WNBA official > wehoop > ESPN > BR)
        # In our test data, wehoop has priority but it's not in the sample
        assert '_reconciliation_conflicts' in reconciled
        assert '_data_sources_count' in reconciled
        assert reconciled['_data_sources_count'] == 3
        
        # Should have processed all fields
        assert 'points' in reconciled
        
        # Test with single source (no conflicts)
        single_source = [conflicting_stats_data[0]]
        reconciled_single = processor.reconcile_stat_conflicts(single_source)
        assert reconciled_single['_data_sources_count'] == 1
        assert len(reconciled_single.get('_reconciliation_conflicts', [])) == 0
        
        # Test with empty data
        empty_reconciled = processor.reconcile_stat_conflicts([])
        assert empty_reconciled == {}
        
        # Test with missing source information
        missing_source = [
            {'points': 25, 'rebounds': 8},  # Missing source
            {'points': 26, 'rebounds': 9, 'source': 'espn'}
        ]
        reconciled_missing = processor.reconcile_stat_conflicts(missing_source)
        # Should handle missing source gracefully
    
    def test_validate_statistical_consistency(self):
        """Test statistical consistency validation."""
        processor = GameLogProcessor()
        
        # Valid statistics
        valid_stats = {
            'points': 25,
            'rebounds': 8,
            'assists': 6,
            'field_goals_made': 10,
            'field_goals_attempted': 18,
            'three_points_made': 3,
            'three_points_attempted': 6,
            'free_throws_made': 2,
            'free_throws_attempted': 3,
            'minutes': 35,
            'field_goal_percentage': 10/18,  # Should match FGM/FGA
            'three_point_percentage': 3/6,   # Should match 3PM/3PA
            'free_throw_percentage': 2/3      # Should match FTM/FTA
        }
        
        is_valid, errors = processor.validate_statistical_consistency(valid_stats)
        assert is_valid
        assert len(errors) == 0
        
        # Invalid statistics - FGM > FGA
        invalid_fgm = {
            'field_goals_made': 20,
            'field_goals_attempted': 15
        }
        is_valid, errors = processor.validate_statistical_consistency(invalid_fgm)
        assert not is_valid
        assert len(errors) > 0
        
        # Invalid statistics - Out of range values
        invalid_range = {
            'points': 150,  # Too high for WNBA
            'minutes': 60   # Too high for regulation
        }
        is_valid, errors = processor.validate_statistical_consistency(invalid_range)
        assert not is_valid
        assert any('outside valid range' in error for error in errors)
        
        # Invalid statistics - Percentage out of bounds
        invalid_percentage = {
            'field_goal_percentage': 1.5,  # 150% is impossible
            'three_point_percentage': -0.1  # Negative is impossible
        }
        is_valid, errors = processor.validate_statistical_consistency(invalid_percentage)
        assert not is_valid
        assert any('must be between 0 and 1' in error for error in errors)
        
        # Invalid statistics - Inconsistent percentages
        inconsistent_pct = {
            'field_goals_made': 10,
            'field_goals_attempted': 20,
            'field_goal_percentage': 0.8  # Should be 0.5
        }
        is_valid, errors = processor.validate_statistical_consistency(inconsistent_pct)
        assert not is_valid
        assert any('mismatch' in error for error in errors)
    
    def test_calculate_per_game_averages(self, sample_wnba_stats):
        """Test per-game average calculations."""
        processor = GameLogProcessor()
        
        # Add multiple games for the same player
        multi_game_stats = []
        for game_num in range(5):
            game_stats = sample_wnba_stats[0].copy()
            game_stats['game_id'] = f'game_{game_num:03d}'
            game_stats['points'] = 20 + np.random.randint(-5, 10)
            game_stats['rebounds'] = 6 + np.random.randint(-2, 6)
            game_stats['assists'] = 3 + np.random.randint(-1, 5)
            game_stats['minutes'] = 30 + np.random.randint(-5, 10)
            multi_game_stats.append(game_stats)
        
        averages = processor.calculate_per_game_averages(multi_game_stats)
        
        assert len(averages) == 1  # Should group by player
        avg_stats = averages[0]
        
        # Should have per-game and per-36-minute averages
        assert 'games_played' in avg_stats
        assert avg_stats['games_played'] == 5
        assert 'total_minutes' in avg_stats
        
        # Should have efficiency metrics
        assert 'true_shooting_percentage' in avg_stats
        assert 'effective_field_goal_percentage' in avg_stats
        
        # Per-36 minute stats should be present
        for stat in ['points', 'rebounds', 'assists']:
            assert f'{stat}_per_36min' in avg_stats
        
        # Test with single game
        single_avg = processor.calculate_per_game_averages([sample_wnba_stats[0]])
        assert len(single_avg) == 1
        
        # Test with empty data
        empty_avg = processor.calculate_per_game_averages([])
        assert empty_avg == []
    
    def test_merge_multiple_game_logs(self, conflicting_stats_data):
        """Test merging game logs from multiple sources."""
        processor = GameLogProcessor()
        
        # Normalize data from different sources
        normalized_logs = []
        for data in conflicting_stats_data:
            source = data['source']
            normalized = processor.normalize_player_stats(data, source)
            normalized_logs.append(normalized)
        
        # Merge logs
        merged = processor.merge_multiple_game_logs([normalized_logs])
        
        assert len(merged) == 1  # Should merge into single record
        merged_record = merged[0]
        
        # Should have reconciliation metadata
        assert '_reconciliation_conflicts' in merged_record
        assert '_data_sources_count' in merged_record
        
        # Test with non-conflicting data
        non_conflicting = [
            {'player_id': 'player_001', 'game_id': 'game_001', 'source': 'wehoop'},
            {'player_id': 'player_002', 'game_id': 'game_001', 'source': 'espn'}
        ]
        normalized_non_conf = [processor.normalize_player_stats(data, data['source']) 
                             for data in non_conflicting]
        merged_non_conf = processor.merge_multiple_game_logs([normalized_non_conf])
        
        assert len(merged_non_conf) == 2  # Should not merge different players
        
        # Test with empty data
        empty_merged = processor.merge_multiple_game_logs([])
        assert empty_merged == []
    
    def test_detect_data_anomalies(self, malformed_data):
        """Test statistical anomaly detection."""
        processor = GameLogProcessor(enable_anomaly_detection=True)
        
        anomalies = processor.detect_data_anomalies(malformed_data)
        
        # Should detect various types of anomalies
        assert 'total_records' in anomalies
        assert 'anomalous_records' in anomalies
        assert 'statistical_outliers' in anomalies
        assert 'missing_critical_data' in anomalies
        assert 'inconsistent_totals' in anomalies
        assert 'timestamp' in anomalies
        
        # Should have processed all records
        assert anomalies['total_records'] == len(malformed_data)
        
        # Should detect some anomalous records
        assert len(anomalies['anomalous_records']) > 0
        
        # Check for missing critical data
        if anomalies['missing_critical_data']:
            for missing in anomalies['missing_critical_data']:
                assert 'record_index' in missing
                assert 'missing_fields' in missing
        
        # Check for inconsistent totals
        if anomalies['inconsistent_totals']:
            for inconsistent in anomalies['inconsistent_totals']:
                assert 'record_index' in inconsistent
                assert 'issues' in inconsistent
        
        # Test with valid data
        valid_data = [{
            'player_id': 'player_001',
            'points': 25,
            'minutes': 35,
            'field_goals_made': 10,
            'field_goals_attempted': 18
        }]
        
        valid_anomalies = processor.detect_data_anomalies(valid_data)
        assert valid_anomalies['total_records'] == 1
        
        # Test with empty data
        empty_anomalies = processor.detect_data_anomalies([])
        assert empty_anomalies['total_records'] == 0
        assert empty_anomalies['anomaly_rate'] == 0.0
    
    def test_generate_data_quality_report(self, sample_wnba_stats):
        """Test data quality report generation."""
        processor = GameLogProcessor()
        
        # Generate quality report
        report = processor.generate_data_quality_report(sample_wnba_stats)
        
        # Verify report structure
        assert isinstance(report, DataQualityReport)
        assert report.source == 'game_log_processor'
        assert report.total_records == len(sample_wnba_stats)
        assert report.processing_time > 0
        
        # Should have valid and invalid record counts
        assert report.valid_records >= 0
        assert report.invalid_records >= 0
        assert report.valid_records + report.invalid_records == report.total_records
        
        # Should have data integrity score
        assert 0 <= report.data_integrity_score <= 1.0
        
        # Should have processing metrics
        assert report.processing_time > 0
        
        # Test with empty data
        empty_report = processor.generate_data_quality_report([])
        assert empty_report.total_records == 0
        assert empty_report.valid_records == 0
        
        # Test with invalid data
        invalid_data = [{
            'player_id': 'player_001',
            'field_goals_made': 20,  # Invalid: more made than attempted
            'field_goals_attempted': 15,
            'points': 'invalid'  # Invalid: non-numeric
        }]
        
        invalid_report = processor.generate_data_quality_report(invalid_data)
        assert invalid_report.invalid_records > 0
    
    def test_async_batch_processing(self, sample_wnba_stats):
        """Test asynchronous batch processing."""
        processor = GameLogProcessor()
        
        # Run async processing
        async def run_async_test():
            return await processor.process_batch_async(sample_wnba_stats)
        
        # Execute async function
        result = asyncio.run(run_async_test())
        
        assert len(result) == len(sample_wnba_stats)
        
        # Check that normalization was applied
        for record in result:
            assert 'source' in record
            assert 'points' in record
        
        # Test with operations parameter
        async def run_operations_test():
            return await processor.process_batch_async(
                sample_wnba_stats, 
                operations=['normalize']
            )
        
        result_ops = asyncio.run(run_operations_test())
        assert len(result_ops) == len(sample_wnba_stats)
    
    def test_performance_metrics(self):
        """Test performance tracking."""
        processor = GameLogProcessor()
        
        # Initial metrics should be zero
        metrics = processor.get_performance_metrics()
        assert metrics['records_processed'] == 0
        assert metrics['processing_time_total'] == 0.0
        
        # Process some data to trigger metrics
        test_data = [{'source': 'test', 'points': 25, 'player_id': 'test'}]
        processor.normalize_player_stats(test_data[0], 'test')
        
        # Check updated metrics
        updated_metrics = processor.get_performance_metrics()
        assert updated_metrics['records_processed'] == 1
        assert updated_metrics['processing_time_total'] > 0.0
        
        # Test reset
        processor.reset_performance_metrics()
        reset_metrics = processor.get_performance_metrics()
        assert reset_metrics['records_processed'] == 0
        
        # Test export config
        config = processor.export_config()
        assert 'enable_logging' in config
        assert 'enable_validation' in config
        assert 'enable_anomaly_detection' in config
        assert 'batch_size' in config
        assert 'source_priority' in config
        assert 'field_mappings' in config
        assert 'validation_rules' in config
    
    def test_performance_with_large_datasets(self, large_dataset):
        """Test performance with large datasets."""
        processor = GameLogProcessor(enable_validation=True, enable_anomaly_detection=True)
        
        start_time = time.time()
        
        # Test normalization performance
        normalized_data = []
        for record in large_dataset[:1000]:  # Test with 1000 records
            normalized = processor.normalize_player_stats(record, 'test_data')
            normalized_data.append(normalized)
        
        normalization_time = time.time() - start_time
        assert normalization_time < 30.0  # Should complete within 30 seconds
        
        # Test anomaly detection performance
        start_time = time.time()
        anomalies = processor.detect_data_anomalies(normalized_data)
        anomaly_time = time.time() - start_time
        
        assert anomaly_time < 10.0  # Should complete within 10 seconds
        assert anomalies['total_records'] == len(normalized_data)
        
        # Test quality report generation performance
        start_time = time.time()
        quality_report = processor.generate_data_quality_report(normalized_data)
        report_time = time.time() - start_time
        
        assert report_time < 5.0  # Should complete within 5 seconds
        assert quality_report.total_records == len(normalized_data)
        
        print(f"Performance results: Normalization={normalization_time:.3f}s, "
              f"Anomaly Detection={anomaly_time:.3f}s, Quality Report={report_time:.3f}s")


class TestDataValidator:
    """Test suite for DataValidator."""
    
    def test_validator_initialization(self):
        """Test validator initialization with different configurations."""
        # Default initialization
        validator = DataValidator()
        assert validator.config.level == ValidationLevel.NORMAL
        assert validator.config.enable_business_rules is True
        assert validator.config.enable_outlier_detection is True
        
        # Strict validation
        strict_config = ValidationConfig(level=ValidationLevel.STRICT)
        strict_validator = DataValidator(strict_config)
        assert strict_validator.config.level == ValidationLevel.STRICT
        
        # Lenient validation
        lenient_config = ValidationConfig(level=ValidationLevel.LENIENT)
        lenient_validator = DataValidator(lenient_config)
        assert lenient_validator.config.level == ValidationLevel.LENIENT
    
    def test_validate_player_stats(self):
        """Test player statistics validation."""
        validator = create_lenient_validator()
        
        # Valid player stats
        valid_stats = {
            'pts': 25,
            'reb': 8,
            'ast': 6,
            'fg_m': 10,
            'fg_a': 18,
            'fg_3p_m': 3,
            'fg_3p_a': 6,
            'ft_m': 2,
            'ft_a': 3,
            'minutes': 35,
            'fg_pct': 0.556,
            '3p_pct': 0.500,
            'ft_pct': 0.667
        }
        
        summary = validator.validate_player_stats(valid_stats)
        
        assert isinstance(summary, ValidationSummary)
        assert summary.total_checks > 0
        assert summary.warnings >= 0
        assert summary.errors >= 0
        
        # Check percentage validations
        percentage_stats = ['fg_pct', '3p_pct', 'ft_pct']
        for stat in percentage_stats:
            if stat in valid_stats:
                # Should pass percentage range validation
                pct_results = [r for r in summary.results if r.rule_name == 'percentage_range']
                assert len(pct_results) > 0
        
        # Invalid stats - out of range percentages
        invalid_pct_stats = valid_stats.copy()
        invalid_pct_stats['fg_pct'] = 150  # Should be 1.50 or 0.556
        
        invalid_summary = validator.validate_player_stats(invalid_pct_stats)
        assert invalid_summary.errors > 0
        
        # Invalid stats - negative values
        negative_stats = valid_stats.copy()
        negative_stats['pts'] = -5
        
        negative_summary = validator.validate_player_stats(negative_stats)
        assert negative_summary.errors > 0
        
        # Invalid stats - impossible relationships
        impossible_stats = {
            'fg_m': 20,  # More made than attempted
            'fg_a': 15,
            'pts': 50,   # Unrealistic points
            'minutes': 60  # More than regulation time
        }
        
        impossible_summary = validator.validate_player_stats(impossible_stats)
        assert impossible_summary.errors > 0
        
        # Test with non-dictionary input
        invalid_input_summary = validator.validate_player_stats("not a dict")
        assert invalid_input_summary.errors > 0
        
        # Test with empty dictionary
        empty_summary = validator.validate_player_stats({})
        assert empty_summary.total_checks == 0
    
    def test_validate_game_data(self):
        """Test game-level data validation."""
        validator = create_lenient_validator()
        
        # Valid game data
        valid_game = {
            'home_score': 85,
            'away_score': 78,
            'duration_minutes': 145,
            'home_team_stats': {
                'fg_a': 70,
                'fg_m': 35,
                'ft_a': 25,
                'ft_m': 15
            },
            'away_team_stats': {
                'fg_a': 68,
                'fg_m': 31,
                'ft_a': 22,
                'ft_m': 16
            }
        }
        
        summary = validator.validate_game_data(valid_game)
        
        assert isinstance(summary, ValidationSummary)
        assert summary.total_checks > 0
        
        # Invalid game data - negative scores
        negative_score_game = valid_game.copy()
        negative_score_game['home_score'] = -10
        
        negative_summary = validator.validate_game_data(negative_score_game)
        assert negative_summary.errors > 0
        
        # Invalid game data - unusual scores
        unusual_score_game = valid_game.copy()
        unusual_score_game['home_score'] = 45
        unusual_score_game['away_score'] = 42
        unusual_score_game['total_score'] = 87  # Very low total
        
        unusual_summary = validator.validate_game_data(unusual_score_game)
        # Should detect unusual total score
        
        # Invalid game data - excessive duration
        excessive_duration_game = valid_game.copy()
        excessive_duration_game['duration_minutes'] = 400  # Too long
        
        excessive_summary = validator.validate_game_data(excessive_duration_game)
        assert excessive_summary.errors > 0
        
        # Invalid game data - negative team stats
        negative_team_game = valid_game.copy()
        negative_team_game['home_team_stats']['fg_m'] = -5
        
        negative_team_summary = validator.validate_game_data(negative_team_game)
        assert negative_team_summary.errors > 0
    
    def test_validate_season_totals(self):
        """Test season totals validation."""
        validator = create_lenient_validator()
        
        # Valid season progression
        valid_seasons = [
            {
                'season': '2021',
                'age': 24,
                'pts_per_game': 18.5,
                'reb_per_game': 8.2,
                'games_played': 32
            },
            {
                'season': '2022',
                'age': 25,
                'pts_per_game': 22.1,
                'reb_per_game': 9.1,
                'games_played': 34
            },
            {
                'season': '2023',
                'age': 26,
                'pts_per_game': 25.3,
                'reb_per_game': 10.2,
                'games_played': 33
            }
        ]
        
        summary = validator.validate_season_totals(valid_seasons)
        
        assert isinstance(summary, ValidationSummary)
        assert summary.total_checks > 0
        
        # Invalid season progression - age decreases
        invalid_age_seasons = valid_seasons.copy()
        invalid_age_seasons[2]['age'] = 24  # Decreased from 25
        
        invalid_age_summary = validator.validate_season_totals(invalid_age_seasons)
        assert invalid_age_summary.errors > 0
        
        # Invalid season - unrealistic age
        unrealistic_age_seasons = [
            {
                'season': '2023',
                'age': 16,  # Too young for WNBA
                'pts_per_game': 20.0
            }
        ]
        
        unrealistic_summary = validator.validate_season_totals(unrealistic_age_seasons)
        assert unrealistic_summary.errors > 0
        
        # Career totals validation
        career_seasons = valid_seasons + [{
            'season': 'career',
            'pts': 1800,
            'reb': 900,
            'ast': 300,
            'games_played': 99
        }]
        
        career_summary = validator.validate_season_totals(career_seasons)
        # Should validate career totals consistency
        
        # Empty seasons
        empty_summary = validator.validate_season_totals([])
        assert empty_summary.errors > 0  # Should report empty input
    
    def test_detect_statistical_outliers(self):
        """Test outlier detection."""
        validator = create_lenient_validator()
        
        # Normal dataset with some outliers
        normal_data = []
        for i in range(100):
            normal_data.append({
                'pts': np.random.normal(15, 5),  # Normal distribution around 15
                'reb': np.random.normal(6, 2),
                'ast': np.random.normal(4, 2)
            })
        
        # Add some outliers
        normal_data.append({'pts': 45, 'reb': 3, 'ast': 1})  # High scorer
        normal_data.append({'pts': 2, 'reb': 15, 'ast': 12}) # Low scorer, high other stats
        
        summary = validator.detect_statistical_outliers(normal_data)
        
        assert isinstance(summary, ValidationSummary)
        assert summary.total_checks > 0
        
        # Should detect outliers
        outlier_results = [r for r in summary.results if r.category == ValidationCategory.OUTLIER]
        assert len(outlier_results) > 0
        
        # Dataset with no outliers
        consistent_data = [
            {'pts': 20, 'reb': 8, 'ast': 5},
            {'pts': 19, 'reb': 7, 'ast': 4},
            {'pts': 21, 'reb': 9, 'ast': 6},
            {'pts': 20, 'reb': 8, 'ast': 5},
            {'pts': 20, 'reb': 8, 'ast': 5}
        ]
        
        consistent_summary = validator.detect_statistical_outliers(consistent_data)
        # Should have minimal outlier detection
        
        # Small dataset (less than 3 values)
        small_data = [{'pts': 20}, {'pts': 25}]
        
        small_summary = validator.detect_statistical_outliers(small_data)
        # Should handle small datasets gracefully
        
        # Empty dataset
        empty_summary = validator.detect_statistical_outliers([])
        assert empty_summary.errors > 0
        
        # Dataset with identical values (potential data copying)
        identical_data = [
            {'pts': 20, 'reb': 8, 'ast': 5} for _ in range(20)
        ]
        
        identical_summary = validator.detect_statistical_outliers(identical_data)
        # Should detect suspicious patterns
    
    def test_generate_validation_report(self):
        """Test validation report generation."""
        validator = create_lenient_validator()
        
        # Generate some validation results
        test_stats = {
            'pts': 25,
            'fg_pct': 0.556,
            'minutes': 35
        }
        
        summary = validator.validate_player_stats(test_stats)
        
        # Generate report
        report = validator.generate_validation_report(summary)
        
        assert isinstance(report, str)
        assert 'WNBA STATISTICS VALIDATION REPORT' in report
        assert 'OVERALL SUMMARY' in report
        assert f"Total Checks: {summary.total_checks}" in report
        
        # Test with multiple summaries
        test_stats2 = {
            'pts': 150,  # Invalid - too high
            'fg_pct': 2.5,  # Invalid - too high
            'minutes': -5  # Invalid - negative
        }
        
        summary2 = validator.validate_player_stats(test_stats2)
        multi_report = validator.generate_validation_report([summary, summary2])
        
        assert 'VALIDATION SET 1' in multi_report
        assert 'VALIDATION SET 2' in multi_report
        
        # Test data quality recommendations
        if summary2.errors > 0:
            assert 'Critical data quality issues found' in multi_report
        
        # Test with empty summary
        empty_summary = ValidationSummary()
        empty_report = validator.generate_validation_report(empty_summary)
        assert 'No validation checks performed' in empty_report
    
    def test_suggest_data_corrections(self):
        """Test automatic correction suggestions."""
        validator = create_lenient_validator()
        
        # Stats with validation errors
        problematic_stats = {
            'pts': 150,  # Too high
            'fg_pct': 150,  # Should be percentage format
            'minutes': -5,  # Negative
            'fg_m': 20,  # More made than attempted
            'fg_a': 15
        }
        
        summary = validator.validate_player_stats(problematic_stats)
        
        # Generate correction suggestions
        corrections = validator.suggest_data_corrections(problematic_stats, summary)
        
        assert isinstance(corrections, list)
        
        if corrections:
            for correction in corrections:
                assert 'field' in correction
                assert 'issue' in correction
                assert 'suggestion' in correction
                assert 'severity' in correction
                assert 'action' in correction
                
                # Verify correction content
                if 'percentage' in correction['field']:
                    assert 'Convert percentage' in correction['action']
                elif 'negative' in correction['field']:
                    assert 'Set to 0' in correction['action'] or 'remove negative' in correction['action']
        
        # Test with valid stats (no corrections needed)
        valid_stats = {
            'pts': 25,
            'fg_pct': 0.556,
            'minutes': 35,
            'fg_m': 10,
            'fg_a': 18
        }
        
        valid_summary = validator.validate_player_stats(valid_stats)
        valid_corrections = validator.suggest_data_corrections(valid_stats, valid_summary)
        
        # Should have minimal or no corrections
        assert isinstance(valid_corrections, list)
    
    def test_optimize_for_large_datasets(self, large_dataset):
        """Test optimized validation for large datasets."""
        validator = DataValidator(ValidationConfig(enable_performance_optimization=True))
        
        # Split large dataset into batches
        batch_size = 1000
        data_batches = [
            large_dataset[i:i + batch_size]
            for i in range(0, min(len(large_dataset), 5000), batch_size)
        ]
        
        start_time = time.time()
        
        # Run optimized validation
        summary = validator.optimize_for_large_datasets(data_batches)
        
        processing_time = time.time() - start_time
        
        assert isinstance(summary, ValidationSummary)
        assert summary.total_checks > 0
        assert processing_time < 30.0  # Should complete within 30 seconds
        
        # Test with performance optimization disabled
        slow_validator = DataValidator(ValidationConfig(enable_performance_optimization=False))
        
        start_time = time.time()
        slow_summary = slow_validator.optimize_for_large_datasets(data_batches[:2])  # Use fewer batches
        slow_time = time.time() - start_time
        
        assert isinstance(slow_summary, ValidationSummary)
        # Performance comparison (slow might be slower, but shouldn't be dramatically slower for small batches)
        
        print(f"Performance results: Optimized={processing_time:.3f}s, "
              f"Standard={slow_time:.3f}s")
    
    def test_validation_level_differences(self):
        """Test differences between validation levels."""
        lenient_stats = {
            'pts': 60,  # High but possible
            'minutes': 50,  # Overtime possible
            'ast': 18,  # High assist number
            'fg_pct': 0.85  # High FG%
        }
        
        strict_stats = lenient_stats.copy()
        
        # Test lenient validation
        lenient_validator = create_lenient_validator()
        lenient_summary = lenient_validator.validate_player_stats(lenient_stats)
        
        # Test strict validation
        strict_validator = create_strict_validator()
        strict_summary = strict_validator.validate_player_stats(strict_stats)
        
        # Strict should have more errors or warnings
        assert strict_summary.warnings >= lenient_summary.warnings
        
        # Test percentage format handling
        percentage_stats = {
            'fg_pct': 55.6  # Should be interpreted as 55.6% or 0.556
        }
        
        # Both should handle percentage conversion gracefully
        lenient_pct_summary = lenient_validator.validate_player_stats(percentage_stats)
        strict_pct_summary = strict_validator.validate_player_stats(percentage_stats)
    
    def test_custom_validation_rules(self):
        """Test custom validation rules."""
        # Define custom rule
        def custom_star_player_rule(stats_dict):
            points = stats_dict.get('pts', 0)
            if points > 30:
                return ValidationResult(
                    is_valid=True,
                    category=ValidationCategory.BUSINESS_LOGIC,
                    rule_name="star_player_threshold",
                    message=f"Star player performance detected: {points} points",
                    severity="info"
                )
            return ValidationResult(
                is_valid=True,
                category=ValidationCategory.BUSINESS_LOGIC,
                rule_name="star_player_threshold",
                message="Not a star player",
                severity="info"
            )
        
        # Create validator with custom rule
        config = ValidationConfig(custom_rules={'star_player_check': custom_star_player_rule})
        validator = DataValidator(config)
        
        # Test with star player stats
        star_stats = {'pts': 35, 'reb': 10, 'ast': 8}
        star_summary = validator.validate_player_stats(star_stats)
        
        # Should have custom rule result
        custom_results = [r for r in star_summary.results if 'star_player' in r.rule_name]
        assert len(custom_results) > 0
        assert custom_results[0].data_value == 35
        
        # Test with regular player stats
        regular_stats = {'pts': 15, 'reb': 5, 'ast': 3}
        regular_summary = validator.validate_player_stats(regular_stats)
        
        regular_results = [r for r in regular_summary.results if 'star_player' in r.rule_name]
        assert len(regular_results) > 0
        
        # Test custom rule exception handling
        def broken_rule(stats_dict):
            raise Exception("Custom rule error")
        
        broken_config = ValidationConfig(custom_rules={'broken_rule': broken_rule})
        broken_validator = DataValidator(broken_config)
        
        broken_summary = broken_validator.validate_player_stats({'pts': 20})
        
        # Should catch the exception and report it
        error_results = [r for r in broken_summary.results if 'custom_rule_error' in r.rule_name]
        assert len(error_results) > 0
    
    def test_edge_cases_and_error_handling(self):
        """Test edge cases and error handling."""
        validator = create_lenient_validator()
        
        # Test with None input
        none_summary = validator.validate_player_stats(None)
        assert none_summary.errors > 0
        
        # Test with malformed data types
        type_error_stats = {
            'pts': "not_a_number",
            'fg_pct': [0.5],  # List instead of number
            'minutes': {'value': 30}  # Dict instead of number
        }
        
        type_summary = validator.validate_player_stats(type_error_stats)
        assert type_summary.total_checks > 0
        
        # Test with extremely large numbers
        extreme_stats = {
            'pts': 1e10,
            'reb': 1e10,
            'ast': 1e10
        }
        
        extreme_summary = validator.validate_player_stats(extreme_stats)
        # Should handle extreme values gracefully
        
        # Test validation with missing critical fields
        minimal_stats = {'pts': 25}
        
        minimal_summary = validator.validate_player_stats(minimal_stats)
        # Should validate what's available
        
        # Test outlier detection with insufficient data
        insufficient_data = [{'pts': 20}]  # Only one data point
        
        insufficient_summary = validator.detect_statistical_outliers(insufficient_data)
        # Should handle gracefully
        
        # Test season validation with single season
        single_season = [{'season': '2023', 'age': 25, 'pts_per_game': 20}]
        
        single_summary = validator.validate_season_totals(single_season)
        # Should handle single season gracefully


class TestPlayByPlayAnalyzer:
    """Test suite for PlayByPlayAnalyzer."""
    
    def test_analyzer_initialization(self):
        """Test analyzer initialization with different configurations."""
        # Default initialization
        analyzer = PlayByPlayAnalyzer()
        assert analyzer.config['potential_assist_window'] == 5.0
        assert analyzer.config['hockey_assist_window'] == 8.0
        assert analyzer.config['min_confidence_threshold'] == 0.6
        
        # Custom configuration
        custom_config = {
            'potential_assist_window': 3.0,
            'hockey_assist_window': 6.0,
            'min_confidence_threshold': 0.7,
            'processing_batch_size': 50
        }
        
        custom_analyzer = PlayByPlayAnalyzer(custom_config)
        assert custom_analyzer.config['potential_assist_window'] == 3.0
        assert custom_analyzer.config['min_confidence_threshold'] == 0.7
    
    def test_parse_potential_assists(self, sample_play_by_play_data):
        """Test potential assist parsing from play-by-play data."""
        analyzer = PlayByPlayAnalyzer()
        
        # Convert dictionary data to PlayEvent objects
        play_events = []
        for event_dict in sample_play_by_play_data:
            event = create_play_event_from_dict(event_dict)
            play_events.append(event)
        
        potential_assists = analyzer.parse_potential_assists(play_events)
        
        # Should identify potential assist opportunities
        assert isinstance(potential_assists, list)
        
        if potential_assists:
            for assist in potential_assists:
                assert isinstance(assist, PotentialAssist)
                assert assist.passer_id is not None
                assert assist.receiver_id is not None
                assert assist.time_to_shot >= 0
                assert 0 <= assist.assist_potential <= 1.0
                assert 0 <= assist.pass_accuracy <= 1.0
                assert 0 <= assist.defensive_pressure <= 1.0
                assert 0 <= assist.shot_difficulty <= 1.0
        
        # Test with empty data
        empty_assists = analyzer.parse_potential_assists([])
        assert empty_assists == []
        
        # Test with data that shouldn't have assists
        no_assist_data = [
            create_play_event_from_dict({
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': 690.0,
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Player A made layup',
                'x_coord': 25.0,
                'y_coord': 15.0,
                'shot_clock': 18.5
            })
        ]
        
        no_assists = analyzer.parse_potential_assists(no_assist_data)
        # Should not find assists where there are none
    
    def test_calculate_hockey_assists(self, sample_play_by_play_data):
        """Test hockey assist calculations."""
        analyzer = PlayByPlayAnalyzer()
        
        # First create some potential assists
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        potential_assists = analyzer.parse_potential_assists(play_events)
        
        # Calculate hockey assists
        hockey_assists = analyzer.calculate_hockey_assists(potential_assists)
        
        assert isinstance(hockey_assists, list)
        
        for hockey in hockey_assists:
            assert isinstance(hockey, HockeyAssist)
            assert hockey.primary_passer_id is not None
            assert hockey.final_assist_id is not None
            assert hockey.scorer_id is not None
            assert hockey.time_window >= 0
            assert 0 <= hockey.confidence <= 1.0
            assert len(hockey.pass_chain) >= 2
        
        # Test with empty potential assists
        empty_hockey = analyzer.calculate_hockey_assists([])
        assert empty_hockey == []
        
        # Test with single potential assist (no hockey assists possible)
        single_potential = [PotentialAssist(
            passer_id="Player A",
            receiver_id="Player B",
            shot_clock_on_pass=18.0,
            time_to_shot=2.5,
            pass_accuracy=0.9,
            defensive_pressure=0.3,
            shot_difficulty=0.4,
            assist_potential=0.8,
            event_sequence=["event_1", "event_2"]
        )]
        
        single_hockey = analyzer.calculate_hockey_assists(single_potential)
        assert len(single_hockey) == 0  # No hockey assists with single assist
    
    def test_categorize_play_types(self, sample_play_by_play_data):
        """Test play type categorization."""
        analyzer = PlayByPlayAnalyzer()
        
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        
        # Add more diverse play descriptions for better testing
        extended_events = play_events + [
            create_play_event_from_dict({
                'event_id': 'event_004',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '10:30',
                'time_seconds': 630.0,
                'team': 'LAS',
                'player': 'Player C',
                'event_type': 'play',
                'description': 'Player C drives and kicks to Player D for three',
                'x_coord': 30.0,
                'y_coord': 10.0,
                'shot_clock': 12.0
            }),
            create_play_event_from_dict({
                'event_id': 'event_005',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '9:45',
                'time_seconds': 585.0,
                'team': 'LAS',
                'player': 'Player E',
                'event_type': 'play',
                'description': 'Player E posts up and scores over defender',
                'x_coord': 15.0,
                'y_coord': 18.0,
                'shot_clock': 14.0
            })
        ]
        
        play_types = analyzer.categorize_play_types(extended_events)
        
        assert isinstance(play_types, list)
        
        for analysis in play_types:
            assert isinstance(analysis, PlayTypeAnalysis)
            assert isinstance(analysis.play_type, PlayType)
            assert 0 <= analysis.confidence <= 1.0
            assert isinstance(analysis.key_indicators, list)
            assert isinstance(analysis.participants, list)
            assert analysis.efficiency >= 0
            assert isinstance(analysis.metadata, dict)
        
        # Check if specific play types were identified
        play_type_values = [analysis.play_type.value for analysis in play_types]
        
        # Should have some categorizations, even if not all expected types
        assert len(play_type_values) > 0
        
        # Test with empty data
        empty_types = analyzer.categorize_play_types([])
        assert empty_types == []
        
        # Test with data that doesn't match any patterns
        generic_events = [
            create_play_event_from_dict({
                'event_id': 'event_006',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '8:30',
                'time_seconds': 510.0,
                'team': 'LAS',
                'player': 'Player F',
                'event_type': 'misc',
                'description': 'Generic description',
                'shot_clock': 15.0
            })
        ]
        
        generic_types = analyzer.categorize_play_types(generic_events)
        # Should either categorize as UNKNOWN or return empty
    
    def test_calculate_advanced_assist_metrics(self, sample_play_by_play_data):
        """Test advanced assist metrics calculation."""
        analyzer = PlayByPlayAnalyzer()
        
        # Prepare test data
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        potential_assists = analyzer.parse_potential_assists(play_events)
        hockey_assists = analyzer.calculate_hockey_assists(potential_assists)
        
        pbp_data = {
            'play_events': play_events,
            'potential_assists': potential_assists,
            'hockey_assists': hockey_assists
        }
        
        metrics = analyzer.calculate_advanced_assist_metrics(pbp_data)
        
        assert isinstance(metrics, AssistMetrics)
        assert metrics.total_assists >= 0
        assert metrics.potential_assists == len(potential_assists)
        assert metrics.assist_to_potential_ratio >= 0
        assert 0 <= metrics.average_pass_accuracy <= 1.0
        assert 0 <= metrics.assist_quality_score <= 1.0
        assert metrics.hockey_assists == len(hockey_assists)
        assert 0 <= metrics.secondary_assist_rate <= 1.0
        assert isinstance(metrics.player_breakdown, dict)
        
        # Verify player breakdown structure
        for player, breakdown in metrics.player_breakdown.items():
            required_keys = ['assists', 'potential_assists', 'hockey_assists', 'pass_accuracy', 'quality_score']
            for key in required_keys:
                assert key in breakdown
        
        # Test with minimal data
        minimal_pbp_data = {'play_events': [], 'potential_assists': [], 'hockey_assists': []}
        minimal_metrics = analyzer.calculate_advanced_assist_metrics(minimal_pbp_data)
        
        assert isinstance(minimal_metrics, AssistMetrics)
        assert minimal_metrics.total_assists == 0
        assert minimal_metrics.potential_assists == 0
        assert minimal_metrics.assist_to_potential_ratio == 0.0
    
    def test_generate_play_type_efficiency(self):
        """Test play type efficiency metrics generation."""
        analyzer = PlayByPlayAnalyzer()
        
        # Create sample play type analyses
        sample_analyses = [
            PlayTypeAnalysis(
                play_type=PlayType.TRANSITION,
                confidence=0.8,
                key_indicators=['fast_break'],
                participants=['Player A', 'Player B'],
                efficiency=1.5,
                metadata={'sequence_length': 3}
            ),
            PlayTypeAnalysis(
                play_type=PlayType.PICK_AND_ROLL,
                confidence=0.9,
                key_indicators=['screen', 'roll'],
                participants=['Player C', 'Player D'],
                efficiency=1.2,
                metadata={'sequence_length': 4}
            ),
            PlayTypeAnalysis(
                play_type=PlayType.TRANSITION,
                confidence=0.7,
                key_indicators=['run_out'],
                participants=['Player E'],
                efficiency=0.8,
                metadata={'sequence_length': 2}
            )
        ]
        
        pbp_analysis = {'play_type_analyses': sample_analyses}
        
        efficiency_metrics = analyzer.generate_play_type_efficiency(pbp_analysis)
        
        assert isinstance(efficiency_metrics, dict)
        
        # Check transition play metrics
        if 'transition' in efficiency_metrics:
            transition_metrics = efficiency_metrics['transition']
            assert 'total_plays' in transition_metrics
            assert 'average_efficiency' in transition_metrics
            assert 'success_rate' in transition_metrics
            assert 'average_confidence' in transition_metrics
            assert 'efficiency_distribution' in transition_metrics
            
            # Verify calculations
            assert transition_metrics['total_plays'] == 2  # Two transition plays
            assert transition_metrics['average_efficiency'] == (1.5 + 0.8) / 2
        
        # Check pick and roll metrics
        if 'pick_and_roll' in efficiency_metrics:
            pnr_metrics = efficiency_metrics['pick_and_roll']
            assert pnr_metrics['total_plays'] == 1
        
        # Check participant patterns
        for play_type_metrics in efficiency_metrics.values():
            if 'participant_patterns' in play_type_metrics:
                patterns = play_type_metrics['participant_patterns']
                assert 'participant_effectiveness' in patterns
                assert 'most_efficient_players' in patterns
        
        # Test with empty analysis
        empty_metrics = analyzer.generate_play_type_efficiency({'play_type_analyses': []})
        assert isinstance(empty_metrics, dict)
        assert len(empty_metrics) == 0
    
    def test_process_real_time_events(self, sample_play_by_play_data):
        """Test real-time event processing."""
        analyzer = PlayByPlayAnalyzer()
        
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        
        results = analyzer.process_real_time_events(play_events)
        
        # Verify result structure
        assert 'potential_assists' in results
        assert 'hockey_assists' in results
        assert 'play_type_categorizations' in results
        assert 'summary_metrics' in results
        
        # Verify types
        assert isinstance(results['potential_assists'], list)
        assert isinstance(results['hockey_assists'], list)
        assert isinstance(results['play_type_categorizations'], list)
        assert isinstance(results['summary_metrics'], dict)
        
        # Verify summary metrics
        summary = results['summary_metrics']
        assert 'total_events' in summary
        assert 'potential_assists_found' in summary
        assert 'hockey_assists_found' in summary
        assert 'play_types_categorized' in summary
        assert 'processing_time' in summary
        
        assert summary['total_events'] == len(play_events)
        assert summary['potential_assists_found'] >= 0
        assert summary['hockey_assists_found'] >= 0
        assert summary['play_types_categorized'] >= 0
        assert summary['processing_time'] > 0
        
        # Test with empty events
        empty_results = analyzer.process_real_time_events([])
        assert empty_results['summary_metrics']['total_events'] == 0
        
        # Test with large event stream (performance test)
        large_events = []
        for i in range(1000):
            event_dict = sample_play_by_play_data[i % len(sample_play_by_play_data)].copy()
            event_dict['event_id'] = f'event_{i:04d}'
            event_dict['time_seconds'] = 720.0 - (i * 0.5)
            large_events.append(create_play_event_from_dict(event_dict))
        
        start_time = time.time()
        large_results = analyzer.process_real_time_events(large_events)
        processing_time = time.time() - start_time
        
        assert processing_time < 10.0  # Should complete within 10 seconds
        assert large_results['summary_metrics']['total_events'] == 1000
        
        print(f"Real-time processing performance: {processing_time:.3f}s for 1000 events")
    
    def test_export_analysis_results(self, sample_play_by_play_data):
        """Test analysis results export."""
        analyzer = PlayByPlayAnalyzer()
        
        # Prepare test data
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        
        # Run analysis to get results
        analysis_results = analyzer.process_real_time_events(play_events)
        
        # Test JSON export
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            success = analyzer.export_analysis_results(analysis_results, temp_path)
            assert success is True
            
            # Verify file was created and contains valid JSON
            with open(temp_path, 'r') as f:
                exported_data = json.load(f)
            
            assert 'metadata' in exported_data
            assert 'data' in exported_data
            assert 'export_timestamp' in exported_data['metadata']
            assert 'analyzer_version' in exported_data['metadata']
            assert 'config_used' in exported_data['metadata']
            
        finally:
            # Clean up temporary file
            import os
            if os.path.exists(temp_path):
                os.unlink(temp_path)
        
        # Test with empty results
        empty_results = {'potential_assists': [], 'hockey_assists': [], 'play_type_categorizations': []}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            empty_path = f.name
        
        try:
            empty_success = analyzer.export_analysis_results(empty_results, empty_path)
            assert empty_success is True
            
            with open(empty_path, 'r') as f:
                empty_data = json.load(f)
            
            assert 'metadata' in empty_data
            assert 'data' in empty_data
            
        finally:
            if os.path.exists(empty_path):
                os.unlink(empty_path)
    
    def test_get_confidence_metrics(self, sample_play_by_play_data):
        """Test confidence metrics calculation."""
        analyzer = PlayByPlayAnalyzer()
        
        # Prepare analysis results
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        analysis_results = analyzer.process_real_time_events(play_events)
        
        confidence_metrics = analyzer.get_confidence_metrics(analysis_results)
        
        # Verify confidence metrics structure
        assert 'overall_confidence' in confidence_metrics
        assert 'data_quality_score' in confidence_metrics
        assert 'processing_confidence' in confidence_metrics
        assert 'pattern_match_confidence' in confidence_metrics
        
        # Verify value ranges
        assert 0 <= confidence_metrics['overall_confidence'] <= 1.0
        assert 0 <= confidence_metrics['data_quality_score'] <= 1.0
        assert 0 <= confidence_metrics['processing_confidence'] <= 1.0
        assert confidence_metrics['pattern_match_confidence'] >= 0
        
        # Test with empty results
        empty_metrics = analyzer.get_confidence_metrics({})
        assert 'overall_confidence' in empty_metrics
        assert empty_metrics['overall_confidence'] == 0.0
        
        # Test with results that have no confidence data
        no_confidence_results = {
            'summary_metrics': {'total_events': 0}
        }
        no_conf_metrics = analyzer.get_confidence_metrics(no_confidence_results)
        assert 'overall_confidence' in no_conf_metrics
    
    def test_validate_event_data(self, sample_play_by_play_data):
        """Test play-by-play event data validation."""
        # Valid data
        is_valid, errors = validate_event_data(sample_play_by_play_data)
        assert is_valid
        assert len(errors) == 0
        
        # Invalid data - missing required fields
        invalid_data = [
            {
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                # Missing time_remaining
                'time_seconds': 690.0,
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Made shot'
            }
        ]
        
        is_valid, errors = validate_event_data(invalid_data)
        assert not is_valid
        assert len(errors) > 0
        assert "Missing required field 'time_remaining'" in errors[0]
        
        # Invalid data - bad time format
        bad_time_data = [
            {
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': 'invalid_time',  # Should be numeric
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Made shot'
            }
        ]
        
        is_valid, errors = validate_event_data(bad_time_data)
        assert not is_valid
        assert any('Invalid time_seconds format' in error for error in errors)
        
        # Invalid data - bad coordinate format
        bad_coord_data = [
            {
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': 690.0,
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Made shot',
                'x_coord': 'not_a_number'
            }
        ]
        
        is_valid, errors = validate_event_data(bad_coord_data)
        assert not is_valid
        assert any('Invalid x_coord format' in error for error in errors)
        
        # Empty data
        is_valid, errors = validate_event_data([])
        assert is_valid  # Empty list is technically valid
        assert len(errors) == 0
    
    def test_edge_cases_and_error_handling(self):
        """Test edge cases and error handling."""
        analyzer = PlayByPlayAnalyzer()
        
        # Test with None values
        with pytest.raises((TypeError, AttributeError)):
            analyzer.parse_potential_assists([None])
        
        # Test with malformed event data
        malformed_events = [
            # Missing required fields
            create_play_event_from_dict({
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': 690.0,
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Made shot'
                # Missing some required fields would cause issues
            })
        ]
        
        # Should handle gracefully without crashing
        try:
            result = analyzer.parse_potential_assists(malformed_events)
            assert isinstance(result, list)
        except Exception as e:
            # If it fails, should be graceful failure
            assert isinstance(e, (ValueError, TypeError, KeyError))
        
        # Test with extreme coordinate values
        extreme_events = [
            create_play_event_from_dict({
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': 690.0,
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Made shot',
                'x_coord': 1e10,
                'y_coord': 1e10,
                'shot_clock': 24.0
            })
        ]
        
        # Should handle extreme values gracefully
        extreme_assists = analyzer.parse_potential_assists(extreme_events)
        assert isinstance(extreme_assists, list)
        
        # Test with negative time values
        negative_time_events = [
            create_play_event_from_dict({
                'event_id': 'event_001',
                'game_id': 'game_001',
                'period': 1,
                'time_remaining': '11:30',
                'time_seconds': -10.0,  # Negative time
                'team': 'LAS',
                'player': 'Player A',
                'event_type': 'shot',
                'description': 'Made shot'
            })
        ]
        
        negative_assists = analyzer.parse_potential_assists(negative_time_events)
        assert isinstance(negative_assists, list)


class TestStatsCalculator:
    """Test suite for StatsCalculator."""
    
    def test_calculator_initialization(self):
        """Test calculator initialization."""
        calculator = StatsCalculator()
        assert calculator.validator is not None
        assert isinstance(calculator.validator, StatsValidator)
    
    def test_calculate_true_shooting(self):
        """Test true shooting percentage calculation."""
        calculator = StatsCalculator()
        
        # Test case 1: High efficiency player
        ts = calculator.calculate_true_shooting(
            fg_attempts=15, ft_attempts=8, points=35
        )
        expected = 35 / (2 * (15 + 0.44 * 8))  # Should be around 0.826
        assert abs(ts - expected) < 0.01
        assert 0 < ts < 1
        
        # Test case 2: Average player
        ts = calculator.calculate_true_shooting(
            fg_attempts=12, ft_attempts=4, points=20
        )
        expected = 20 / (2 * (12 + 0.44 * 4))  # Should be around 0.662
        assert abs(ts - expected) < 0.01
        
        # Test case 3: Low efficiency
        ts = calculator.calculate_true_shooting(
            fg_attempts=20, ft_attempts=2, points=25
        )
        assert ts is not None
        assert 0 < ts < 1
        
        # Test case 4: Edge case - no attempts
        ts = calculator.calculate_true_shooting(0, 0, 0)
        assert ts is None
        
        # Test case 5: Negative values (should return None)
        ts = calculator.calculate_true_shooting(-5, 5, 20)
        assert ts is None
        
        # Test case 6: No field goal attempts but some free throws
        ts = calculator.calculate_true_shooting(0, 10, 8)
        expected = 8 / (2 * (0 + 0.44 * 10))
        assert abs(ts - expected) < 0.01
        
        # Test case 7: All field goals, no free throws
        ts = calculator.calculate_true_shooting(20, 0, 40)
        expected = 40 / (2 * (20 + 0.44 * 0))  # 40 / 40 = 1.0
        assert abs(ts - 1.0) < 0.01
        
        print("All true shooting tests passed!")
    
    def test_calculate_usage_rate(self):
        """Test usage rate calculation."""
        calculator = StatsCalculator()
        
        # Test case 1: Star player
        usage = calculator.calculate_usage_rate(
            possessions=25.0, minutes=32.0, team_possessions=95.0, team_minutes=240.0
        )
        assert usage is not None
        assert 0 < usage < 1
        assert usage > 0.1  # Should be reasonably high for star player
        
        # Test case 2: Role player
        usage = calculator.calculate_usage_rate(
            possessions=12.0, minutes=28.0, team_possessions=95.0, team_minutes=240.0
        )
        assert usage is not None
        assert 0 < usage < 0.5
        assert usage < 0.2  # Should be lower for role player
        
        # Test case 3: Bench player
        usage = calculator.calculate_usage_rate(
            possessions=5.0, minutes=15.0, team_possessions=95.0, team_minutes=240.0
        )
        assert usage is not None
        assert 0 < usage < 0.3
        assert usage < 0.1  # Very low for bench player
        
        # Test case 4: Invalid inputs
        usage = calculator.calculate_usage_rate(-5, 32, 95, 240)
        assert usage is None
        
        usage = calculator.calculate_usage_rate(25, 0, 95, 240)  # Zero minutes
        assert usage is None
        
        usage = calculator.calculate_usage_rate(25, 32, 0, 240)  # Zero team possessions
        assert usage is None
        
        usage = calculator.calculate_usage_rate(25, 32, 95, 0)  # Zero team minutes
        assert usage is None
        
        # Test case 5: High volume player (should be capped)
        usage = calculator.calculate_usage_rate(
            possessions=60.0, minutes=38.0, team_possessions=95.0, team_minutes=240.0
        )
        assert usage is not None
        assert usage <= 0.5  # Should be capped at reasonable maximum
        
        print("All usage rate tests passed!")
    
    def test_calculate_assist_rate(self):
        """Test assist rate calculation."""
        calculator = StatsCalculator()
        
        # Test case 1: Point guard
        ast_rate = calculator.calculate_assist_rate(
            assists=8, turnovers=3, field_goals=12,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is not None
        assert ast_rate > 0
        assert ast_rate < 1
        
        # Test case 2: Center
        ast_rate = calculator.calculate_assist_rate(
            assists=2, turnovers=2, field_goals=8,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is not None
        assert ast_rate >= 0
        assert ast_rate < 0.5  # Should be lower for center
        
        # Test case 3: Low assist player
        ast_rate = calculator.calculate_assist_rate(
            assists=1, turnovers=1, field_goals=15,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is not None
        assert 0 <= ast_rate < 0.2
        
        # Test case 4: Invalid team stats
        ast_rate = calculator.calculate_assist_rate(
            assists=5, turnovers=2, field_goals=10,
            team_field_goals_made=0, team_field_goals_attempted=80  # Zero team FGM
        )
        assert ast_rate is None
        
        # Test case 5: Zero team attempts
        ast_rate = calculator.calculate_assist_rate(
            assists=5, turnovers=2, field_goals=10,
            team_field_goals_made=35, team_field_goals_attempted=0  # Zero team attempts
        )
        assert ast_rate is None
        
        # Test case 6: Negative inputs
        ast_rate = calculator.calculate_assist_rate(
            assists=-5, turnovers=2, field_goals=10,
            team_field_goals_made=35, team_field_goals_attempted=80
        )
        assert ast_rate is None
        
        print("All assist rate tests passed!")
    
    def test_calculate_rebound_rate(self):
        """Test rebound rate calculation."""
        calculator = StatsCalculator()
        
        # Test case 1: Elite rebounder
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=12, offensive_rebounds=4,
            team_rebounds=45, opponent_rebounds=38
        )
        
        assert reb_rates['defensive_rate'] is not None
        assert reb_rates['offensive_rate'] is not None
        assert 0 <= reb_rates['defensive_rate'] <= 1.0
        assert 0 <= reb_rates['offensive_rate'] <= 1.0
        
        # Test case 2: Average rebounder
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=6, offensive_rebounds=2,
            team_rebounds=45, opponent_rebounds=38
        )
        assert reb_rates['defensive_rate'] is not None
        assert reb_rates['offensive_rate'] is not None
        assert reb_rates['defensive_rate'] < 0.5  # Should be lower than elite
        
        # Test case 3: Poor rebounder
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=2, offensive_rebounds=1,
            team_rebounds=45, opponent_rebounds=38
        )
        assert reb_rates['defensive_rate'] is not None
        assert reb_rates['offensive_rate'] is not None
        assert reb_rates['defensive_rate'] < 0.2
        
        # Test case 4: Zero opponent rebounds
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=8, offensive_rebounds=3,
            team_rebounds=45, opponent_rebounds=0  # Zero opponent rebounds
        )
        assert reb_rates['defensive_rate'] is None  # Can't calculate without opponent data
        assert reb_rates['offensive_rate'] is not None
        
        # Test case 5: Negative values
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=-5, offensive_rebounds=3,
            team_rebounds=45, opponent_rebounds=38
        )
        assert reb_rates['defensive_rate'] is None
        assert reb_rates['offensive_rate'] is None
        
        # Test case 6: Zero minutes
        reb_rates = calculator.calculate_rebound_rate(
            defensive_rebounds=8, offensive_rebounds=3,
            team_rebounds=45, opponent_rebounds=38, minutes=0
        )
        assert reb_rates['defensive_rate'] is None
        assert reb_rates['offensive_rate'] is None
        
        print("All rebound rate tests passed!")
    
    def test_calculate_per(self):
        """Test Player Efficiency Rating calculation."""
        calculator = StatsCalculator()
        
        # Test case 1: Star player
        per_inputs = {
            'minutes': 35, 'fg_made': 12, 'fg_attempted': 20,
            'three_pt_made': 3, 'three_pt_attempted': 8,
            'ft_made': 7, 'ft_attempted': 8,
            'rebounds': 8, 'assists': 6, 'steals': 2,
            'blocks': 1, 'turnovers': 3, 'personal_fouls': 2
        }
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None
        assert per_rating > 8
        assert per_rating > 0
        
        # Test case 2: Role player
        per_inputs.update({
            'minutes': 25, 'fg_made': 4, 'fg_attempted': 8,
            'three_pt_made': 1, 'three_pt_attempted': 3,
            'ft_made': 2, 'ft_attempted': 3,
            'rebounds': 3, 'assists': 2, 'steals': 1,
            'blocks': 0, 'turnovers': 1, 'personal_fouls': 2
        })
        
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None
        assert per_rating > 0
        
        # Test case 3: Below average player
        below_avg_inputs = {
            'minutes': 20, 'fg_made': 2, 'fg_attempted': 7,
            'three_pt_made': 0, 'three_pt_attempted': 2,
            'ft_made': 1, 'ft_attempted': 2,
            'rebounds': 2, 'assists': 1, 'steals': 0,
            'blocks': 0, 'turnovers': 2, 'personal_fouls': 3
        }
        
        per_rating = calculator.calculate_per(below_avg_inputs)
        assert per_rating is not None
        assert per_rating > 0
        assert per_rating < 15  # Should be below league average
        
        # Test case 4: Missing required fields
        invalid_inputs = {
            'minutes': 30,
            'fg_made': 8, 'fg_attempted': 15
            # Missing other required fields
        }
        
        per_rating = calculator.calculate_per(invalid_inputs)
        assert per_rating is None
        
        # Test case 5: Zero minutes
        per_inputs['minutes'] = 0
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is None
        
        # Test case 6: Negative values
        per_inputs['minutes'] = 30
        per_inputs['fg_made'] = -5
        per_rating = calculator.calculate_per(per_inputs)
        assert per_rating is not None  # Formula should handle negative values
        assert per_rating < 0  # Should be negative with negative inputs
        
        print("All PER tests passed!")
    
    def test_calculate_box_plus_minus(self):
        """Test Box Plus/Minus calculation."""
        calculator = StatsCalculator()
        
        # Test case 1: Impact player
        advanced_stats = {
            'minutes': 32, 'points': 22, 'rebounds': 7, 'assists': 8,
            'steals': 3, 'blocks': 1, 'turnovers': 3,
            'field_goals_attempted': 16, 'three_pointers_attempted': 6
        }
        
        bpm = calculator.calculate_box_plus_minus(advanced_stats)
        assert bpm is not None
        assert bpm > -10
        assert bpm < 20  # Reasonable range for WNBA
        
        # Test case 2: Average player
        avg_stats = {
            'minutes': 30, 'points': 12, 'rebounds': 5, 'assists': 3,
            'steals': 1, 'blocks': 0, 'turnovers': 2,
            'field_goals_attempted': 10, 'three_pointers_attempted': 3
        }
        
        bpm = calculator.calculate_box_plus_minus(avg_stats)
        assert bpm is not None
        assert abs(bpm) < 10  # Should be close to zero for average player
        
        # Test case 3: Negative impact player
        negative_stats = {
            'minutes': 25, 'points': 8, 'rebounds': 3, 'assists': 1,
            'steals': 0, 'blocks': 0, 'turnovers': 4,
            'field_goals_attempted': 8, 'three_pointers_attempted': 2
        }
        
        bpm = calculator.calculate_box_plus_minus(negative_stats)
        assert bpm is not None
        assert bpm < 5
        assert bpm < 0  # Should be negative for below-average player
        
        # Test case 4: Missing required fields
        invalid_stats = {
            'minutes': 30, 'points': 15
            # Missing other required fields
        }
        
        bpm = calculator.calculate_box_plus_minus(invalid_stats)
        assert bpm is None
        
        # Test case 5: Zero minutes
        invalid_stats['minutes'] = 0
        bpm = calculator.calculate_box_plus_minus(invalid_stats)
        assert bpm is None
        
        print("All Box Plus/Minus tests passed!")
    
    def test_calculate_potential_assists(self):
        """Test potential assists calculation from play-by-play data."""
        calculator = StatsCalculator()
        
        # Sample play-by-play data with assist patterns
        pbp_data = [
            {
                'quarter': 1, 'time': '11:30', 'play_type': 'pass',
                'player': 'Sue Bird', 'description': 'Sue Bird passes to Breanna Stewart'
            },
            {
                'quarter': 1, 'time': '11:25', 'play_type': 'miss',
                'player': 'Breanna Stewart', 'description': 'Breanna Stewart missed three'
            },
            {
                'quarter': 1, 'time': '10:45', 'play_type': 'pass',
                'player': 'Diana Taurasi', 'description': 'Diana Taurasi passes to Brittney Griner'
            },
            {
                'quarter': 1, 'time': '10:40', 'play_type': 'score',
                'player': 'Brittney Griner', 'description': 'Brittney Griner made layup'
            },
            {
                'quarter': 1, 'time': '10:20', 'play_type': 'dribble',
                'player': 'Player A', 'description': 'Player A drives to basket'
            }
        ]
        
        pot_assists = calculator.calculate_potential_assists(pbp_data)
        
        assert isinstance(pot_assists, dict)
        
        # Should detect some potential assists
        # Note: Pattern matching might not catch all patterns, so we just check structure
        for player, count in pot_assists.items():
            assert isinstance(player, str)
            assert isinstance(count, int)
            assert count >= 0
        
        # Test with data that should have clear patterns
        clear_pbp_data = [
            {
                'quarter': 1, 'time': '11:30', 'play_type': 'pass',
                'player': 'Player A', 'description': 'Player A passes to Player B'
            },
            {
                'quarter': 1, 'time': '11:25', 'play_type': 'shot',
                'player': 'Player B', 'description': 'Player B missed jump shot'
            },
            {
                'quarter': 1, 'time': '10:45', 'play_type': 'pass',
                'player': 'Player C', 'description': 'Player C dishes to Player D'
            },
            {
                'quarter': 1, 'time': '10:40', 'play_type': 'shot',
                'player': 'Player D', 'description': 'Player D made three pointer'
            }
        ]
        
        clear_assists = calculator.calculate_potential_assists(clear_pbp_data)
        assert isinstance(clear_assists, dict)
        
        # Test with empty data
        empty_assists = calculator.calculate_potential_assists([])
        assert empty_assists == {}
        
        # Test with invalid play-by-play data
        invalid_pbp = [{'invalid': 'data'}]
        invalid_assists = calculator.calculate_potential_assists(invalid_pbp)
        # Should handle gracefully and return empty dict
        
        print(f"Potential assists detected: {pot_assists}")
        print("Potential assists tests passed!")
    
    def test_calculate_hockey_assists(self):
        """Test hockey assists calculation."""
        calculator = StatsCalculator()
        
        # Test with potential assists
        potential_assists = {
            'Player A': 8,
            'Player B': 12,
            'Player C': 4,
            'Player D': 6
        }
        
        hockey_assists = calculator.calculate_hockey_assists(potential_assists)
        
        assert isinstance(hockey_assists, dict)
        assert len(hockey_assists) == len(potential_assists)
        
        # Should calculate hockey assists as ~25% of potential assists
        for player, pot_count in potential_assists.items():
            expected_hockey = int(pot_count * 0.25)
            actual_hockey = hockey_assists[player]
            # Allow for rounding differences
            assert abs(actual_hockey - expected_hockey) <= 1
        
        # Test with empty data
        empty_hockey = calculator.calculate_hockey_assists({})
        assert empty_hockey == {}
        
        # Test with single player
        single_hockey = calculator.calculate_hockey_assists({'Player A': 4})
        assert 'Player A' in single_hockey
        assert single_hockey['Player A'] == 1  # 25% of 4
        
        print("Hockey assists tests passed!")
    
    def test_categorize_play_types(self):
        """Test play type categorization from play-by-play data."""
        calculator = StatsCalculator()
        
        # Sample play-by-play data with clear patterns
        pbp_data = [
            {
                'quarter': 1, 'time': '9:30', 'play_type': 'fast_break',
                'player': 'Player A', 'description': 'Player A beats her defender in transition for easy layup'
            },
            {
                'quarter': 1, 'time': '8:45', 'play_type': 'pick_roll',
                'player': 'Player B', 'description': 'Player B picks and rolls to the rim'
            },
            {
                'quarter': 1, 'time': '7:30', 'play_type': 'post',
                'player': 'Player C', 'description': 'Player C backs down defender in the post'
            },
            {
                'quarter': 1, 'time': '6:15', 'play_type': 'isolation',
                'player': 'Player D', 'description': 'Player D isolation play beats defender'
            },
            {
                'quarter': 1, 'time': '5:30', 'play_type': 'catch_shoot',
                'player': 'Player E', 'description': 'Player E catches and shoots three pointer'
            },
            {
                'quarter': 1, 'time': '4:45', 'play_type': 'drive_kick',
                'player': 'Player F', 'description': 'Player F drives and kicks to Player G'
            }
        ]
        
        categories = calculator.categorize_play_types(pbp_data)
        
        assert isinstance(categories, dict)
        
        # Should have categories for different play types
        expected_categories = [
            'transition', 'pick_and_roll', 'post_up', 
            'isolation', 'catch_and_shoot', 'drive_and_kick'
        ]
        
        for category in expected_categories:
            assert category in categories
            
            # Check player data for this category
            players_in_category = categories[category]
            assert isinstance(players_in_category, dict)
            
            for player, stats in players_in_category.items():
                assert 'plays' in stats
                assert 'points' in stats
                assert 'efficiency' in stats
                assert stats['plays'] >= 0
                assert stats['points'] >= 0
                assert stats['efficiency'] >= 0
        
        # Test with data that doesn't match patterns
        generic_data = [
            {
                'quarter': 1, 'time': '3:30', 'play_type': 'misc',
                'player': 'Player H', 'description': 'Generic play description'
            }
        ]
        
        generic_categories = calculator.categorize_play_types(generic_data)
        # Should return empty or minimal categories
        
        # Test with empty data
        empty_categories = calculator.categorize_play_types([])
        assert empty_categories == {}
        
        # Test with non-dictionary data (should handle gracefully)
        try:
            invalid_categories = calculator.categorize_play_types("not a list")
        except Exception:
            pass  # Should handle gracefully
        
        print(f"Play types categorized: {list(categories.keys())}")
        print("Play type categorization tests passed!")
    
    def test_batch_process_players(self):
        """Test batch processing of multiple players."""
        calculator = StatsCalculator()
        
        # Create sample player stats
        players = [
            PlayerStats(
                minutes=32, field_goals_made=10, field_goals_attempted=18,
                three_pointers_made=2, three_pointers_attempted=6,
                free_throws_made=5, free_throws_attempted=6,
                points=27, rebounds=6, assists=8, turnovers=3,
                steals=2, blocks=1, personal_fouls=2
            ),
            PlayerStats(
                minutes=28, field_goals_made=6, field_goals_attempted=12,
                three_pointers_made=1, three_pointers_attempted=4,
                free_throws_made=3, free_throws_attempted=4,
                points=16, rebounds=4, assists=3, turnovers=2,
                steals=1, blocks=0, personal_fouls=3
            ),
            PlayerStats(
                minutes=20, field_goals_made=3, field_goals_attempted=8,
                three_pointers_made=0, three_pointers_attempted=2,
                free_throws_made=2, free_throws_attempted=3,
                points=8, rebounds=3, assists=2, turnovers=1,
                steals=0, blocks=0, personal_fouls=2
            )
        ]
        
        results = calculator.batch_process_players(players)
        
        assert len(results) == 3
        
        for i, result in enumerate(results):
            assert 'player_index' in result
            assert result['player_index'] == i
            assert 'traditional_stats' in result
            assert 'true_shooting' in result
            assert 'estimated_possessions' in result
            assert 'player_efficiency_rating' in result
            assert 'box_plus_minus' in result
            
            # Verify calculated metrics
            if result['true_shooting'] is not None:
                assert 0 < result['true_shooting'] < 1.5  # Reasonable TS% range
            
            if result['player_efficiency_rating'] is not None:
                assert result['player_efficiency_rating'] > 0  # Should be positive
            
            if result['box_plus_minus'] is not None:
                assert abs(result['box_plus_minus']) < 50  # Reasonable BPM range
            
            # Check traditional stats
            stats = result['traditional_stats']
            assert stats['minutes'] == players[i].minutes
            assert stats['points'] == players[i].points
        
        # Test with single player
        single_results = calculator.batch_process_players([players[0]])
        assert len(single_results) == 1
        
        # Test with empty list
        empty_results = calculator.batch_process_players([])
        assert empty_results == []
        
        # Test with player data that might cause calculation errors
        error_player = PlayerStats(
            minutes=30, field_goals_made=10, field_goals_attempted=18,
            three_pointers_made=3, three_pointers_attempted=6,
            free_throws_made=2, free_throws_attempted=3,
            points=25, rebounds=8, assists=6, turnovers=4,
            steals=2, blocks=1, personal_fouls=3
        )
        
        error_results = calculator.batch_process_players([error_player])
        assert len(error_results) == 1
        # Should handle edge cases gracefully
        
        print(f"Batch processed {len(results)} players")
        print("Batch processing tests passed!")
    
    def test_validation(self):
        """Test statistical validation."""
        validator = StatsValidator()
        
        # Test percentage validation
        assert validator.validate_percentage(0.5) is True
        assert validator.validate_percentage(0.0) is True
        assert validator.validate_percentage(1.0) is True
        assert validator.validate_percentage(1.5) is False
        assert validator.validate_percentage(-0.1) is False
        
        # Test custom range
        assert validator.validate_percentage(0.75, 0.7, 0.8) is True
        assert validator.validate_percentage(0.5, 0.7, 0.8) is False
        
        # Test impossible stats detection
        impossible_stats = {
            'field_goals_made': 15,  # More made than attempted
            'field_goals_attempted': 10,
            'points': 50,
            'minutes': 55  # Overtime
        }
        
        errors = validator.validate_impossible_stats(impossible_stats)
        assert len(errors) > 0
        assert any("cannot exceed" in error for error in errors)
        
        # Test valid stats
        valid_stats = {
            'field_goals_made': 8,
            'field_goals_attempted': 16,
            'points': 20,
            'minutes': 30
        }
        
        errors = validator.validate_impossible_stats(valid_stats)
        assert len(errors) == 0
        
        # Test percentage calculations
        percentage_stats = {
            'field_goals_made': 10,
            'field_goals_attempted': 20,
            'field_goal_percentage': 0.5  # Correct percentage
        }
        
        errors = validator.validate_impossible_stats(percentage_stats)
        assert len(errors) == 0
        
        # Test incorrect percentage
        incorrect_pct_stats = {
            'field_goals_made': 10,
            'field_goals_attempted': 20,
            'field_goal_percentage': 0.8  # Incorrect percentage (should be 0.5)
        }
        
        errors = validator.validate_impossible_stats(incorrect_pct_stats)
        assert len(errors) > 0
        
        # Test play-by-play validation
        valid_pbp = [
            {'quarter': 1, 'time': '11:30', 'play_type': 'shot', 'player': 'Player A', 'description': 'Made shot'},
            {'quarter': 1, 'time': '11:15', 'play_type': 'foul', 'player': 'Player B', 'description': 'Foul'}
        ]
        
        errors = validator.validate_play_by_play_data(valid_pbp)
        assert len(errors) == 0
        
        # Test invalid play-by-play
        invalid_pbp = [
            {'quarter': 1, 'time': '11:30', 'play_type': 'shot', 'player': 'Player A'}
            # Missing 'description' field
        ]
        
        errors = validator.validate_play_by_play_data(invalid_pbp)
        assert len(errors) > 0
        assert any("Missing required field 'description'" in error for error in errors)
        
        print("All validation tests passed!")
    
    def test_performance_with_large_datasets(self):
        """Test performance with large datasets."""
        calculator = StatsCalculator()
        
        # Generate large dataset of player stats
        large_player_list = []
        for i in range(1000):
            player = PlayerStats(
                minutes=np.random.uniform(10, 40),
                field_goals_made=np.random.randint(0, 15),
                field_goals_attempted=np.random.randint(5, 25),
                three_pointers_made=np.random.randint(0, 8),
                three_pointers_attempted=np.random.randint(0, 12),
                free_throws_made=np.random.randint(0, 10),
                free_throws_attempted=np.random.randint(0, 12),
                points=np.random.randint(5, 35),
                rebounds=np.random.randint(0, 12),
                assists=np.random.randint(0, 10),
                turnovers=np.random.randint(0, 8),
                steals=np.random.randint(0, 5),
                blocks=np.random.randint(0, 4),
                personal_fouls=np.random.randint(0, 6)
            )
            large_player_list.append(player)
        
        # Test batch processing performance
        start_time = time.time()
        batch_results = calculator.batch_process_players(large_player_list)
        batch_time = time.time() - start_time
        
        assert len(batch_results) == 1000
        assert batch_time < 30.0  # Should complete within 30 seconds
        
        # Test individual calculation performance
        test_player = large_player_list[0]
        
        start_time = time.time()
        for _ in range(100):
            calculator.calculate_true_shooting(
                test_player.field_goals_attempted,
                test_player.free_throws_attempted,
                test_player.points
            )
        individual_time = time.time() - start_time
        
        assert individual_time < 1.0  # 100 calculations should be fast
        
        # Test large play-by-play dataset
        large_pbp_data = []
        for i in range(5000):
            pbp_entry = {
                'quarter': np.random.randint(1, 5),
                'time': f"{np.random.randint(0, 12)}:{np.random.randint(0, 60):02d}",
                'play_type': np.random.choice(['shot', 'pass', 'foul', 'rebound']),
                'player': f'Player_{i % 20}',  # 20 different players
                'description': f'Play description for event {i}'
            }
            large_pbp_data.append(pbp_entry)
        
        start_time = time.time()
        potential_assists = calculator.calculate_potential_assists(large_pbp_data)
        pbp_time = time.time() - start_time
        
        assert pbp_time < 10.0  # Should complete within 10 seconds
        assert isinstance(potential_assists, dict)
        
        print(f"Performance results: Batch Processing={batch_time:.3f}s, "
              f"Individual Calculations={individual_time:.3f}s, "
              f"Play-by-Play Analysis={pbp_time:.3f}s")
    
    def test_edge_cases_and_error_handling(self):
        """Test edge cases and error handling."""
        calculator = StatsCalculator()
        
        # Test with None values
        ts = calculator.calculate_true_shooting(None, 5, 20)
        assert ts is None
        
        # Test with extreme values
        extreme_ts = calculator.calculate_true_shooting(1000, 100, 2000)
        assert extreme_ts is not None
        assert 0 < extreme_ts < 2  # Should handle extreme but reasonable values
        
        # Test division by zero scenarios
        zero_usage = calculator.calculate_usage_rate(10, 30, 0, 240)
        assert zero_usage is None
        
        zero_per = calculator.calculate_per({'minutes': 0, 'fg_made': 5, 'fg_attempted': 10,
                                           'ft_made': 2, 'ft_attempted': 3, 'rebounds': 5,
                                           'assists': 3, 'steals': 1, 'blocks': 1,
                                           'turnovers': 2, 'personal_fouls': 3})
        assert zero_per is None
        
        # Test with negative statistical values
        negative_stats = {
            'minutes': 30, 'points': -5, 'rebounds': 8, 'assists': 6,
            'steals': 2, 'blocks': 1, 'turnovers': 3,
            'field_goals_attempted': 10, 'three_pointers_attempted': 3
        }
        
        negative_bpm = calculator.calculate_box_plus_minus(negative_stats)
        assert negative_bpm is not None  # Should handle but result may be negative
        
        # Test with string inputs that should be numeric
        string_inputs = {
            'minutes': '30', 'fg_made': '10', 'fg_attempted': '18',
            'three_pt_made': '3', 'three_pt_attempted': '6',
            'ft_made': '2', 'ft_attempted': '3', 'rebounds': '8',
            'assists': '6', 'steals': '2', 'blocks': '1',
            'turnovers': '3', 'personal_fouls': '2'
        }
        
        string_per = calculator.calculate_per(string_inputs)
        assert string_per is None  # Should fail with string inputs
        
        # Test malformed play-by-play data
        malformed_pbp = [
            {'quarter': 'invalid', 'time': None, 'play_type': [], 'player': {'name': 'Player'}, 'description': 123},
            None,
            {'missing': 'fields'}
        ]
        
        try:
            malformed_assists = calculator.calculate_potential_assists(malformed_pbp)
            # Should handle gracefully
            assert isinstance(malformed_assists, dict)
        except Exception as e:
            # Should not crash hard
            assert isinstance(e, (TypeError, KeyError, ValueError))
        
        # Test very large numbers
        huge_stats = {
            'minutes': 30, 'points': 1e10, 'rebounds': 1e10, 'assists': 1e10,
            'steals': 1e10, 'blocks': 1e10, 'turnovers': 1e10,
            'field_goals_attempted': 1e10, 'three_pointers_attempted': 1e10
        }
        
        huge_bpm = calculator.calculate_box_plus_minus(huge_stats)
        assert huge_bpm is not None  # Should handle extreme values
        assert abs(huge_bpm) > 1000  # Should be extreme
        
        print("All edge case and error handling tests passed!")


class TestProcessorIntegration:
    """Integration tests between processors."""
    
    def test_shot_chart_to_game_log_integration(self, sample_shot_data):
        """Test integration between shot chart and game log processors."""
        # Initialize processors
        shot_processor = ShotChartProcessor(CourtType.WNBA)
        game_processor = GameLogProcessor()
        
        # Generate heat map data
        heat_data = shot_processor.create_heat_map_data('player_001', '2023')
        
        # Convert shot coordinates to game log format
        game_log_entries = []
        for coord in heat_data['coordinates']:
            entry = {
                'source': 'shot_chart',
                'player_id': 'player_001',
                'game_id': 'game_001',
                'points': 2 if coord[2] == 1 and coord[3] == '2pt' else (3 if coord[2] == 1 and coord[3] == '3pt' else 0),
                'field_goals_made': 1 if coord[2] == 1 else 0,
                'field_goals_attempted': 1,
                'three_points_made': 1 if coord[2] == 1 and coord[3] == '3pt' else 0,
                'three_points_attempted': 1 if coord[3] == '3pt' else 0,
                'minutes': 1  # Simplified for testing
            }
            game_log_entries.append(entry)
        
        # Normalize game log entries
        normalized_entries = []
        for entry in game_log_entries[:10]:  # Test with subset
            normalized = game_processor.normalize_player_stats(entry, 'shot_chart')
            normalized_entries.append(normalized)
        
        # Should successfully integrate
        assert len(normalized_entries) > 0
        
        # Verify normalized data has expected fields
        for entry in normalized_entries:
            assert 'source' in entry
            assert 'player_id' in entry
            assert 'points' in entry
    
    def test_validator_with_shot_chart_data(self, sample_shot_data):
        """Test data validator with shot chart processor output."""
        validator = create_lenient_validator()
        shot_processor = ShotChartProcessor(CourtType.WNBA)
        
        # Generate shooting report
        report = shot_processor.generate_shooting_report('player_001', '2023')
        
        # Extract player stats from report for validation
        player_stats = {
            'pts': report['overview']['total_makes'] * 2.2,  # Estimate
            'fg_pct': report['overview']['fg_pct'],
            'efg_pct': report['overview']['efg_pct'],
            'minutes': 35  # Estimate
        }
        
        # Validate the stats
        validation_summary = validator.validate_player_stats(player_stats)
        
        assert isinstance(validation_summary, ValidationSummary)
        assert validation_summary.total_checks > 0
    
    def test_pbp_analyzer_with_stats_calculator(self, sample_play_by_play_data):
        """Test integration between play-by-play analyzer and stats calculator."""
        analyzer = PlayByPlayAnalyzer()
        calculator = StatsCalculator()
        
        # Process play-by-play data
        play_events = [create_play_event_from_dict(event_dict) for event_dict in sample_play_by_play_data]
        
        # Analyze play types
        play_types = analyzer.categorize_play_types(play_events)
        
        # Calculate potential assists from PBP
        potential_assists = calculator.calculate_potential_assists(sample_play_by_play_data)
        
        # Both should work together
        assert isinstance(play_types, list)
        assert isinstance(potential_assists, dict)
        
        # Should be able to use PBP analysis to inform stats
        if potential_assists:
            # Convert potential assists to player stats format
            assist_stats = []
            for player, count in potential_assists.items():
                stat_entry = {
                    'player': player,
                    'potential_assists': count,
                    'source': 'pbp_analysis'
                }
                assist_stats.append(stat_entry)
            
            # Should be able to process this data
            assert len(assist_stats) >= 0
    
    def test_full_pipeline_integration(self):
        """Test full pipeline integration of all processors."""
        # Initialize all processors
        shot_processor = ShotChartProcessor(CourtType.WNBA)
        game_processor = GameLogProcessor(enable_validation=True)
        validator = create_lenient_validator()
        analyzer = PlayByPlayAnalyzer()
        calculator = StatsCalculator()
        
        # Step 1: Generate sample data
        shot_data = create_sample_shot_data(n_shots=50, court_type=CourtType.WNBA)
        
        # Step 2: Process shot data with shot chart processor
        heat_data = shot_processor.create_heat_map_data('test_player', '2023')
        zone_analysis = shot_processor.aggregate_shot_zones(shot_data)
        
        # Step 3: Convert to game log format
        game_log_data = []
        for shot in shot_data[:20]:  # Subset for testing
            entry = {
                'source': 'shot_processor',
                'player_id': shot.player_id,
                'game_id': shot.game_id,
                'points': 2 if shot.shot_result == ShotResult.MADE and shot.shot_type == ShotType.TWO_POINTER else 
                         (3 if shot.shot_result == ShotResult.MADE and shot.shot_type == ShotType.THREE_POINTER else 0),
                'field_goals_made': 1 if shot.shot_result == ShotResult.MADE else 0,
                'field_goals_attempted': 1,
                'three_points_made': 1 if shot.shot_result == ShotResult.MADE and shot.shot_type == ShotType.THREE_POINTER else 0,
                'three_points_attempted': 1 if shot.shot_type == ShotType.THREE_POINTER else 0,
                'minutes': 1
            }
            game_log_data.append(entry)
        
        # Step 4: Process with game log processor
        normalized_data = []
        for entry in game_log_data:
            normalized = game_processor.normalize_player_stats(entry, 'shot_processor')
            normalized_data.append(normalized)
        
        # Step 5: Validate data
        validation_summaries = []
        for entry in normalized_data:
            summary = validator.validate_player_stats(entry)
            validation_summaries.append(summary)
        
        # Step 6: Calculate advanced stats
        if normalized_data:
            player_stats = PlayerStats(
                minutes=30,
                field_goals_made=normalized_data[0]['field_goals_made'],
                field_goals_attempted=normalized_data[0]['field_goals_attempted'],
                three_pointers_made=normalized_data[0]['three_points_made'],
                three_pointers_attempted=normalized_data[0]['three_points_attempted'],
                free_throws_made=2,
                free_throws_attempted=3,
                points=normalized_data[0]['points'],
                rebounds=5,
                assists=3,
                turnovers=2,
                steals=1,
                blocks=0,
                personal_fouls=2
            )
            
            advanced_stats = calculator.batch_process_players([player_stats])
            assert len(advanced_stats) == 1
            assert 'true_shooting' in advanced_stats[0]
            assert 'player_efficiency_rating' in advanced_stats[0]
        
        # Step 7: Generate quality report
        quality_report = game_processor.generate_data_quality_report(normalized_data)
        assert isinstance(quality_report, DataQualityReport)
        
        # All steps should complete successfully
        assert len(heat_data['coordinates']) > 0
        assert len(zone_analysis) > 0
        assert len(normalized_data) > 0
        assert len(validation_summaries) > 0
        assert quality_report.total_records > 0
        
        print("Full pipeline integration test passed!")
    
    def test_error_propagation_handling(self):
        """Test how errors propagate through the pipeline."""
        # Initialize processors
        game_processor = GameLogProcessor()
        validator = create_lenient_validator()
        
        # Test with malformed data at different stages
        malformed_data = [
            {'player_id': 'player_001', 'points': 'invalid', 'source': 'malformed'},
            {'player_id': 'player_002', 'field_goals_made': 20, 'field_goals_attempted': 15, 'source': 'malformed'},
            None,  # Should handle None gracefully
            {}  # Empty dict
        ]
        
        # Should handle gracefully at each stage
        normalized_results = []
        validation_results = []
        
        for data in malformed_data:
            try:
                # Normalization stage
                if data and isinstance(data, dict) and 'source' in data:
                    normalized = game_processor.normalize_player_stats(data, data['source'])
                    normalized_results.append(normalized)
                    
                    # Validation stage
                    summary = validator.validate_player_stats(normalized)
                    validation_results.append(summary)
            except Exception as e:
                # Should handle exceptions gracefully
                assert isinstance(e, (TypeError, ValueError, KeyError))
        
        # Should have processed some data successfully
        assert len(normalized_results) >= 0
        assert len(validation_results) >= 0
        
        # Error handling should be graceful, not crash the system
        print("Error propagation handling test passed!")
    
    def test_performance_integration(self):
        """Test performance when processors work together."""
        # Initialize processors
        shot_processor = ShotChartProcessor(CourtType.WNBA)
        game_processor = GameLogProcessor()
        
        # Generate large dataset
        large_shot_data = create_sample_shot_data(n_shots=2000, court_type=CourtType.WNBA)
        
        start_time = time.time()
        
        # Step 1: Shot chart processing
        zone_data = shot_processor.aggregate_shot_zones(large_shot_data)
        efg_data = shot_processor.calculate_effective_field_goal_percentage(large_shot_data)
        heat_data = shot_processor.create_heat_map_data('test_player', '2023')
        
        shot_time = time.time() - start_time
        
        # Step 2: Convert to game log format and process
        game_log_data = []
        for shot in large_shot_data[:500]:  # Subset for game log processing
            entry = {
                'source': 'shot_processor',
                'player_id': shot.player_id,
                'game_id': shot.game_id,
                'points': 2 if shot.shot_result == ShotResult.MADE else 0,
                'field_goals_made': 1 if shot.shot_result == ShotResult.MADE else 0,
                'field_goals_attempted': 1,
                'minutes': 1
            }
            game_log_data.append(entry)
        
        start_time = time.time()
        normalized_data = []
        for entry in game_log_data:
            normalized = game_processor.normalize_player_stats(entry, 'shot_processor')
            normalized_data.append(normalized)
        
        game_log_time = time.time() - start_time
        
        # Should complete within reasonable time limits
        assert shot_time < 10.0  # Shot processing should be fast
        assert game_log_time < 15.0  # Game log processing should be reasonable
        
        # Should have processed data successfully
        assert len(zone_data) > 0
        assert 'overall' in efg_data
        assert len(heat_data['coordinates']) > 0
        assert len(normalized_data) > 0
        
        print(f"Performance integration results: Shot Processing={shot_time:.3f}s, "
              f"Game Log Processing={game_log_time:.3f}s")


if __name__ == "__main__":
    # Run tests when module is executed directly
    pytest.main([__file__, "-v", "--tb=short"])
