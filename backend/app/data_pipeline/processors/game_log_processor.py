"""
Game Log Processor - Normalize and process basketball statistics from multiple sources.

This module handles data normalization, conflict resolution, validation, and quality
assessment for basketball statistics from wehoop, ESPN, Basketball Reference, and
WNBA official sources.
"""

import logging
import time
import json
import warnings
from typing import Dict, List, Optional, Union, Tuple, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict, Counter
import hashlib
import asyncio
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class DataSourcePriority:
    """Priority levels for different data sources."""
    WNBA_OFFICIAL: int = 1
    WHOOP_API: int = 2
    ESPN: int = 3
    BASKETBALL_REFERENCE: int = 4


@dataclass
class StatFieldMapping:
    """Mapping of field names across different data sources."""
    field_mappings: Dict[str, Dict[str, str]] = field(default_factory=lambda: {
        # Basic stats
        'points': {
            'wehoop': 'pts',
            'espn': 'points',
            'basketball_reference': 'pts',
            'wnba_official': 'points'
        },
        'rebounds': {
            'wehoop': 'reb',
            'espn': 'rebounds',
            'basketball_reference': 'trb',
            'wnba_official': 'rebounds'
        },
        'assists': {
            'wehoop': 'ast',
            'espn': 'assists',
            'basketball_reference': 'ast',
            'wnba_official': 'assists'
        },
        'steals': {
            'wehoop': 'stl',
            'espn': 'steals',
            'basketball_reference': 'stl',
            'wnba_official': 'steals'
        },
        'blocks': {
            'wehoop': 'blk',
            'espn': 'blocks',
            'basketball_reference': 'blk',
            'wnba_official': 'blocks'
        },
        'turnovers': {
            'wehoop': 'tov',
            'espn': 'turnovers',
            'basketball_reference': 'tov',
            'wnba_official': 'turnovers'
        },
        'field_goals_made': {
            'wehoop': 'fg',
            'espn': 'field_goals_made',
            'basketball_reference': 'fg',
            'wnba_official': 'fgm'
        },
        'field_goals_attempted': {
            'wehoop': 'fga',
            'espn': 'field_goals_attempted',
            'basketball_reference': 'fga',
            'wnba_official': 'fga'
        },
        'three_points_made': {
            'wehoop': 'three_fg',
            'espn': 'three_pointers_made',
            'basketball_reference': 'fg3',
            'wnba_official': 'three_pm'
        },
        'three_points_attempted': {
            'wehoop': 'three_fga',
            'espn': 'three_pointers_attempted',
            'basketball_reference': 'fg3a',
            'wnba_official': 'three_pa'
        },
        'free_throws_made': {
            'wehoop': 'ft',
            'espn': 'free_throws_made',
            'basketball_reference': 'ft',
            'wnba_official': 'ftm'
        },
        'free_throws_attempted': {
            'wehoop': 'fta',
            'espn': 'free_throws_attempted',
            'basketball_reference': 'fta',
            'wnba_official': 'fta'
        },
        'minutes': {
            'wehoop': 'min',
            'espn': 'minutes',
            'basketball_reference': 'mp',
            'wnba_official': 'minutes'
        },
        'plus_minus': {
            'wehoop': 'plus_minus',
            'espn': 'plus_minus',
            'basketball_reference': 'plus_minus',
            'wnba_official': 'plus_minus'
        }
    })


@dataclass
class ValidationRules:
    """Statistical validation rules for data quality checking."""
    # Valid ranges for different statistics
    valid_ranges: Dict[str, Tuple[float, float]] = field(default_factory=lambda: {
        'points': (0, 100),
        'rebounds': (0, 50),
        'assists': (0, 25),
        'steals': (0, 15),
        'blocks': (0, 15),
        'turnovers': (0, 15),
        'minutes': (0, 48),
        'field_goals_made': (0, 50),
        'field_goals_attempted': (0, 60),
        'three_points_made': (0, 20),
        'three_points_attempted': (0, 25),
        'free_throws_made': (0, 25),
        'free_throws_attempted': (0, 30),
        'plus_minus': (-50, 50)
    })
    
    # Percentage constraints (must be between 0 and 1)
    percentage_stats: List[str] = field(default_factory=lambda: [
        'field_goal_percentage',
        'three_point_percentage',
        'free_throw_percentage',
        'true_shooting_percentage'
    ])
    
    # Required relationships (field goals made <= field goals attempted, etc.)
    required_relationships: List[Tuple[str, str, str]] = field(default_factory=lambda: [
        ('field_goals_made', 'field_goals_attempted', '<='),
        ('three_points_made', 'three_points_attempted', '<='),
        ('free_throws_made', 'free_throws_attempted', '<='),
        ('points', '0', '>=')
    ])


@dataclass
class DataQualityReport:
    """Comprehensive data quality assessment report."""
    source: str
    timestamp: datetime
    total_records: int
    valid_records: int
    invalid_records: int
    anomalies_detected: int
    missing_fields: Dict[str, int]
    validation_errors: List[Dict[str, Any]]
    warnings: List[str]
    processing_time: float
    data_integrity_score: float


class GameLogProcessor:
    """
    Main processor for normalizing and validating basketball statistics from multiple sources.
    """
    
    def __init__(self, 
                 enable_logging: bool = True,
                 enable_validation: bool = True,
                 enable_anomaly_detection: bool = True,
                 batch_size: int = 1000):
        """Initialize the game log processor."""
        self.enable_logging = enable_logging
        self.enable_validation = enable_validation
        self.enable_anomaly_detection = enable_anomaly_detection
        self.batch_size = batch_size
        
        # Initialize components
        self.source_priority = DataSourcePriority()
        self.field_mapping = StatFieldMapping()
        self.validation_rules = ValidationRules()
        
        # Performance tracking
        self.performance_metrics = {
            'records_processed': 0,
            'processing_time_total': 0.0,
            'validation_errors': 0,
            'anomalies_detected': 0,
            'data_conflicts_resolved': 0
        }
        
        # Setup logging
        if self.enable_logging:
            self._setup_logging()
    
    def _setup_logging(self):
        """Configure logging for the processor."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def normalize_player_stats(self, 
                              raw_stats: Dict[str, Any], 
                              source: str) -> Dict[str, Any]:
        """
        Normalize player statistics from different data sources to standard schema.
        
        Args:
            raw_stats: Raw statistics dictionary from data source
            source: Source identifier ('wehoop', 'espn', 'basketball_reference', 'wnba_official')
        
        Returns:
            Normalized statistics dictionary
        """
        start_time = time.time()
        
        try:
            # Initialize normalized stats with default values
            normalized = {
                'player_id': None,
                'player_name': None,
                'team_id': None,
                'team_name': None,
                'game_id': None,
                'game_date': None,
                'source': source,
                'processed_at': datetime.utcnow().isoformat()
            }
            
            # Add stat fields with proper normalization
            for standard_field, source_mappings in self.field_mapping.field_mappings.items():
                if source in source_mappings:
                    source_field = source_mappings[source]
                    if source_field in raw_stats:
                        normalized[standard_field] = self._normalize_stat_value(
                            raw_stats[source_field], standard_field
                        )
                    else:
                        normalized[standard_field] = None
            
            # Handle custom fields based on source
            normalized.update(self._process_source_specific_fields(raw_stats, source))
            
            # Add validation metadata
            if self.enable_validation:
                normalized['_validation_status'] = 'pending'
                normalized['_quality_score'] = None
            
            # Log performance
            processing_time = time.time() - start_time
            self.performance_metrics['records_processed'] += 1
            self.performance_metrics['processing_time_total'] += processing_time
            
            if self.enable_logging:
                logger.debug(f"Normalized stats for {source} in {processing_time:.4f}s")
            
            return normalized
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error normalizing stats from {source}: {str(e)}")
            raise
    
    def _normalize_stat_value(self, value: Any, field_type: str) -> Union[float, int, str, None]:
        """Normalize individual stat values to appropriate types."""
        if value is None:
            return None
        
        try:
            # Handle numeric fields
            if field_type in ['points', 'rebounds', 'assists', 'steals', 'blocks', 
                            'turnovers', 'minutes', 'field_goals_made', 'field_goals_attempted',
                            'three_points_made', 'three_points_attempted', 'free_throws_made',
                            'free_throws_attempted', 'plus_minus']:
                return float(value) if value != '' else 0.0
            
            # Handle percentage fields
            elif 'percentage' in field_type:
                if isinstance(value, str) and '%' in value:
                    return float(value.replace('%', '')) / 100
                return float(value) if value != '' else None
            
            # Handle text fields
            else:
                return str(value) if value != '' else None
                
        except (ValueError, TypeError):
            if self.enable_logging:
                logger.warning(f"Could not normalize value {value} for field {field_type}")
            return None
    
    def _process_source_specific_fields(self, raw_stats: Dict[str, Any], source: str) -> Dict[str, Any]:
        """Handle source-specific field processing."""
        specific_fields = {}
        
        try:
            if source == 'wehoop':
                # Handle wehoop-specific field names
                if 'player_id' in raw_stats:
                    specific_fields['player_id'] = raw_stats['player_id']
                if 'team_id' in raw_stats:
                    specific_fields['team_id'] = raw_stats['team_id']
                    
            elif source == 'espn':
                # Handle ESPN-specific field names
                if 'athlete_id' in raw_stats:
                    specific_fields['player_id'] = raw_stats['athlete_id']
                if 'team_id' in raw_stats:
                    specific_fields['team_id'] = raw_stats['team_id']
                    
            elif source == 'basketball_reference':
                # Handle Basketball Reference specific field names
                if 'player' in raw_stats:
                    specific_fields['player_name'] = raw_stats['player']
                if 'tm' in raw_stats:
                    specific_fields['team_id'] = raw_stats['tm']
                    
            elif source == 'wnba_official':
                # Handle WNBA official data specific fields
                if 'playerName' in raw_stats:
                    specific_fields['player_name'] = raw_stats['playerName']
                if 'teamAbbreviation' in raw_stats:
                    specific_fields['team_id'] = raw_stats['teamAbbreviation']
        
        except Exception as e:
            if self.enable_logging:
                logger.warning(f"Error processing source-specific fields for {source}: {str(e)}")
        
        return specific_fields
    
    def reconcile_stat_conflicts(self, stats_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Handle discrepancies between data sources with priority system.
        
        Priority order:
        1. WNBA official data (highest priority)
        2. wehoop API data
        3. ESPN data
        4. Basketball Reference (fallback)
        
        Args:
            stats_list: List of stat dictionaries from different sources
        
        Returns:
            Reconciled statistics dictionary
        """
        start_time = time.time()
        
        if not stats_list:
            return {}
        
        # Sort by priority
        priority_order = {
            'wnba_official': self.source_priority.WNBA_OFFICIAL,
            'wehoop': self.source_priority.WHOOP_API,
            'espn': self.source_priority.ESPN,
            'basketball_reference': self.source_priority.BASKETBALL_REFERENCE
        }
        
        sorted_stats = sorted(stats_list, 
                            key=lambda x: priority_order.get(x.get('source', ''), 99))
        
        # Start with highest priority data
        reconciled = sorted_stats[0].copy()
        conflicts = []
        
        try:
            # Compare with lower priority sources
            for lower_priority_stats in sorted_stats[1:]:
                conflicts_found = self._compare_stats(reconciled, lower_priority_stats)
                if conflicts_found:
                    conflicts.extend(conflicts_found)
                    
                    # Use higher priority data but log the conflict
                    if self.enable_logging:
                        logger.debug(f"Data conflict detected and resolved by priority: {conflicts_found}")
            
            # Add metadata about reconciliation
            reconciled['_reconciliation_conflicts'] = conflicts
            reconciled['_data_sources_count'] = len(stats_list)
            reconciled['_reconciliation_timestamp'] = datetime.utcnow().isoformat()
            
            self.performance_metrics['data_conflicts_resolved'] += len(conflicts)
            
            processing_time = time.time() - start_time
            if self.enable_logging:
                logger.debug(f"Reconciled {len(stats_list)} sources in {processing_time:.4f}s")
            
            return reconciled
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error reconciling stat conflicts: {str(e)}")
            # Return highest priority data as fallback
            return sorted_stats[0]
    
    def _compare_stats(self, stats1: Dict[str, Any], stats2: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Compare two stat dictionaries and identify conflicts."""
        conflicts = []
        
        # Common stat fields to compare
        stat_fields = ['points', 'rebounds', 'assists', 'steals', 'blocks', 'turnovers',
                      'field_goals_made', 'field_goals_attempted', 'minutes']
        
        for field in stat_fields:
            val1 = stats1.get(field)
            val2 = stats2.get(field)
            
            # Skip if either value is None
            if val1 is None or val2 is None:
                continue
            
            # Check for significant differences (>5% variance for numeric values)
            if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                if val1 != 0 and abs(val1 - val2) / abs(val1) > 0.05:
                    conflicts.append({
                        'field': field,
                        'source1_value': val1,
                        'source2_value': val2,
                        'source1': stats1.get('source'),
                        'source2': stats2.get('source'),
                        'variance_percent': abs(val1 - val2) / abs(val1) * 100
                    })
        
        return conflicts
    
    def validate_statistical_consistency(self, stats: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Check for impossible combinations and validation errors.
        
        Args:
            stats: Statistics dictionary to validate
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        try:
            # Check valid ranges
            for field, (min_val, max_val) in self.validation_rules.valid_ranges.items():
                value = stats.get(field)
                if value is not None:
                    if not (min_val <= value <= max_val):
                        errors.append(f"{field} value {value} outside valid range [{min_val}, {max_val}]")
            
            # Check percentage constraints
            for field in self.validation_rules.percentage_stats:
                value = stats.get(field)
                if value is not None:
                    if not (0 <= value <= 1):
                        errors.append(f"{field} value {value} must be between 0 and 1")
            
            # Check required relationships
            for field1, field2, operator in self.validation_rules.required_relationships:
                val1 = stats.get(field1)
                val2 = stats.get(field2)
                
                if val1 is not None and val2 is not None:
                    if operator == '<=' and val1 > val2:
                        errors.append(f"{field1} ({val1}) cannot be greater than {field2} ({val2})")
                    elif operator == '>=' and val1 < val2:
                        errors.append(f"{field1} ({val1}) cannot be less than {field2} ({val2})")
            
            # Check derived stats consistency
            errors.extend(self._validate_derived_stats(stats))
            
            is_valid = len(errors) == 0
            self.performance_metrics['validation_errors'] += len(errors)
            
            return is_valid, errors
            
        except Exception as e:
            error_msg = f"Error during validation: {str(e)}"
            errors.append(error_msg)
            if self.enable_logging:
                logger.error(error_msg)
            return False, errors
    
    def _validate_derived_stats(self, stats: Dict[str, Any]) -> List[str]:
        """Validate calculated/derived statistics."""
        errors = []
        
        try:
            # Check field goal percentage consistency
            fgm = stats.get('field_goals_made', 0)
            fga = stats.get('field_goals_attempted', 0)
            fg_pct = stats.get('field_goal_percentage')
            
            if fga > 0 and fg_pct is not None:
                calculated_fg_pct = fgm / fga
                if abs(fg_pct - calculated_fg_pct) > 0.01:  # Allow 1% rounding error
                    errors.append(f"Field goal percentage mismatch: recorded {fg_pct:.3f}, calculated {calculated_fg_pct:.3f}")
            
            # Check three-point percentage consistency
            three_fgm = stats.get('three_points_made', 0)
            three_fga = stats.get('three_points_attempted', 0)
            three_pct = stats.get('three_point_percentage')
            
            if three_fga > 0 and three_pct is not None:
                calculated_three_pct = three_fgm / three_fga
                if abs(three_pct - calculated_three_pct) > 0.01:
                    errors.append(f"Three-point percentage mismatch: recorded {three_pct:.3f}, calculated {calculated_three_pct:.3f}")
            
            # Check free throw percentage consistency
            ftm = stats.get('free_throws_made', 0)
            fta = stats.get('free_throws_attempted', 0)
            ft_pct = stats.get('free_throw_percentage')
            
            if fta > 0 and ft_pct is not None:
                calculated_ft_pct = ftm / fta
                if abs(ft_pct - calculated_ft_pct) > 0.01:
                    errors.append(f"Free throw percentage mismatch: recorded {ft_pct:.3f}, calculated {calculated_ft_pct:.3f}")
            
        except Exception as e:
            errors.append(f"Error validating derived stats: {str(e)}")
        
        return errors
    
    def calculate_per_game_averages(self, season_stats: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Calculate per-game and per-36-minute averages.
        
        Args:
            season_stats: List of game statistics
        
        Returns:
            List of statistics with added average calculations
        """
        try:
            if not season_stats:
                return []
            
            # Group by player
            player_stats = defaultdict(list)
            
            for game_stats in season_stats:
                player_id = game_stats.get('player_id') or game_stats.get('player_name')
                if player_id:
                    player_stats[player_id].append(game_stats)
            
            enhanced_stats = []
            
            for player_id, games in player_stats.items():
                if not games:
                    continue
                
                try:
                    # Calculate totals
                    totals = defaultdict(float)
                    games_played = len(games)
                    total_minutes = 0
                    
                    # Aggregate all stat fields
                    for game in games:
                        for field, value in game.items():
                            if isinstance(value, (int, float)) and value is not None:
                                totals[field] += value
                        
                        minutes = game.get('minutes', 0)
                        if minutes:
                            total_minutes += minutes
                    
                    # Calculate per-game averages
                    if games_played > 0:
                        per_game = {field: value / games_played for field, value in totals.items()}
                        per_game['games_played'] = games_played
                        per_game['player_id'] = player_id
                        per_game['total_minutes'] = total_minutes
                        
                        # Calculate per-36-minute averages
                        if total_minutes > 0:
                            per_36_min = {field: (value / total_minutes) * 36 
                                        for field, value in totals.items() 
                                        if field != 'minutes'}
                            per_game.update({f"{field}_per_36min": value 
                                           for field, value in per_36_min.items()})
                        
                        # Add efficiency metrics
                        per_game.update(self._calculate_efficiency_metrics(totals))
                        
                        enhanced_stats.append(per_game)
                        
                except Exception as e:
                    if self.enable_logging:
                        logger.warning(f"Error calculating averages for player {player_id}: {str(e)}")
                    # Add basic stats as fallback
                    for game in games:
                        enhanced_stats.append(game)
            
            return enhanced_stats
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error calculating per-game averages: {str(e)}")
            return season_stats  # Return original stats as fallback
    
    def _calculate_efficiency_metrics(self, totals: Dict[str, float]) -> Dict[str, float]:
        """Calculate advanced efficiency metrics."""
        metrics = {}
        
        try:
            fga = totals.get('field_goals_attempted', 0)
            fgm = totals.get('field_goals_made', 0)
            fta = totals.get('free_throws_attempted', 0)
            ftm = totals.get('free_throws_made', 0)
            three_fga = totals.get('three_points_attempted', 0)
            points = totals.get('points', 0)
            minutes = totals.get('minutes', 1)  # Avoid division by zero
            
            # True Shooting Percentage
            if fga > 0:
                ts_pct = points / (2 * (fga + 0.44 * fta))
                metrics['true_shooting_percentage'] = ts_pct
            
            # Effective Field Goal Percentage
            if fga > 0:
                efg_pct = (fm + 0.5 * totals.get('three_points_made', 0)) / fga
                metrics['effective_field_goal_percentage'] = efg_pct
            
            # Usage Rate approximation (simplified)
            if minutes > 0:
                # This would need team stats for accurate calculation
                metrics['estimated_usage_rate'] = (fga + 0.44 * fta + totals.get('turnovers', 0)) / minutes
            
        except Exception as e:
            if self.enable_logging:
                logger.warning(f"Error calculating efficiency metrics: {str(e)}")
        
        return metrics
    
    def merge_multiple_game_logs(self, logs_list: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """
        Combine data from multiple sources with conflict resolution.
        
        Args:
            logs_list: List of lists of game log dictionaries from different sources
        
        Returns:
            Merged and reconciled game logs
        """
        start_time = time.time()
        
        try:
            # Flatten the list of lists
            all_logs = []
            for logs in logs_list:
                if isinstance(logs, list):
                    all_logs.extend(logs)
                else:
                    all_logs.append(logs)
            
            if not all_logs:
                return []
            
            # Group by game and player
            grouped_logs = defaultdict(lambda: defaultdict(list))
            
            for log in all_logs:
                player_id = log.get('player_id') or log.get('player_name')
                game_id = log.get('game_id')
                
                if player_id and game_id:
                    grouped_logs[game_id][player_id].append(log)
            
            merged_logs = []
            
            # Process each game-player combination
            for game_id, player_logs in grouped_logs.items():
                for player_id, logs in player_logs.items():
                    try:
                        if len(logs) == 1:
                            # No conflict, use as-is
                            merged_logs.append(logs[0])
                        else:
                            # Multiple sources, reconcile
                            reconciled = self.reconcile_stat_conflicts(logs)
                            merged_logs.append(reconciled)
                            
                    except Exception as e:
                        if self.enable_logging:
                            logger.warning(f"Error merging logs for player {player_id} in game {game_id}: {str(e)}")
                        # Add first log as fallback
                        if logs:
                            merged_logs.append(logs[0])
            
            processing_time = time.time() - start_time
            if self.enable_logging:
                logger.info(f"Merged {len(all_logs)} logs into {len(merged_logs)} records in {processing_time:.4f}s")
            
            return merged_logs
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error merging game logs: {str(e)}")
            return []
    
    def detect_data_anomalies(self, stats_data: Union[List[Dict[str, Any]], Dict[str, Any]]) -> Dict[str, Any]:
        """
        Identify statistical outliers and errors in the data.
        
        Args:
            stats_data: Statistics data to analyze for anomalies
        
        Returns:
            Dictionary containing anomaly detection results
        """
        start_time = time.time()
        
        try:
            # Convert single dict to list for uniform processing
            if isinstance(stats_data, dict):
                stats_list = [stats_data]
            else:
                stats_list = stats_data if isinstance(stats_data, list) else [stats_data]
            
            anomalies = {
                'total_records': len(stats_list),
                'anomalous_records': [],
                'statistical_outliers': defaultdict(list),
                'missing_critical_data': [],
                'inconsistent_totals': [],
                'timestamp': datetime.utcnow().isoformat()
            }
            
            if not stats_data:
                return anomalies
            
            # Extract numeric fields for outlier detection
            numeric_fields = ['points', 'rebounds', 'assists', 'minutes', 'field_goals_attempted']
            
            for i, record in enumerate(stats_list):
                record_anomalies = []
                
                try:
                    # Check for missing critical data
                    critical_fields = ['player_id', 'points', 'minutes']
                    missing_fields = [field for field in critical_fields if not record.get(field)]
                    
                    if missing_fields:
                        anomalies['missing_critical_data'].append({
                            'record_index': i,
                            'missing_fields': missing_fields,
                            'player': record.get('player_name', 'Unknown')
                        })
                        record_anomalies.append(f"Missing critical fields: {missing_fields}")
                    
                    # Detect statistical outliers using IQR method
                    for field in numeric_fields:
                        value = record.get(field)
                        if isinstance(value, (int, float)) and value is not None:
                            outlier_info = self._check_statistical_outlier(stats_list, field, value, i)
                            if outlier_info:
                                anomalies['statistical_outliers'][field].append(outlier_info)
                                record_anomalies.append(f"Statistical outlier in {field}")
                    
                    # Check for inconsistent totals
                    total_issues = self._check_inconsistent_totals(record)
                    if total_issues:
                        anomalies['inconsistent_totals'].append({
                            'record_index': i,
                            'player': record.get('player_name', 'Unknown'),
                            'issues': total_issues
                        })
                        record_anomalies.extend([f"Inconsistent totals: {issue}" for issue in total_issues])
                    
                    # Add record to anomalous records if issues found
                    if record_anomalies:
                        anomalies['anomalous_records'].append({
                            'record_index': i,
                            'player': record.get('player_name', 'Unknown'),
                            'player_id': record.get('player_id'),
                            'game_id': record.get('game_id'),
                            'anomalies': record_anomalies,
                            'source': record.get('source', 'unknown')
                        })
                        
                except Exception as e:
                    if self.enable_logging:
                        logger.warning(f"Error analyzing record {i}: {str(e)}")
            
            # Calculate anomaly rate
            if anomalies['total_records'] > 0:
                anomalies['anomaly_rate'] = len(anomalies['anomalous_records']) / anomalies['total_records']
            
            self.performance_metrics['anomalies_detected'] += len(anomalies['anomalous_records'])
            
            processing_time = time.time() - start_time
            anomalies['processing_time'] = processing_time
            
            if self.enable_logging:
                logger.info(f"Detected {len(anomalies['anomalous_records'])} anomalous records in {processing_time:.4f}s")
            
            return anomalies
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error detecting data anomalies: {str(e)}")
            return {'error': str(e), 'timestamp': datetime.utcnow().isoformat()}
    
    def _check_statistical_outlier(self, stats_list: List[Dict[str, Any]], field: str, value: float, index: int) -> Optional[Dict[str, Any]]:
        """Check if a value is a statistical outlier using IQR method."""
        try:
            # Extract all values for this field
            values = [record.get(field) for record in stats_list 
                     if isinstance(record.get(field), (int, float)) and record.get(field) is not None]
            
            if len(values) < 4:  # Need minimum data points for outlier detection
                return None
            
            values_array = np.array(values)
            q1 = np.percentile(values_array, 25)
            q3 = np.percentile(values_array, 75)
            iqr = q3 - q1
            
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            if value < lower_bound or value > upper_bound:
                return {
                    'record_index': index,
                    'value': value,
                    'field': field,
                    'percentile': (np.sum(values_array <= value) / len(values_array)) * 100,
                    'expected_range': (lower_bound, upper_bound)
                }
            
            return None
            
        except Exception as e:
            if self.enable_logging:
                logger.debug(f"Error checking outlier for {field}: {str(e)}")
            return None
    
    def _check_inconsistent_totals(self, record: Dict[str, Any]) -> List[str]:
        """Check for inconsistent totals in a record."""
        issues = []
        
        try:
            fgm = record.get('field_goals_made', 0)
            fga = record.get('field_goals_attempted', 0)
            
            if fgm > fga:
                issues.append(f"Field goals made ({fgm}) exceeds attempts ({fga})")
            
            # Check points calculation consistency
            points = record.get('points', 0)
            if fgm and fga:
                # Rough estimate: should be close but allows for free throws and threes
                estimated_points_min = fgm  # All 2-pointers
                estimated_points_max = fgm + record.get('three_points_made', 0) + record.get('free_throws_made', 0)
                
                if points < estimated_points_min or points > estimated_points_max * 2:  # Allow margin
                    issues.append(f"Points ({points}) inconsistent with field goal totals")
            
            # Check percentage consistency
            fg_pct = record.get('field_goal_percentage')
            if fg_pct is not None and fga > 0:
                calculated_pct = fgm / fga
                if abs(fg_pct - calculated_pct) > 0.05:  # 5% tolerance
                    issues.append(f"FG% ({fg_pct:.3f}) doesn't match FGM/FGA ({calculated_pct:.3f})")
            
        except Exception as e:
            issues.append(f"Error checking totals: {str(e)}")
        
        return issues
    
    def generate_data_quality_report(self, processed_data: List[Dict[str, Any]]) -> DataQualityReport:
        """
        Generate comprehensive quality assessment and error report.
        
        Args:
            processed_data: List of processed statistics records
        
        Returns:
            DataQualityReport with comprehensive assessment
        """
        start_time = time.time()
        
        try:
            report = DataQualityReport(
                source="game_log_processor",
                timestamp=datetime.utcnow(),
                total_records=len(processed_data),
                valid_records=0,
                invalid_records=0,
                anomalies_detected=0,
                missing_fields=defaultdict(int),
                validation_errors=[],
                warnings=[],
                processing_time=0.0,
                data_integrity_score=0.0
            )
            
            if not processed_data:
                report.processing_time = time.time() - start_time
                return report
            
            # Analyze each record
            for i, record in enumerate(processed_data):
                try:
                    # Check for missing fields
                    for field, value in record.items():
                        if value is None or value == '':
                            report.missing_fields[field] += 1
                    
                    # Validate record if validation is enabled
                    if self.enable_validation:
                        is_valid, errors = self.validate_statistical_consistency(record)
                        if is_valid:
                            report.valid_records += 1
                        else:
                            report.invalid_records += 1
                            report.validation_errors.extend([{
                                'record_index': i,
                                'player': record.get('player_name', 'Unknown'),
                                'errors': errors
                            }])
                    else:
                        report.valid_records += 1  # Assume valid if no validation
                    
                except Exception as e:
                    report.invalid_records += 1
                    report.validation_errors.append({
                        'record_index': i,
                        'player': record.get('player_name', 'Unknown'),
                        'errors': [f"Processing error: {str(e)}"]
                    })
            
            # Detect anomalies if enabled
            if self.enable_anomaly_detection:
                anomaly_results = self.detect_data_anomalies(processed_data)
                report.anomalies_detected = len(anomaly_results.get('anomalous_records', []))
            
            # Calculate data integrity score
            if report.total_records > 0:
                integrity_components = [
                    (report.valid_records / report.total_records) * 0.4,  # 40% weight for validity
                    max(0, 1 - (report.anomalies_detected / report.total_records)) * 0.3,  # 30% for anomaly rate
                    max(0, 1 - (len(report.validation_errors) / report.total_records)) * 0.3  # 30% for error rate
                ]
                report.data_integrity_score = sum(integrity_components)
            
            # Add warnings based on findings
            if report.anomalies_detected > 0:
                report.warnings.append(f"Detected {report.anomalies_detected} anomalous records")
            
            if len(report.missing_fields) > 0:
                most_missing = max(report.missing_fields.items(), key=lambda x: x[1])
                report.warnings.append(f"Most missing field: {most_missing[0]} ({most_missing[1]} records)")
            
            if report.data_integrity_score < 0.8:
                report.warnings.append(f"Low data integrity score: {report.data_integrity_score:.3f}")
            
            report.processing_time = time.time() - start_time
            
            if self.enable_logging:
                logger.info(f"Generated quality report: {report.valid_records}/{report.total_records} valid records")
            
            return report
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error generating data quality report: {str(e)}")
            # Return minimal report with error info
            return DataQualityReport(
                source="game_log_processor",
                timestamp=datetime.utcnow(),
                total_records=len(processed_data) if processed_data else 0,
                valid_records=0,
                invalid_records=0,
                anomalies_detected=0,
                missing_fields={},
                validation_errors=[{'error': str(e)}],
                warnings=[f"Report generation failed: {str(e)}"],
                processing_time=time.time() - start_time,
                data_integrity_score=0.0
            )
    
    async def process_batch_async(self, 
                                 data_batch: List[Dict[str, Any]], 
                                 operations: List[str] = None) -> List[Dict[str, Any]]:
        """
        Process a batch of data asynchronously for improved performance.
        
        Args:
            data_batch: List of data records to process
            operations: List of operations to perform (normalize, validate, merge, etc.)
        
        Returns:
            Processed data records
        """
        if operations is None:
            operations = ['normalize', 'validate']
        
        try:
            # Determine batch size for processing
            chunk_size = min(self.batch_size, len(data_batch))
            chunks = [data_batch[i:i + chunk_size] for i in range(0, len(data_batch), chunk_size)]
            
            # Process chunks in parallel
            tasks = []
            for chunk in chunks:
                task = asyncio.create_task(self._process_chunk_async(chunk, operations))
                tasks.append(task)
            
            # Wait for all tasks to complete
            results = await asyncio.gather(*tasks)
            
            # Flatten results
            processed_data = []
            for result in results:
                if isinstance(result, list):
                    processed_data.extend(result)
                else:
                    processed_data.append(result)
            
            if self.enable_logging:
                logger.info(f"Processed batch of {len(data_batch)} records in {len(tasks)} chunks")
            
            return processed_data
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error in batch processing: {str(e)}")
            return data_batch  # Return original data as fallback
    
    async def _process_chunk_async(self, chunk: List[Dict[str, Any]], operations: List[str]) -> List[Dict[str, Any]]:
        """Process a chunk of data asynchronously."""
        try:
            processed_chunk = chunk.copy()
            
            for operation in operations:
                if operation == 'normalize':
                    # Normalize each record
                    for i, record in enumerate(processed_chunk):
                        source = record.get('source', 'unknown')
                        processed_chunk[i] = self.normalize_player_stats(record, source)
                
                elif operation == 'validate':
                    # Validate each record
                    for i, record in enumerate(processed_chunk):
                        is_valid, errors = self.validate_statistical_consistency(record)
                        processed_chunk[i]['_validation_status'] = 'valid' if is_valid else 'invalid'
                        if errors:
                            processed_chunk[i]['_validation_errors'] = errors
            
            return processed_chunk
            
        except Exception as e:
            if self.enable_logging:
                logger.error(f"Error processing chunk: {str(e)}")
            return chunk  # Return original chunk as fallback
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics."""
        metrics = self.performance_metrics.copy()
        
        # Calculate averages
        if metrics['records_processed'] > 0:
            metrics['average_processing_time'] = metrics['processing_time_total'] / metrics['records_processed']
        
        return metrics
    
    def reset_performance_metrics(self):
        """Reset performance tracking metrics."""
        self.performance_metrics = {
            'records_processed': 0,
            'processing_time_total': 0.0,
            'validation_errors': 0,
            'anomalies_detected': 0,
            'data_conflicts_resolved': 0
        }
    
    def export_config(self) -> Dict[str, Any]:
        """Export current configuration for debugging/replication."""
        return {
            'enable_logging': self.enable_logging,
            'enable_validation': self.enable_validation,
            'enable_anomaly_detection': self.enable_anomaly_detection,
            'batch_size': self.batch_size,
            'source_priority': {
                'wnba_official': self.source_priority.WNBA_OFFICIAL,
                'wehoop': self.source_priority.WHOOP_API,
                'espn': self.source_priority.ESPN,
                'basketball_reference': self.source_priority.BASKETBALL_REFERENCE
            },
            'field_mappings': self.field_mapping.field_mappings,
            'validation_rules': {
                'valid_ranges': self.validation_rules.valid_ranges,
                'percentage_stats': self.validation_rules.percentage_stats,
                'required_relationships': self.validation_rules.required_relationships
            }
        }


# Utility functions for external use

def create_processor(**kwargs) -> GameLogProcessor:
    """Factory function to create a GameLogProcessor instance."""
    return GameLogProcessor(**kwargs)


def process_stats_pipeline(raw_data: List[Dict[str, Any]], 
                          processor: GameLogProcessor = None,
                          operations: List[str] = None) -> Tuple[List[Dict[str, Any]], DataQualityReport]:
    """
    Complete pipeline for processing basketball statistics.
    
    Args:
        raw_data: List of raw statistics from various sources
        processor: Optional pre-configured processor instance
        operations: List of operations to perform
    
    Returns:
        Tuple of (processed_data, quality_report)
    """
    if processor is None:
        processor = GameLogProcessor()
    
    if operations is None:
        operations = ['normalize', 'validate']
    
    try:
        processed_data = []
        
        # Normalize data from different sources
        for record in raw_data:
            source = record.get('source', 'unknown')
            normalized = processor.normalize_player_stats(record, source)
            processed_data.append(normalized)
        
        # Merge multiple sources if available
        # This would be more sophisticated in practice
        if len(set(r.get('source') for r in processed_data)) > 1:
            # Group by game and player
            grouped = defaultdict(list)
            for record in processed_data:
                key = (record.get('game_id', ''), record.get('player_id', ''))
                grouped[key].append(record)
            
            merged_data = []
            for logs in grouped.values():
                if len(logs) == 1:
                    merged_data.extend(logs)
                else:
                    reconciled = processor.reconcile_stat_conflicts(logs)
                    merged_data.append(reconciled)
            
            processed_data = merged_data
        
        # Calculate per-game averages if season data
        if any('game_id' in record for record in processed_data):
            processed_data = processor.calculate_per_game_averages(processed_data)
        
        # Generate quality report
        quality_report = processor.generate_data_quality_report(processed_data)
        
        return processed_data, quality_report
        
    except Exception as e:
        if processor.enable_logging:
            logger.error(f"Error in stats processing pipeline: {str(e)}")
        return raw_data, DataQualityReport(
            source="pipeline_error",
            timestamp=datetime.utcnow(),
            total_records=len(raw_data),
            valid_records=0,
            invalid_records=0,
            anomalies_detected=0,
            missing_fields={},
            validation_errors=[{'pipeline_error': str(e)}],
            warnings=[f"Pipeline execution failed: {str(e)}"],
            processing_time=0.0,
            data_integrity_score=0.0
        )


# Example usage and testing functions
if __name__ == "__main__":
    # Example usage
    processor = GameLogProcessor(enable_logging=True, enable_validation=True)
    
    # Sample data from different sources
    sample_data = [
        {
            'source': 'wehoop',
            'pts': 25,
            'reb': 8,
            'ast': 6,
            'min': 35,
            'fg': 10,
            'fga': 20,
            'three_fg': 3,
            'three_fga': 8,
            'ft': 2,
            'fta': 3,
            'player_id': '123',
            'game_id': 'game_001'
        },
        {
            'source': 'espn',
            'points': 26,
            'rebounds': 9,
            'assists': 5,
            'minutes': 36,
            'field_goals_made': 10,
            'field_goals_attempted': 21,
            'three_pointers_made': 4,
            'three_pointers_attempted': 9,
            'free_throws_made': 2,
            'free_throws_attempted': 3,
            'athlete_id': '123',
            'game_id': 'game_001'
        }
    ]
    
    # Test the pipeline
    processed_data, quality_report = process_stats_pipeline(sample_data, processor)
    
    print(f"Processed {len(processed_data)} records")
    print(f"Quality score: {quality_report.data_integrity_score:.3f}")
    print(f"Validation errors: {len(quality_report.validation_errors)}")