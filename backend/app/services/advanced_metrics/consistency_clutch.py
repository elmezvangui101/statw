"""Advanced analytics for Consistency Score and Clutch Performance metrics."""
from typing import List, Dict, Optional, Tuple, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import joinedload
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

from app.models.database import PlayerStats, Player, Team, Game, PlayByPlay, ShotChartData


class ConsistencyClutchMetrics:
    """Service for calculating consistency and clutch performance metrics."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def calculate_consistency_score(
        self,
        player_id: int,
        season: int,
        min_games: int = 10
    ) -> Dict[str, Any]:
        """
        Calculate player consistency score using coefficient of variation
        and percentage of 'reliable' games (within 20% of season avg).
        
        Args:
            player_id: Player ID
            season: Season year
            min_games: Minimum games to calculate (default: 10)
            
        Returns:
            Dict containing consistency metrics
        """
        # Get player's game logs for the season
        query = (
            select(PlayerStats)
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season,
                    PlayerStats.minutes_played > 0
                )
            )
            .order_by(PlayerStats.game_date)
        )
        
        result = await self.db.execute(query)
        game_logs = result.scalars().all()
        
        if len(game_logs) < min_games:
            return {
                'player_id': player_id,
                'season': season,
                'games_played': len(game_logs),
                'status': 'insufficient_data',
                'message': f'Need at least {min_games} games, have {len(game_logs)}'
            }
        
        # Convert to DataFrame for easier calculations
        stats_data = []
        for log in game_logs:
            stats_data.append({
                'game_date': log.game_date,
                'points': float(log.points) if log.points else 0,
                'field_goals_made': float(log.field_goals_made) if log.field_goals_made else 0,
                'field_goals_attempted': float(log.field_goals_attempted) if log.field_goals_attempted else 0,
                'three_pointers_made': float(log.three_pointers_made) if log.three_pointers_made else 0,
                'three_pointers_attempted': float(log.three_pointers_attempted) if log.three_pointers_attempted else 0,
                'rebounds': float(log.rebounds) if log.rebounds else 0,
                'assists': float(log.assists) if log.assists else 0,
                'minutes_played': float(log.minutes_played) if log.minutes_played else 0,
                'true_shooting_pct': float(log.true_shooting_pct) if log.true_shooting_pct else 0,
                'usage_rate': float(log.usage_rate) if log.usage_rate else 0,
                'plus_minus': float(log.plus_minus) if log.plus_minus else 0
            })
        
        df = pd.DataFrame(stats_data)
        
        # Calculate key statistics for consistency analysis
        key_stats = ['points', 'rebounds', 'assists', 'minutes_played']
        consistency_metrics = {}
        
        for stat in key_stats:
            if stat in df.columns and df[stat].sum() > 0:
                values = df[stat].values
                
                # Calculate coefficient of variation (CV = SD/Mean)
                mean_val = np.mean(values)
                std_val = np.std(values)
                cv = std_val / mean_val if mean_val > 0 else float('inf')
                
                # Calculate reliable games (within 20% of season average)
                threshold = 0.20 * mean_val
                reliable_games = np.sum(np.abs(values - mean_val) <= threshold)
                reliability_pct = (reliable_games / len(values)) * 100
                
                # Game-by-game variance analysis
                game_variance = np.var(values)
                
                consistency_metrics[stat] = {
                    'mean': mean_val,
                    'std_dev': std_val,
                    'coefficient_of_variation': cv,
                    'reliable_games': int(reliable_games),
                    'total_games': len(values),
                    'reliability_percentage': reliability_pct,
                    'variance': game_variance,
                    'consistency_rating': self._calculate_consistency_rating(cv, reliability_pct)
                }
        
        # Overall consistency score (weighted average of key stats)
        overall_score = self._calculate_overall_consistency_score(consistency_metrics)
        
        # Trend analysis (first half vs second half of season)
        mid_point = len(df) // 2
        first_half = df.iloc[:mid_point] if mid_point > 0 else df
        second_half = df.iloc[mid_point:] if mid_point < len(df) else df
        
        trend_analysis = {}
        for stat in key_stats:
            if stat in df.columns and df[stat].sum() > 0:
                first_half_avg = first_half[stat].mean() if len(first_half) > 0 else 0
                second_half_avg = second_half[stat].mean() if len(second_half) > 0 else 0
                
                if first_half_avg > 0:
                    trend_pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100
                else:
                    trend_pct = 0
                
                trend_analysis[stat] = {
                    'first_half_avg': first_half_avg,
                    'second_half_avg': second_half_avg,
                    'trend_percentage': trend_pct,
                    'improving': trend_pct > 5,
                    'declining': trend_pct < -5
                }
        
        return {
            'player_id': player_id,
            'season': season,
            'games_played': len(game_logs),
            'overall_consistency_score': overall_score,
            'consistency_metrics': consistency_metrics,
            'trend_analysis': trend_analysis,
            'calculation_date': datetime.now().isoformat()
        }
    
    def _calculate_consistency_rating(self, cv: float, reliability_pct: float) -> str:
        """
        Calculate consistency rating based on CV and reliability percentage.
        
        Args:
            cv: Coefficient of variation
            reliability_pct: Percentage of reliable games
            
        Returns:
            Rating: 'Excellent', 'Good', 'Average', 'Below Average', 'Poor'
        """
        # Lower CV is better, higher reliability % is better
        if cv <= 0.25 and reliability_pct >= 80:
            return 'Excellent'
        elif cv <= 0.35 and reliability_pct >= 65:
            return 'Good'
        elif cv <= 0.50 and reliability_pct >= 50:
            return 'Average'
        elif cv <= 0.70 and reliability_pct >= 35:
            return 'Below Average'
        else:
            return 'Poor'
    
    def _calculate_overall_consistency_score(self, metrics: Dict) -> float:
        """
        Calculate weighted overall consistency score.
        
        Args:
            metrics: Dictionary of consistency metrics by stat
            
        Returns:
            Overall score (0-100 scale)
        """
        if not metrics:
            return 0.0
        
        # Weights for different stats (points most important for offensive consistency)
        weights = {
            'points': 0.4,
            'rebounds': 0.2,
            'assists': 0.2,
            'minutes_played': 0.2
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for stat, data in metrics.items():
            if stat in weights and data['coefficient_of_variation'] != float('inf'):
                weight = weights[stat]
                
                # Convert CV to score (lower CV = higher score)
                cv = data['coefficient_of_variation']
                cv_score = max(0, 100 - (cv * 100))  # CV of 1.0 = 0 points, CV of 0 = 100 points
                
                # Factor in reliability percentage
                reliability_factor = data['reliability_percentage'] / 100
                
                stat_score = cv_score * reliability_factor
                total_score += stat_score * weight
                total_weight += weight
        
        return round(total_score / total_weight if total_weight > 0 else 0, 2)
    
    async def calculate_clutch_performance(
        self,
        player_id: int,
        season: int,
        min_clutch_minutes: float = 5.0
    ) -> Dict[str, Any]:
        """
        Calculate clutch performance for last 5 minutes with score within 5 points.
        
        Args:
            player_id: Player ID
            season: Season year
            min_clutch_minutes: Minimum clutch minutes required (default: 5.0)
            
        Returns:
            Dict containing clutch performance metrics
        """
        # Get games where player played in clutch time
        clutch_games_query = (
            select(Game.id, Game.game_date, Game.home_team_id, Game.away_team_id,
                   Game.home_score, Game.away_score, PlayerStats.minutes_played)
            .join(PlayerStats, Game.id == PlayerStats.game_id)
            .where(
                and_(
                    PlayerStats.player_id == player_id,
                    PlayerStats.season == season,
                    PlayerStats.minutes_played > 0
                )
            )
            .order_by(Game.game_date)
        )
        
        result = await self.db.execute(clutch_games_query)
        games = result.all()
        
        if not games:
            return {
                'player_id': player_id,
                'season': season,
                'games_played': 0,
                'status': 'no_data',
                'message': 'No games found for player in specified season'
            }
        
        clutch_performance_data = []
        total_clutch_minutes = 0.0
        total_clutch_points = 0
        total_clutch_possessions = 0
        
        for game in games:
            game_id, game_date, home_team_id, away_team_id, home_score, away_score, minutes_played = game
            
            # Get play-by-play data for clutch time (last 5 minutes of 4th quarter or overtime)
            clutch_plays = await self._get_clutch_plays(game_id, player_id)
            
            if clutch_plays:
                game_clutch_stats = self._analyze_game_clutch_performance(
                    clutch_plays, player_id, home_team_id, away_team_id, home_score, away_score
                )
                clutch_performance_data.append({
                    'game_id': game_id,
                    'game_date': game_date,
                    'home_team_id': home_team_id,
                    'away_team_id': away_team_id,
                    'final_score': f"{home_score}-{away_score}",
                    'clutch_stats': game_clutch_stats
                })
                
                total_clutch_minutes += game_clutch_stats.get('clutch_minutes', 0)
                total_clutch_points += game_clutch_stats.get('clutch_points', 0)
                total_clutch_possessions += game_clutch_stats.get('clutch_possessions', 0)
        
        if total_clutch_minutes < min_clutch_minutes:
            return {
                'player_id': player_id,
                'season': season,
                'games_played': len(games),
                'clutch_games_identified': len(clutch_performance_data),
                'total_clutch_minutes': round(total_clutch_minutes, 1),
                'status': 'insufficient_clutch_time',
                'message': f'Need at least {min_clutch_minutes} clutch minutes, have {round(total_clutch_minutes, 1)}'
            }
        
        # Aggregate clutch performance metrics
        aggregate_stats = self._aggregate_clutch_performance(clutch_performance_data)
        
        # Calculate weighted clutch rating
        clutch_rating = self._calculate_clutch_rating(aggregate_stats, total_clutch_minutes)
        
        return {
            'player_id': player_id,
            'season': season,
            'games_played': len(games),
            'clutch_games_identified': len(clutch_performance_data),
            'total_clutch_minutes': round(total_clutch_minutes, 1),
            'total_clutch_points': total_clutch_points,
            'clutch_performance': aggregate_stats,
            'clutch_rating': clutch_rating,
            'game_by_game': clutch_performance_data,
            'calculation_date': datetime.now().isoformat()
        }
    
    async def _get_clutch_plays(self, game_id: int, player_id: int) -> List[Dict]:
        """
        Get clutch plays for a player in a specific game.
        Clutch time: Last 5 minutes of 4th quarter or overtime periods
        with score differential of 5 points or less.
        """
        # Get play-by-play data for the game
        pbp_query = (
            select(PlayByPlay)
            .where(PlayByPlay.game_id == game_id)
            .order_by(PlayByPlay.period, PlayByPlay.time_remaining)
        )
        
        result = await self.db.execute(pbp_query)
        plays = result.scalars().all()
        
        clutch_plays = []
        score_differential = None
        
        for play in plays:
            # Determine if play is in clutch time
            period = play.period
            time_str = play.time_remaining
            
            # Clutch time conditions:
            # - 4th quarter or overtime (period >= 4)
            # - 5:00 or less remaining
            # - Score differential <= 5 points
            
            if period >= 4 and time_str:
                try:
                    # Parse time (format: "MM:SS")
                    minutes, seconds = map(int, time_str.split(':'))
                    time_remaining_minutes = minutes + (seconds / 60)
                    
                    # Check if within last 5 minutes
                    if time_remaining_minutes <= 5.0:
                        # Calculate score differential if we have scores
                        if play.home_score is not None and play.away_score is not None:
                            score_differential = abs(play.home_score - play.away_score)
                        
                        # Check if score is close (within 5 points)
                        if score_differential is not None and score_differential <= 5:
                            clutch_plays.append({
                                'period': period,
                                'time_remaining': time_str,
                                'play_type': play.play_type,
                                'description': play.description,
                                'player_id': play.player_id,
                                'team_id': play.team_id,
                                'home_score': play.home_score,
                                'away_score': play.away_score,
                                'score_differential': score_differential,
                                'play_data': play.play_data
                            })
                except (ValueError, TypeError):
                    continue
        
        return clutch_plays
    
    def _analyze_game_clutch_performance(
        self,
        clutch_plays: List[Dict],
        player_id: int,
        home_team_id: int,
        away_team_id: int,
        home_score: int,
        away_score: int
    ) -> Dict[str, Any]:
        """
        Analyze clutch performance for a single game.
        """
        player_plays = [play for play in clutch_plays if play['player_id'] == player_id]
        
        if not player_plays:
            return {'clutch_minutes': 0, 'clutch_possessions': 0}
        
        # Calculate clutch minutes (estimate based on plays)
        clutch_minutes = len(set(play['time_remaining'] for play in player_plays)) * 0.5  # Rough estimate
        
        # Count different types of plays
        field_goal_attempts = 0
        field_goal_makes = 0
        three_point_attempts = 0
        three_point_makes = 0
        free_throw_attempts = 0
        free_throw_makes = 0
        assists = 0
        rebounds = 0
        turnovers = 0
        steals = 0
        blocks = 0
        points = 0
        clutch_possessions = 0
        
        # Determine player's team
        player_team_id = player_plays[0]['team_id']
        opponent_team_id = home_team_id if player_team_id == away_team_id else away_team_id
        
        # Get team scores at clutch time
        clutch_scores = []
        for play in player_plays:
            if play['home_score'] is not None and play['away_score'] is not None:
                clutch_scores.append({
                    'home_score': play['home_score'],
                    'away_score': play['away_score']
                })
        
        if clutch_scores:
            final_clutch_home = clutch_scores[-1]['home_score']
            final_clutch_away = clutch_scores[-1]['away_score']
        else:
            final_clutch_home = home_score
            final_clutch_away = away_score
        
        # Analyze each play
        for play in player_plays:
            play_type = play['play_type'].lower() if play['play_type'] else ''
            description = play['description'].lower() if play['description'] else ''
            
            # Field goals
            if 'field goal' in play_type or 'shot' in play_type:
                field_goal_attempts += 1
                clutch_possessions += 1
                
                if 'made' in description or 'makes' in description:
                    field_goal_makes += 1
                    points += 2
                    
                    # Check if it's a 3-pointer
                    if 'three' in description or '3-pt' in description:
                        three_point_attempts += 1
                        three_point_makes += 1
                        points += 1  # Adjust from 2 to 3
            
            # Free throws
            elif 'free throw' in play_type or ('fta' in play_type and 'ftm' in play_type):
                free_throw_attempts += 1
                clutch_possessions += 1
                
                if 'made' in description or 'makes' in description:
                    free_throw_makes += 1
                    points += 1
            
            # Assists
            elif 'assist' in play_type:
                assists += 1
            
            # Rebounds
            elif 'rebound' in play_type:
                rebounds += 1
            
            # Turnovers
            elif 'turnover' in play_type:
                turnovers += 1
                clutch_possessions += 1  # Turnover ends a possession
            
            # Steals
            elif 'steal' in play_type:
                steals += 1
            
            # Blocks
            elif 'block' in play_type:
                blocks += 1
        
        # Calculate clutch +/- (simplified)
        final_home_score = final_clutch_home
        final_away_score = final_clutch_away
        initial_home = clutch_scores[0]['home_score'] if clutch_scores else home_score
        initial_away = clutch_scores[0]['away_score'] if clutch_scores else away_score
        
        if player_team_id == home_team_id:
            clutch_plus_minus = (final_home_score - initial_home) - (final_away_score - initial_away)
        else:
            clutch_plus_minus = (final_away_score - initial_away) - (final_home_score - initial_home)
        
        # Calculate shooting percentages
        fg_pct = (field_goal_makes / field_goal_attempts * 100) if field_goal_attempts > 0 else 0
        three_pt_pct = (three_point_makes / three_point_attempts * 100) if three_point_attempts > 0 else 0
        ft_pct = (free_throw_makes / free_throw_attempts * 100) if free_throw_attempts > 0 else 0
        
        # Estimate true shooting percentage for clutch time
        if field_goal_attempts > 0 or free_throw_attempts > 0:
            clutch_points_estimated = field_goal_makes * 2 + three_point_makes + free_throw_makes
            clutch_possessions_estimated = field_goal_attempts + (0.44 * free_throw_attempts)
            ts_pct = (clutch_points_estimated / (2 * clutch_possessions_estimated)) * 100 if clutch_possessions_estimated > 0 else 0
        else:
            ts_pct = 0
        
        # Estimate usage rate in clutch time
        estimated_clutch_minutes = max(clutch_minutes, 1.0)  # Avoid division by zero
        estimated_team_possessions = clutch_possessions * 1.2  # Rough estimate
        usage_rate = (clutch_possessions / estimated_team_possessions) * 100 if estimated_team_possessions > 0 else 0
        
        return {
            'clutch_minutes': round(clutch_minutes, 1),
            'clutch_points': points,
            'clutch_possessions': clutch_possessions,
            'field_goals': {'made': field_goal_makes, 'attempted': field_goal_attempts, 'pct': round(fg_pct, 1)},
            'three_pointers': {'made': three_point_makes, 'attempted': three_point_attempts, 'pct': round(three_pt_pct, 1)},
            'free_throws': {'made': free_throw_makes, 'attempted': free_throw_attempts, 'pct': round(ft_pct, 1)},
            'assists': assists,
            'rebounds': rebounds,
            'turnovers': turnovers,
            'steals': steals,
            'blocks': blocks,
            'plus_minus': clutch_plus_minus,
            'true_shooting_pct': round(ts_pct, 1),
            'usage_rate': round(usage_rate, 1),
            'points_per_clutch_minute': round(points / estimated_clutch_minutes, 2) if clutch_minutes > 0 else 0
        }
    
    def _aggregate_clutch_performance(self, game_data: List[Dict]) -> Dict[str, Any]:
        """
        Aggregate clutch performance across all games.
        """
        if not game_data:
            return {}
        
        # Initialize accumulators
        totals = {
            'games': len(game_data),
            'clutch_minutes': 0,
            'clutch_points': 0,
            'clutch_possessions': 0,
            'fg_made': 0,
            'fg_attempted': 0,
            'three_pt_made': 0,
            'three_pt_attempted': 0,
            'ft_made': 0,
            'ft_attempted': 0,
            'assists': 0,
            'rebounds': 0,
            'turnovers': 0,
            'steals': 0,
            'blocks': 0,
            'plus_minus': 0
        }
        
        # Aggregate from each game
        for game in game_data:
            stats = game['clutch_stats']
            totals['clutch_minutes'] += stats.get('clutch_minutes', 0)
            totals['clutch_points'] += stats.get('clutch_points', 0)
            totals['clutch_possessions'] += stats.get('clutch_possessions', 0)
            totals['fg_made'] += stats.get('field_goals', {}).get('made', 0)
            totals['fg_attempted'] += stats.get('field_goals', {}).get('attempted', 0)
            totals['three_pt_made'] += stats.get('three_pointers', {}).get('made', 0)
            totals['three_pt_attempted'] += stats.get('three_pointers', {}).get('attempted', 0)
            totals['ft_made'] += stats.get('free_throws', {}).get('made', 0)
            totals['ft_attempted'] += stats.get('free_throws', {}).get('attempted', 0)
            totals['assists'] += stats.get('assists', 0)
            totals['rebounds'] += stats.get('rebounds', 0)
            totals['turnovers'] += stats.get('turnovers', 0)
            totals['steals'] += stats.get('steals', 0)
            totals['blocks'] += stats.get('blocks', 0)
            totals['plus_minus'] += stats.get('plus_minus', 0)
        
        # Calculate percentages and rates
        fg_pct = (totals['fg_made'] / totals['fg_attempted'] * 100) if totals['fg_attempted'] > 0 else 0
        three_pt_pct = (totals['three_pt_made'] / totals['three_pt_attempted'] * 100) if totals['three_pt_attempted'] > 0 else 0
        ft_pct = (totals['ft_made'] / totals['ft_attempted'] * 100) if totals['ft_attempted'] > 0 else 0
        
        # True shooting percentage
        clutch_points_estimated = totals['fg_made'] * 2 + totals['three_pt_made'] + totals['ft_made']
        clutch_possessions_estimated = totals['fg_attempted'] + (0.44 * totals['ft_attempted'])
        ts_pct = (clutch_points_estimated / (2 * clutch_possessions_estimated)) * 100 if clutch_possessions_estimated > 0 else 0
        
        # Usage rate and other metrics
        usage_rate = (totals['clutch_possessions'] / totals['clutch_possessions']) * 100 if totals['clutch_possessions'] > 0 else 0
        points_per_clutch_minute = totals['clutch_points'] / totals['clutch_minutes'] if totals['clutch_minutes'] > 0 else 0
        
        return {
            'total_clutch_minutes': round(totals['clutch_minutes'], 1),
            'total_clutch_points': totals['clutch_points'],
            'games_with_clutch_time': totals['games'],
            'field_goal_percentage': round(fg_pct, 1),
            'three_point_percentage': round(three_pt_pct, 1),
            'free_throw_percentage': round(ft_pct, 1),
            'true_shooting_percentage': round(ts_pct, 1),
            'usage_rate': round(usage_rate, 1),
            'points_per_clutch_minute': round(points_per_clutch_minute, 2),
            'assists': totals['assists'],
            'rebounds': totals['rebounds'],
            'turnovers': totals['turnovers'],
            'steals': totals['steals'],
            'blocks': totals['blocks'],
            'plus_minus': totals['plus_minus'],
            'clutch_possessions': totals['clutch_possessions'],
            'shooting_summary': {
                'field_goals': f"{totals['fg_made']}-{totals['fg_attempted']}",
                'three_pointers': f"{totals['three_pt_made']}-{totals['three_pt_attempted']}",
                'free_throws': f"{totals['ft_made']}-{totals['ft_attempted']}"
            }
        }
    
    def _calculate_clutch_rating(self, aggregate_stats: Dict, total_minutes: float) -> Dict[str, Any]:
        """
        Calculate overall clutch performance rating.
        """
        if not aggregate_stats:
            return {'rating': 'N/A', 'score': 0, 'breakdown': {}}
        
        score_components = []
        
        # Shooting efficiency (40% weight)
        fg_pct = aggregate_stats.get('field_goal_percentage', 0)
        ts_pct = aggregate_stats.get('true_shooting_percentage', 0)
        shooting_score = min(100, (fg_pct + ts_pct) / 2)
        score_components.append(('shooting_efficiency', shooting_score, 0.4))
        
        # Clutch scoring (25% weight)
        points_per_min = aggregate_stats.get('points_per_clutch_minute', 0)
        scoring_score = min(100, points_per_min * 20)  # Scale: 5+ points/min = 100
        score_components.append(('clutch_scoring', scoring_score, 0.25))
        
        # Impact metrics (20% weight)
        plus_minus = aggregate_stats.get('plus_minus', 0)
        assists = aggregate_stats.get('assists', 0)
        rebounds = aggregate_stats.get('rebounds', 0)
        
        # Normalize plus_minus (assuming range of -20 to +20)
        plus_minus_score = max(0, min(100, ((plus_minus + 20) / 40) * 100))
        impact_score = (plus_minus_score + min(100, assists * 5) + min(100, rebounds * 2.5)) / 3
        score_components.append(('impact_metrics', impact_score, 0.2))
        
        # Clutch opportunity (15% weight)
        minutes_score = min(100, (total_minutes / 20) * 100)  # 20+ clutch minutes = 100
        score_components.append(('clutch_opportunity', minutes_score, 0.15))
        
        # Calculate weighted total
        total_score = sum(score * weight for _, score, weight in score_components)
        
        # Determine rating
        if total_score >= 90:
            rating = 'Elite'
        elif total_score >= 80:
            rating = 'Excellent'
        elif total_score >= 70:
            rating = 'Good'
        elif total_score >= 60:
            rating = 'Average'
        elif total_score >= 50:
            rating = 'Below Average'
        else:
            rating = 'Poor'
        
        return {
            'rating': rating,
            'score': round(total_score, 1),
            'breakdown': {
                component: round(score, 1) for component, score, _ in score_components
            },
            'grade': self._get_letter_grade(total_score)
        }
    
    def _get_letter_grade(self, score: float) -> str:
        """Convert numerical score to letter grade."""
        if score >= 95:
            return 'A+'
        elif score >= 90:
            return 'A'
        elif score >= 85:
            return 'A-'
        elif score >= 80:
            return 'B+'
        elif score >= 75:
            return 'B'
        elif score >= 70:
            return 'B-'
        elif score >= 65:
            return 'C+'
        elif score >= 60:
            return 'C'
        elif score >= 55:
            return 'C-'
        elif score >= 50:
            return 'D+'
        elif score >= 45:
            return 'D'
        else:
            return 'F'