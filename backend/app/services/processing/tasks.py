"""Async tasks for various operations."""
import logging
from typing import Dict, Any, List, Optional
from celery import current_task
from app.services.processing.base_tasks import ResilientTask
from app.services.processing.cache_tasks import invalidate_cache_pattern
from app.core.database import get_database

logger = logging.getLogger(__name__)


class DataProcessingTask(ResilientTask):
    """Base task for data processing operations."""
    
    async def process_batch(self, items: List[Any], process_func) -> Dict[str, Any]:
        """Process a batch of items with progress tracking."""
        total_items = len(items)
        processed = 0
        errors = []
        
        self.set_total_steps(total_items)
        
        for i, item in enumerate(items):
            try:
                await process_func(item)
                processed += 1
                
                # Update progress
                progress = int((processed / total_items) * 100)
                current_task.update_state(
                    state="PROGRESS",
                    meta={
                        "current": processed,
                        "total": total_items,
                        "progress": progress,
                        "message": f"Processed {processed}/{total_items} items"
                    }
                )
                
            except Exception as e:
                errors.append({
                    "item": str(item),
                    "error": str(e)
                })
                logger.error(f"Failed to process item {item}: {e}")
        
        return {
            "total": total_items,
            "processed": processed,
            "errors": len(errors),
            "error_details": errors
        }


class PlayerStatsCalculationTask(DataProcessingTask):
    """Task for calculating player statistics."""
    
    name = "player_stats_calculation"
    
    async def run(self, season: str, force_recalc: bool = False) -> Dict[str, Any]:
        """Calculate player statistics for a given season."""
        self.update_progress(0, "Starting player stats calculation")
        
        # Import here to avoid circular imports
        from app.services.player_service import PlayerService
        from app.services.stats_service import StatsService
        from app.models.database import Player, Game
        
        # Get database session
        async with get_database() as db:
            try:
                # Get players who played in this season
                self.update_progress(10, "Fetching players")
                
                if force_recalc:
                    # Clear existing stats for this season
                    await invalidate_cache_pattern(f"player_stats:{season}:*")
                
                # Get player data
                player_service = PlayerService(db)
                stats_service = StatsService(db)
                
                # Get games for the season
                games = await player_service.get_season_games(season)
                
                self.update_progress(30, f"Processing {len(games)} games")
                
                # Calculate stats for each player
                result = await self.process_batch(
                    games,
                    lambda game: self._calculate_player_game_stats(
                        game, player_service, stats_service, season
                    )
                )
                
                self.update_progress(90, "Finalizing calculations")
                
                # Update cache timestamps
                await self._update_cache_timestamps(season)
                
                self.update_progress(100, "Player stats calculation completed")
                
                logger.info(f"Player stats calculation completed for season {season}")
                return result
                
            except Exception as e:
                logger.error(f"Player stats calculation failed: {e}")
                raise
        
    async def _calculate_player_game_stats(
        self, 
        game: Dict[str, Any], 
        player_service, 
        stats_service, 
        season: str
    ) -> None:
        """Calculate stats for a specific game."""
        # This would contain the actual calculation logic
        # For now, just simulate the work
        await stats_service.calculate_game_stats(game["id"])
        
    async def _update_cache_timestamps(self, season: str) -> None:
        """Update cache timestamps for season."""
        from app.core.redis import redis_client
        
        await redis_client.set(
            f"player_stats:last_updated:{season}",
            {"timestamp": "now"},
            ttl=86400  # 24 hours
        )


class TeamPerformanceCalculationTask(DataProcessingTask):
    """Task for calculating team performance metrics."""
    
    name = "team_performance_calculation"
    
    async def run(self, season: str, team_id: Optional[str] = None) -> Dict[str, Any]:
        """Calculate team performance for a given season."""
        self.update_progress(0, "Starting team performance calculation")
        
        from app.services.team_service import TeamService
        from app.services.stats_service import StatsService
        from app.core.redis import redis_client
        
        async with get_database() as db:
            try:
                team_service = TeamService(db)
                stats_service = StatsService(db)
                
                if team_id:
                    # Calculate for specific team
                    teams = [await team_service.get_team(team_id)]
                    self.update_progress(10, f"Calculating for team {team_id}")
                else:
                    # Calculate for all teams
                    teams = await team_service.get_all_teams()
                    self.update_progress(10, f"Calculating for {len(teams)} teams")
                
                result = await self.process_batch(
                    teams,
                    lambda team: self._calculate_team_performance(
                        team, stats_service, season
                    )
                )
                
                # Clear related caches
                await invalidate_cache_pattern(f"team_performance:{season}:*")
                
                self.update_progress(90, "Updating cache timestamps")
                
                # Update cache timestamps
                await redis_client.set(
                    f"team_performance:last_updated:{season}",
                    {"timestamp": "now"},
                    ttl=86400
                )
                
                self.update_progress(100, "Team performance calculation completed")
                return result
                
            except Exception as e:
                logger.error(f"Team performance calculation failed: {e}")
                raise
    
    async def _calculate_team_performance(
        self, 
        team: Dict[str, Any], 
        stats_service, 
        season: str
    ) -> None:
        """Calculate performance metrics for a team."""
        await stats_service.calculate_team_performance(team["id"], season)


class FantasyOptimizationTask(DataProcessingTask):
    """Task for fantasy sports optimization."""
    
    name = "fantasy_optimization"
    
    async def run(self, league_id: str, week: int) -> Dict[str, Any]:
        """Generate fantasy optimization recommendations."""
        self.update_progress(0, "Starting fantasy optimization")
        
        from app.services.fantasy_service import FantasyService
        from app.core.redis import redis_client
        
        async with get_database() as db:
            try:
                fantasy_service = FantasyService(db)
                
                # Get league data
                self.update_progress(20, "Fetching league data")
                league = await fantasy_service.get_league(league_id)
                
                # Get available players for the week
                self.update_progress(40, "Fetching available players")
                available_players = await fantasy_service.get_available_players(week)
                
                # Generate optimization recommendations
                self.update_progress(60, "Generating recommendations")
                recommendations = await fantasy_service.generate_optimization(
                    league, available_players, week
                )
                
                # Cache the results
                self.update_progress(80, "Caching results")
                await redis_client.set(
                    f"fantasy_optimization:{league_id}:{week}",
                    recommendations,
                    ttl=3600  # 1 hour
                )
                
                self.update_progress(100, "Fantasy optimization completed")
                return {
                    "league_id": league_id,
                    "week": week,
                    "recommendations": recommendations,
                    "timestamp": "now"
                }
                
            except Exception as e:
                logger.error(f"Fantasy optimization failed: {e}")
                raise


class DataRefreshTask(DataProcessingTask):
    """Task for refreshing external data sources."""
    
    name = "data_refresh"
    
    async def run(self, data_sources: List[str]) -> Dict[str, Any]:
        """Refresh data from external sources."""
        self.update_progress(0, "Starting data refresh")
        
        from app.data_pipeline.fetchers import get_data_fetcher
        
        results = []
        total_sources = len(data_sources)
        
        for i, source in enumerate(data_sources):
            try:
                self.update_progress(
                    int((i / total_sources) * 80),
                    f"Refreshing data from {source}"
                )
                
                fetcher = get_data_fetcher(source)
                result = await fetcher.refresh_all()
                
                results.append({
                    "source": source,
                    "status": "success",
                    "records_updated": result.get("records_updated", 0),
                    "error": None
                })
                
            except Exception as e:
                logger.error(f"Data refresh failed for {source}: {e}")
                results.append({
                    "source": source,
                    "status": "error",
                    "records_updated": 0,
                    "error": str(e)
                })
        
        self.update_progress(100, "Data refresh completed")
        return {
            "total_sources": total_sources,
            "results": results,
            "success_count": len([r for r in results if r["status"] == "success"]),
            "error_count": len([r for r in results if r["status"] == "error"])
        }


# Task instances for Celery
player_stats_task = PlayerStatsCalculationTask()
team_performance_task = TeamPerformanceCalculationTask()
fantasy_optimization_task = FantasyOptimizationTask()
data_refresh_task = DataRefreshTask()