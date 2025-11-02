"""
Shot Chart Processor - Basketball Shot Location Data Analysis

This module processes basketball shot location data for heat maps, visualizations,
and advanced analytics. It supports both NBA and WNBA court geometries and provides
comprehensive shooting analysis capabilities.

Author: Basketball Analytics Team
Created: 2025-10-31
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict, Counter
import warnings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CourtType(Enum):
    """Supported court types with their dimensions."""
    NBA = "nba"
    WNBA = "wnba"


class ShotResult(Enum):
    """Shot outcome types."""
    MADE = "made"
    MISSED = "missed"


class ShotType(Enum):
    """Common shot types."""
    TWO_POINTER = "2pt"
    THREE_POINTER = "3pt"
    FREE_THROW = "ft"
    DUNK = "dunk"
    LAYUP = "layup"
    MID_RANGE = "mid_range"


@dataclass
class ShotLocation:
    """Represents a single shot location with metadata."""
    x: float  # Court coordinate
    y: float  # Court coordinate
    shot_result: ShotResult
    shot_type: ShotType
    player_id: str
    game_id: str
    team_id: str
    opponent_id: Optional[str] = None
    quarter: Optional[int] = None
    time_remaining: Optional[float] = None
    shot_clock: Optional[float] = None
    defender_distance: Optional[float] = None
    is_assisted: Optional[bool] = None
    is_home_game: Optional[bool] = None
    season: Optional[str] = None
    player_age: Optional[float] = None
    distance_from_basket: Optional[float] = None


@dataclass
class CourtGeometry:
    """Court dimensions and zone definitions for different leagues."""
    court_length: float
    court_width: float
    basket_radius: float
    three_point_arc: float
    free_throw_line: float
    lane_width: float
    zone_boundaries: Dict[str, Tuple[float, float, float, float]]  # zone -> (x1, y1, x2, y2)


# Standard court geometries
COURT_GEOMETRIES = {
    CourtType.NBA: CourtGeometry(
        court_length=94.0,  # feet
        court_width=50.0,
        basket_radius=0.75,
        three_point_arc=23.75,
        free_throw_line=19.0,
        lane_width=16.0,
        zone_boundaries={
            "paint": (0, 0, 16, 19),
            "mid_range": (16, 0, 47, 23.75),
            "three_point": (47, 0, 94, 50),
            "restricted_area": (0, 0, 8, 4.75)
        }
    ),
    CourtType.WNBA: CourtGeometry(
        court_length=94.0,
        court_width=50.0,
        basket_radius=0.75,
        three_point_arc=22.0,
        free_throw_line=19.0,
        lane_width=16.0,
        zone_boundaries={
            "paint": (0, 0, 16, 19),
            "mid_range": (16, 0, 47, 22.0),
            "three_point": (47, 0, 94, 50),
            "restricted_area": (0, 0, 8, 4.75)
        }
    )
}


class ShotChartProcessor:
    """
    Main class for processing basketball shot location data.
    
    This class provides comprehensive shot chart analysis including heat maps,
    shooting efficiency metrics, zone-based analysis, and performance optimization
    for large datasets.
    """
    
    def __init__(self, court_type: CourtType = CourtType.NBA):
        """
        Initialize the shot chart processor.
        
        Args:
            court_type: Type of court (NBA or WNBA)
        """
        self.court_type = court_type
        self.court_geometry = COURT_GEOMETRIES[court_type]
        self._shot_cache = {}
        self._zone_cache = {}
        
    def validate_shot_data(self, shot_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate shot location data for completeness and correctness.
        
        Args:
            shot_data: Dictionary containing shot information
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Required fields validation
        required_fields = ['x', 'y', 'shot_result', 'player_id', 'game_id']
        for field in required_fields:
            if field not in shot_data or shot_data[field] is None:
                errors.append(f"Missing required field: {field}")
        
        # Coordinate validation
        if 'x' in shot_data:
            if not isinstance(shot_data['x'], (int, float)):
                errors.append("x coordinate must be numeric")
            elif not (0 <= shot_data['x'] <= self.court_geometry.court_length):
                errors.append(f"x coordinate out of bounds: {shot_data['x']}")
                
        if 'y' in shot_data:
            if not isinstance(shot_data['y'], (int, float)):
                errors.append("y coordinate must be numeric")
            elif not (0 <= shot_data['y'] <= self.court_geometry.court_width):
                errors.append(f"y coordinate out of bounds: {shot_data['y']}")
        
        # Shot result validation
        if 'shot_result' in shot_data:
            valid_results = ['made', 'missed', 1, 0, True, False]
            if shot_data['shot_result'] not in valid_results:
                errors.append(f"Invalid shot result: {shot_data['shot_result']}")
        
        return len(errors) == 0, errors
    
    def calculate_distance_from_basket(self, x: float, y: float, basket_x: float = 47.0) -> float:
        """
        Calculate shot distance from basket in feet.
        
        Args:
            x: Shot x coordinate
            y: Shot y coordinate  
            basket_x: Basket x coordinate (default: center of court)
            
        Returns:
            Distance in feet from basket
        """
        if not (isinstance(x, (int, float)) and isinstance(y, (int, float))):
            return 0.0
            
        return np.sqrt((x - basket_x) ** 2 + y ** 2)
    
    def aggregate_shot_zones(self, shot_data: List[ShotLocation]) -> Dict[str, Dict[str, int]]:
        """
        Aggregate shot data into standard NBA zones.
        
        Args:
            shot_data: List of ShotLocation objects
            
        Returns:
            Dictionary mapping zone names to shot counts and makes
        """
        if not shot_data:
            return {}
        
        zones = {
            'paint': {'attempts': 0, 'makes': 0},
            'mid_range': {'attempts': 0, 'makes': 0},
            'three_point': {'attempts': 0, 'makes': 0},
            'restricted_area': {'attempts': 0, 'makes': 0},
            'corner_three': {'attempts': 0, 'makes': 0},
            'elbow': {'attempts': 0, 'makes': 0}
        }
        
        for shot in shot_data:
            if not isinstance(shot.x, (int, float)) or not isinstance(shot.y, (int, float)):
                continue
                
            # Calculate distance from basket
            distance = self.calculate_distance_from_basket(shot.x, shot.y)
            if distance <= 4:
                zone = 'restricted_area'
            elif distance <= 8:
                zone = 'paint'
            elif distance <= self.court_geometry.three_point_arc - 1:
                zone = 'mid_range'
            elif distance <= self.court_geometry.three_point_arc + 1:
                # Check for corner three (within 3 feet of sideline)
                if shot.y <= 3 or shot.y >= self.court_geometry.court_width - 3:
                    zone = 'corner_three'
                else:
                    zone = 'three_point'
            else:
                zone = 'three_point'
            
            # Check for elbow shots (high elbow area)
            if 8 <= shot.x <= 20 and 14 <= shot.y <= 20:
                zone = 'elbow'
            
            if zone in zones:
                zones[zone]['attempts'] += 1
                if shot.shot_result == ShotResult.MADE:
                    zones[zone]['makes'] += 1
        
        return zones
    
    def calculate_effective_field_goal_percentage(self, shot_data: List[ShotLocation]) -> Dict[str, float]:
        """
        Calculate effective field goal percentage for various groupings.
        
        Formula: eFG% = (FGM + 0.5 * 3PM) / FGA
        
        Args:
            shot_data: List of ShotLocation objects
            
        Returns:
            Dictionary with eFG% metrics
        """
        if not shot_data:
            return {}
        
        # Filter out invalid data
        valid_shots = []
        for shot in shot_data:
            if isinstance(shot.x, (int, float)) and isinstance(shot.y, (int, float)):
                valid_shots.append(shot)
        
        if not valid_shots:
            return {}
        
        total_fgm = 0
        total_3pm = 0
        total_fga = len(valid_shots)
        
        for shot in valid_shots:
            if shot.shot_result == ShotResult.MADE:
                total_fgm += 1
                if shot.shot_type == ShotType.THREE_POINTER:
                    total_3pm += 1
        
        overall_efg = (total_fgm + 0.5 * total_3pm) / total_fga if total_fga > 0 else 0
        
        # Calculate by shot type
        shot_type_stats = defaultdict(lambda: {'fgm': 0, 'three_pm': 0, 'fga': 0})
        
        for shot in valid_shots:
            shot_type_stats[shot.shot_type]['fga'] += 1
            if shot.shot_result == ShotResult.MADE:
                shot_type_stats[shot.shot_type]['fgm'] += 1
                if shot.shot_type == ShotType.THREE_POINTER:
                    shot_type_stats[shot.shot_type]['three_pm'] += 1
        
        efg_by_type = {}
        for shot_type, stats in shot_type_stats.items():
            fga = stats['fga']
            efg = (stats['fgm'] + 0.5 * stats['three_pm']) / fga if fga > 0 else 0
            efg_by_type[shot_type.value] = efg
        
        efg_by_type['overall'] = overall_efg
        
        return efg_by_type
    
    def create_heat_map_data(self, player_id: str, season: str, 
                           game_filter: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate heat map data for visualization.
        
        Args:
            player_id: Player identifier
            season: Season identifier
            game_filter: Optional filters for game selection
            
        Returns:
            Dictionary containing heat map coordinates and metadata
        """
        # This would typically fetch data from a database
        # For demonstration, we'll simulate the structure
        
        heat_data = {
            'player_id': player_id,
            'season': season,
            'court_type': self.court_type.value,
            'coordinates': [],
            'zone_efficiency': {},
            'shot_count': 0,
            'make_rate': 0.0,
            'metadata': {
                'total_attempts': 0,
                'total_makes': 0,
                'average_distance': 0.0,
                'dominant_shot_type': None
            }
        }
        
        # Simulate coordinate data (in real implementation, this would come from DB)
        # Each coordinate would have [x, y, result, shot_type]
        np.random.seed(42)  # For reproducible results
        n_shots = np.random.randint(100, 500)
        
        for i in range(n_shots):
            x = np.random.uniform(0, self.court_geometry.court_length)
            y = np.random.uniform(0, self.court_geometry.court_width)
            
            # Simulate shot results with realistic probability
            distance = self.calculate_distance_from_basket(x, y)
            if distance < 8:
                make_prob = 0.65
            elif distance < 15:
                make_prob = 0.45
            elif distance < 24:
                make_prob = 0.35
            else:
                make_prob = 0.30
            
            is_make = np.random.random() < make_prob
            result = 1 if is_make else 0
            
            # Determine shot type based on distance
            shot_type = "3pt" if distance > self.court_geometry.three_point_arc else "2pt"
            
            heat_data['coordinates'].append([x, y, result, shot_type])
        
        # Calculate zone efficiency
        shot_objects = []
        for coord in heat_data['coordinates']:
            shot_loc = ShotLocation(
                x=coord[0], y=coord[1],
                shot_result=ShotResult.MADE if coord[2] == 1 else ShotResult.MISSED,
                shot_type=ShotType.THREE_POINTER if coord[3] == "3pt" else ShotType.TWO_POINTER,
                player_id=player_id, game_id="", team_id=""
            )
            shot_objects.append(shot_loc)
        
        zone_data = self.aggregate_shot_zones(shot_objects)
        heat_data['zone_efficiency'] = zone_data
        
        # Update metadata
        heat_data['shot_count'] = len(heat_data['coordinates'])
        heat_data['metadata']['total_attempts'] = len(heat_data['coordinates'])
        heat_data['metadata']['total_makes'] = sum(coord[2] for coord in heat_data['coordinates'])
        heat_data['make_rate'] = heat_data['metadata']['total_makes'] / max(1, heat_data['shot_count'])
        
        return heat_data
    
    def calculate_shot_quality(self, shot_type: ShotType, defender_distance: float, 
                             shot_clock: float, additional_context: Optional[Dict] = None) -> float:
        """
        Calculate expected shot quality based on context.
        
        Args:
            shot_type: Type of shot taken
            defender_distance: Distance to nearest defender (feet)
            shot_clock: Time remaining on shot clock (seconds)
            additional_context: Additional context variables
            
        Returns:
            Expected field goal percentage (0.0 to 1.0)
        """
        # Base probabilities by shot type
        base_probabilities = {
            ShotType.DUNK: 0.85,
            ShotType.LAYUP: 0.65,
            ShotType.TWO_POINTER: 0.48,
            ShotType.MID_RANGE: 0.42,
            ShotType.THREE_POINTER: 0.35,
            ShotType.FREE_THROW: 0.80
        }
        
        base_prob = base_probabilities.get(shot_type, 0.40)
        
        # Adjust for defender distance
        if defender_distance >= 6:
            defender_multiplier = 1.15  # Open shots
        elif defender_distance >= 3:
            defender_multiplier = 1.0   # Contested
        else:
            defender_multiplier = 0.85  # Very close defense
        
        # Adjust for shot clock
        if shot_clock >= 15:
            clock_multiplier = 1.05  # Time to set up
        elif shot_clock >= 7:
            clock_multiplier = 1.0   # Normal time
        elif shot_clock >= 4:
            clock_multiplier = 0.95  # Hurried
        else:
            clock_multiplier = 0.85  # Very late in clock
        
        # Apply additional context adjustments
        context_multiplier = 1.0
        if additional_context:
            # Home court advantage
            if additional_context.get('is_home_game', False):
                context_multiplier *= 1.02
            
            # Quarter effect (clutch time)
            if additional_context.get('is_clutch', False):
                context_multiplier *= 0.98
            
            # Fatigue factor (minutes played)
            minutes_played = additional_context.get('minutes_played', 0)
            if minutes_played > 35:
                context_multiplier *= 0.95
        
        # Calculate final expected probability
        expected_prob = base_prob * defender_multiplier * clock_multiplier * context_multiplier
        
        # Ensure probability is within valid bounds
        return max(0.05, min(0.95, expected_prob))
    
    def analyze_shooting_splits(self, shot_data: List[ShotLocation], 
                              context: str) -> Dict[str, Dict[str, float]]:
        """
        Analyze shooting performance by various splits.
        
        Args:
            shot_data: List of ShotLocation objects
            context: Type of split ('left_right', 'home_away', 'quarter', 'opponent', etc.)
            
        Returns:
            Dictionary with split analysis results
        """
        if not shot_data:
            return {}
        
        # Group shots by context
        groups = defaultdict(list)
        
        for shot in shot_data:
            if not isinstance(shot.x, (int, float)) or not isinstance(shot.y, (int, float)):
                continue
                
            key = None
            
            if context == 'left_right':
                # Split court in half
                key = 'left' if shot.x < self.court_geometry.court_length / 2 else 'right'
            
            elif context == 'home_away':
                key = 'home' if shot.is_home_game else 'away'
            
            elif context == 'quarter':
                key = f"q{shot.quarter}" if shot.quarter else 'unknown'
            
            elif context == 'time_period':
                # Analyze by time periods (start, middle, end of game)
                if shot.time_remaining and shot.time_remaining > 36:
                    key = 'start'
                elif shot.time_remaining and shot.time_remaining > 12:
                    key = 'middle'
                else:
                    key = 'end'
            
            elif context == 'distance':
                distance = self.calculate_distance_from_basket(shot.x, shot.y)
                if distance < 8:
                    key = 'paint'
                elif distance < 15:
                    key = 'short_mid'
                elif distance < 22:
                    key = 'long_mid'
                else:
                    key = 'three_point'
            
            else:
                key = 'overall'
            
            if key:
                groups[key].append(shot)
        
        # Calculate statistics for each group
        split_stats = {}
        
        for group_name, group_shots in groups.items():
            if not group_shots:
                continue
                
            attempts = len(group_shots)
            makes = sum(1 for shot in group_shots if shot.shot_result == ShotResult.MADE)
            fgm_3pt = sum(1 for shot in group_shots 
                         if shot.shot_result == ShotResult.MADE and shot.shot_type == ShotType.THREE_POINTER)
            fga_3pt = sum(1 for shot in group_shots if shot.shot_type == ShotType.THREE_POINTER)
            
            fg_pct = makes / attempts if attempts > 0 else 0
            efg_pct = (makes + 0.5 * fgm_3pt) / attempts if attempts > 0 else 0
            three_pct = fgm_3pt / fga_3pt if fga_3pt > 0 else 0
            
            split_stats[group_name] = {
                'attempts': attempts,
                'makes': makes,
                'fg_pct': fg_pct,
                'efg_pct': efg_pct,
                'three_fga': fga_3pt,
                'three_fgm': fgm_3pt,
                'three_pct': three_pct,
                'avg_distance': np.mean([self.calculate_distance_from_basket(s.x, s.y) 
                                       for s in group_shots if isinstance(s.x, (int, float))])
            }
        
        return split_stats
    
    def calculate_assisted_vs_unassisted(self, shot_data: List[ShotLocation], 
                                       play_by_play: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Calculate assisted vs unassisted shot statistics.
        
        Args:
            shot_data: List of ShotLocation objects
            play_by_play: Optional play-by-play data for verification
            
        Returns:
            Dictionary with assisted shot statistics
        """
        if not shot_data:
            return {}
        
        # Use existing assist data if available
        assisted_shots = [shot for shot in shot_data if shot.is_assisted is not None]
        
        if assisted_shots:
            assisted_makes = sum(1 for shot in assisted_shots 
                               if shot.is_assisted and shot.shot_result == ShotResult.MADE)
            assisted_attempts = sum(1 for shot in assisted_shots if shot.is_assisted)
            
            unassisted_makes = sum(1 for shot in assisted_shots 
                                 if not shot.is_assisted and shot.shot_result == ShotResult.MADE)
            unassisted_attempts = sum(1 for shot in assisted_shots if not shot.is_assisted)
        else:
            # If no assist data available, attempt to derive from play-by-play
            assisted_makes = assisted_attempts = unassisted_makes = unassisted_attempts = 0
            
            if play_by_play:
                # This would require complex parsing of play-by-play data
                # For now, return empty results
                logger.warning("Play-by-play analysis not implemented in this version")
        
        total_assisted_fg_pct = assisted_makes / assisted_attempts if assisted_attempts > 0 else 0
        total_unassisted_fg_pct = unassisted_makes / unassisted_attempts if unassisted_attempts > 0 else 0
        
        result = {
            'assisted': {
                'attempts': assisted_attempts,
                'makes': assisted_makes,
                'fg_pct': total_assisted_fg_pct
            },
            'unassisted': {
                'attempts': unassisted_attempts,
                'makes': unassisted_makes,
                'fg_pct': total_unassisted_fg_pct
            },
            'overall': {
                'total_attempts': assisted_attempts + unassisted_attempts,
                'assisted_rate': assisted_attempts / max(1, assisted_attempts + unassisted_attempts)
            }
        }
        
        return result
    
    def generate_shooting_report(self, player_id: str, season: str) -> Dict[str, Any]:
        """
        Generate comprehensive shooting analysis report.
        
        Args:
            player_id: Player identifier
            season: Season identifier
            
        Returns:
            Comprehensive shooting report dictionary
        """
        # In a real implementation, this would fetch data from database
        # For demonstration, we'll simulate the data structure
        
        report = {
            'player_id': player_id,
            'season': season,
            'court_type': self.court_type.value,
            'overview': {},
            'zone_analysis': {},
            'shot_quality': {},
            'splits': {},
            'situational': {},
            'trends': {},
            'comparison': {},
            'recommendations': []
        }
        
        # Generate sample data
        np.random.seed(hash(player_id) % 1000)
        
        # Overview statistics
        total_attempts = np.random.randint(800, 2000)
        total_makes = int(total_attempts * np.random.uniform(0.35, 0.55))
        
        report['overview'] = {
            'total_attempts': total_attempts,
            'total_makes': total_makes,
            'fg_pct': total_makes / total_attempts,
            'three_attempts': int(total_attempts * np.random.uniform(0.25, 0.45)),
            'three_makes': int(total_attempts * np.random.uniform(0.08, 0.18)),
            'free_throws': int(total_attempts * np.random.uniform(0.05, 0.15)),
            'avg_distance': np.random.uniform(12, 18),
            'efg_pct': 0  # Will calculate below
        }
        
        # Calculate eFG%
        three_makes = report['overview']['three_makes']
        report['overview']['efg_pct'] = (total_makes + 0.5 * three_makes) / total_attempts
        
        # Create sample shot data for analysis
        sample_shots = []
        for i in range(total_attempts):
            x = np.random.uniform(0, self.court_geometry.court_length)
            y = np.random.uniform(0, self.court_geometry.court_width)
            
            distance = self.calculate_distance_from_basket(x, y)
            shot_type = ShotType.THREE_POINTER if distance > self.court_geometry.three_point_arc else ShotType.TWO_POINTER
            
            # Simulate realistic make probability based on distance
            if distance < 8:
                make_prob = 0.65
            elif distance < 15:
                make_prob = 0.45
            elif distance < 24:
                make_prob = 0.35
            else:
                make_prob = 0.30
            
            is_make = np.random.random() < make_prob
            shot_result = ShotResult.MADE if is_make else ShotResult.MISSED
            
            shot = ShotLocation(
                x=x, y=y,
                shot_result=shot_result,
                shot_type=shot_type,
                player_id=player_id,
                game_id="", team_id="",
                is_home_game=np.random.choice([True, False]),
                quarter=np.random.randint(1, 5),
                time_remaining=np.random.uniform(0, 48*60),
                is_assisted=np.random.choice([True, False], p=[0.4, 0.6])
            )
            sample_shots.append(shot)
        
        # Zone analysis
        report['zone_analysis'] = self.aggregate_shot_zones(sample_shots)
        
        # eFG% by shot type
        report['shot_quality'] = self.calculate_effective_field_goal_percentage(sample_shots)
        
        # Shooting splits
        report['splits'] = {
            'left_right': self.analyze_shooting_splits(sample_shots, 'left_right'),
            'home_away': self.analyze_shooting_splits(sample_shots, 'home_away'),
            'quarter': self.analyze_shooting_splits(sample_shots, 'quarter'),
            'distance': self.analyze_shooting_splits(sample_shots, 'distance')
        }
        
        # Situational analysis
        report['situational'] = self.calculate_assisted_vs_unassisted(sample_shots)
        
        # Generate recommendations
        recommendations = []
        
        # Analyze zone efficiency for recommendations
        zone_eff = report['zone_analysis']
        paint_eff = zone_eff.get('paint', {}).get('makes', 0) / max(1, zone_eff.get('paint', {}).get('attempts', 1))
        mid_eff = zone_eff.get('mid_range', {}).get('makes', 0) / max(1, zone_eff.get('mid_range', {}).get('attempts', 1))
        three_eff = zone_eff.get('three_point', {}).get('makes', 0) / max(1, zone_eff.get('three_point', {}).get('attempts', 1))
        
        if mid_eff < paint_eff - 0.1:
            recommendations.append("Consider taking more shots in the paint area - higher efficiency")
        
        if three_eff > 0.38:
            recommendations.append("Excellent three-point shooting - consider increasing volume")
        
        if report['overview']['efg_pct'] < 0.48:
            recommendations.append("Overall shooting efficiency is below league average")
        
        report['recommendations'] = recommendations
        
        return report
    
    def batch_process_shots(self, shot_batches: List[List[ShotLocation]]) -> List[Dict[str, Any]]:
        """
        Process multiple batches of shots for performance optimization.
        
        Args:
            shot_batches: List of shot data batches
            
        Returns:
            List of processed batch results
        """
        results = []
        
        for i, batch in enumerate(shot_batches):
            logger.info(f"Processing batch {i+1}/{len(shot_batches)}")
            
            batch_result = {
                'batch_id': i,
                'shot_count': len(batch),
                'zone_analysis': self.aggregate_shot_zones(batch),
                'efg_percentage': self.calculate_effective_field_goal_percentage(batch),
                'processing_time': 0  # Would measure actual time in production
            }
            
            results.append(batch_result)
        
        return results
    
    def export_visualization_data(self, shot_data: List[ShotLocation], 
                                export_format: str = 'json') -> str:
        """
        Export shot data optimized for visualization.
        
        Args:
            shot_data: List of ShotLocation objects
            export_format: Format for export ('json', 'csv', 'geojson')
            
        Returns:
            Exported data as string
        """
        if export_format == 'json':
            export_data = []
            for shot in shot_data:
                if not isinstance(shot.x, (int, float)) or not isinstance(shot.y, (int, float)):
                    continue
                
                export_data.append({
                    'x': shot.x,
                    'y': shot.y,
                    'result': shot.shot_result.value,
                    'type': shot.shot_type.value,
                    'distance': self.calculate_distance_from_basket(shot.x, shot.y),
                    'player_id': shot.player_id,
                    'game_id': shot.game_id,
                    'is_home': shot.is_home_game,
                    'quarter': shot.quarter,
                    'is_assisted': shot.is_assisted
                })
            
            import json
            return json.dumps(export_data, indent=2)
        
        elif export_format == 'csv':
            import csv
            from io import StringIO
            
            output = StringIO()
            writer = csv.writer(output)
            
            # Header
            writer.writerow(['x', 'y', 'result', 'type', 'distance', 'player_id', 
                           'game_id', 'is_home', 'quarter', 'is_assisted'])
            
            # Data
            for shot in shot_data:
                if not isinstance(shot.x, (int, float)) or not isinstance(shot.y, (int, float)):
                    continue
                
                writer.writerow([
                    shot.x, shot.y, shot.shot_result.value, shot.shot_type.value,
                    self.calculate_distance_from_basket(shot.x, shot.y),
                    shot.player_id, shot.game_id, shot.is_home_game, shot.quarter,
                    shot.is_assisted
                ])
            
            return output.getvalue()
        
        else:
            raise ValueError(f"Unsupported export format: {export_format}")


# Example usage and testing
def create_sample_shot_data(n_shots: int = 100, court_type: CourtType = CourtType.NBA) -> List[ShotLocation]:
    """
    Create sample shot data for testing and demonstration.
    
    Args:
        n_shots: Number of shots to generate
        court_type: Type of court geometry to use
        
    Returns:
        List of sample ShotLocation objects
    """
    geometry = COURT_GEOMETRIES[court_type]
    shots = []
    
    np.random.seed(42)
    
    for i in range(n_shots):
        # Generate random shot location
        x = np.random.uniform(0, geometry.court_length)
        y = np.random.uniform(0, geometry.court_width)
        
        # Calculate distance and determine shot type
        distance = np.sqrt((x - 47) ** 2 + y ** 2)
        if distance > geometry.three_point_arc:
            shot_type = ShotType.THREE_POINTER
        else:
            shot_type = ShotType.TWO_POINTER
        
        # Simulate realistic make probability
        if distance < 8:
            make_prob = 0.65
        elif distance < 15:
            make_prob = 0.45
        elif distance < 24:
            make_prob = 0.35
        else:
            make_prob = 0.30
        
        is_make = np.random.random() < make_prob
        shot_result = ShotResult.MADE if is_make else ShotResult.MISSED
        
        shot = ShotLocation(
            x=x, y=y,
            shot_result=shot_result,
            shot_type=shot_type,
            player_id=f"player_{i % 10}",  # 10 different players
            game_id=f"game_{i % 50}",      # 50 different games
            team_id=f"team_{i % 5}",       # 5 different teams
            opponent_id=f"team_{(i + 1) % 5}",
            quarter=np.random.randint(1, 5),
            time_remaining=np.random.uniform(0, 48*60),
            shot_clock=np.random.uniform(0, 24),
            defender_distance=np.random.uniform(0, 8),
            is_assisted=np.random.choice([True, False], p=[0.4, 0.6]),
            is_home_game=np.random.choice([True, False]),
            season="2023-24",
            player_age=np.random.uniform(22, 35)
        )
        shots.append(shot)
    
    return shots


def main():
    """
    Demonstration of the ShotChartProcessor functionality.
    """
    print("Shot Chart Processor Demonstration")
    print("=" * 50)
    
    # Initialize processor
    processor = ShotChartProcessor(CourtType.NBA)
    
    # Create sample data
    sample_shots = create_sample_shot_data(500)
    
    # 1. Validate shot data
    print("\n1. Data Validation:")
    sample_shot_dict = {
        'x': 25.0, 'y': 15.0, 'shot_result': 'made', 
        'player_id': 'player_1', 'game_id': 'game_1'
    }
    is_valid, errors = processor.validate_shot_data(sample_shot_dict)
    print(f"Data valid: {is_valid}")
    if errors:
        print(f"Errors: {errors}")
    
    # 2. Zone analysis
    print("\n2. Zone Analysis:")
    zone_data = processor.aggregate_shot_zones(sample_shots)
    for zone, stats in zone_data.items():
        if stats['attempts'] > 0:
            fg_pct = stats['makes'] / stats['attempts']
            print(f"{zone}: {stats['attempts']} attempts, {fg_pct:.3f} FG%")
    
    # 3. Effective Field Goal Percentage
    print("\n3. Effective Field Goal Percentage:")
    efg_data = processor.calculate_effective_field_goal_percentage(sample_shots)
    print(f"Overall eFG%: {efg_data['overall']:.3f}")
    for shot_type, efg_pct in efg_data.items():
        if shot_type != 'overall':
            print(f"{shot_type}: {efg_pct:.3f} eFG%")
    
    # 4. Heat map data
    print("\n4. Heat Map Data:")
    heat_data = processor.create_heat_map_data("player_1", "2023-24")
    print(f"Generated {heat_data['shot_count']} shot coordinates")
    print(f"Overall make rate: {heat_data['make_rate']:.3f}")
    
    # 5. Shot quality calculation
    print("\n5. Shot Quality Analysis:")
    shot_quality = processor.calculate_shot_quality(
        ShotType.THREE_POINTER, 
        defender_distance=5.0, 
        shot_clock=15.0,
        additional_context={'is_home_game': True}
    )
    print(f"Expected FG% for 3PT with 5ft defender: {shot_quality:.3f}")
    
    # 6. Shooting splits
    print("\n6. Shooting Splits:")
    splits = processor.analyze_shooting_splits(sample_shots, 'left_right')
    for side, stats in splits.items():
        print(f"{side}: {stats['attempts']} attempts, {stats['fg_pct']:.3f} FG%")
    
    # 7. Assisted vs Unassisted
    print("\n7. Assisted vs Unassisted:")
    assist_data = processor.calculate_assisted_vs_unassisted(sample_shots)
    print(f"Assisted rate: {assist_data['overall']['assisted_rate']:.3f}")
    
    # 8. Comprehensive report
    print("\n8. Comprehensive Shooting Report:")
    report = processor.generate_shooting_report("player_1", "2023-24")
    print(f"Total attempts: {report['overview']['total_attempts']}")
    print(f"Overall FG%: {report['overview']['fg_pct']:.3f}")
    print(f"eFG%: {report['overview']['efg_pct']:.3f}")
    print(f"Recommendations: {len(report['recommendations'])}")
    
    print("\n" + "=" * 50)
    print("Demonstration completed!")


if __name__ == "__main__":
    main()