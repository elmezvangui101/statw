"""
WNBA Data Pipeline Scheduler
Automated scheduler with APScheduler for WNBA data pipeline operations.

Features:
- Timezone-aware scheduling for Eastern Time
- Multiple job stores for reliability
- Comprehensive error handling and recovery
- Job monitoring and alerting
- Environment-based configuration
- Metrics collection and logging
- Health checks and timeout handling
"""

import os
import logging
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from functools import wraps
import traceback
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.base import ConflictingIdError
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.job import Job
from apscheduler.executors.pool import ThreadPoolExecutor
from pytz import timezone
import redis
from sqlalchemy.orm import Session

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
EASTERN_TZ = timezone('US/Eastern')
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
DEFAULT_JOB_TIMEOUT = 300  # 5 minutes
MAX_RETRIES = 3
RETRY_DELAY = 60  # 1 minute

# Job configuration from environment variables
JOB_CONFIG = {
    'daily_update_hour': int(os.getenv('DAILY_UPDATE_HOUR', '2')),
    'daily_update_minute': int(os.getenv('DAILY_UPDATE_MINUTE', '0')),
    'weekly_update_day': int(os.getenv('WEEKLY_UPDATE_DAY', '6')),  # Sunday
    'weekly_update_hour': int(os.getenv('WEEKLY_UPDATE_HOUR', '3')),
    'live_update_interval': int(os.getenv('LIVE_UPDATE_INTERVAL', '10')),  # minutes
    'annual_update_month': int(os.getenv('ANNUAL_UPDATE_MONTH', '11')),
    'annual_update_day': int(os.getenv('ANNUAL_UPDATE_DAY', '1')),
    'annual_update_hour': int(os.getenv('ANNUAL_UPDATE_HOUR', '1')),
}


class JobMetrics:
    """Track job execution metrics and performance."""
    
    def __init__(self):
        self.metrics = {}
        self.lock = asyncio.Lock()
    
    async def record_execution(self, job_name: str, success: bool, 
                             execution_time: float, error: Optional[str] = None):
        """Record job execution metrics."""
        async with self.lock:
            if job_name not in self.metrics:
                self.metrics[job_name] = {
                    'total_runs': 0,
                    'successes': 0,
                    'failures': 0,
                    'total_execution_time': 0.0,
                    'last_success': None,
                    'last_failure': None,
                    'last_error': None
                }
            
            metrics = self.metrics[job_name]
            metrics['total_runs'] += 1
            metrics['total_execution_time'] += execution_time
            
            if success:
                metrics['successes'] += 1
                metrics['last_success'] = datetime.now().isoformat()
            else:
                metrics['failures'] += 1
                metrics['last_failure'] = datetime.now().isoformat()
                metrics['last_error'] = error
    
    async def get_metrics(self, job_name: str) -> Dict[str, Any]:
        """Get metrics for a specific job."""
        async with self.lock:
            if job_name not in self.metrics:
                return {}
            
            metrics = self.metrics[job_name].copy()
            avg_execution_time = (
                metrics['total_execution_time'] / metrics['total_runs']
                if metrics['total_runs'] > 0 else 0
            )
            metrics['average_execution_time'] = avg_execution_time
            metrics['success_rate'] = (
                metrics['successes'] / metrics['total_runs']
                if metrics['total_runs'] > 0 else 0
            )
            return metrics


class JobStateManager:
    """Manage job state persistence and deduplication."""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.lock = asyncio.Lock()
    
    async def set_job_state(self, job_name: str, state: Dict[str, Any]):
        """Set job state in Redis."""
        state_key = f"job_state:{job_name}"
        await self.redis.setex(state_key, 3600, json.dumps(state))
    
    async def get_job_state(self, job_name: str) -> Optional[Dict[str, Any]]:
        """Get job state from Redis."""
        state_key = f"job_state:{job_name}"
        state_data = await self.redis.get(state_key)
        return json.loads(state_data) if state_data else None
    
    async def acquire_job_lock(self, job_name: str, timeout: int = 300) -> bool:
        """Acquire lock to prevent concurrent job execution."""
        lock_key = f"job_lock:{job_name}"
        acquired = await self.redis.set(lock_key, "1", nx=True, ex=timeout)
        return acquired is not None
    
    async def release_job_lock(self, job_name: str):
        """Release job lock."""
        lock_key = f"job_lock:{job_name}"
        await self.redis.delete(lock_key)


def job_timeout_handler(timeout_seconds: int = DEFAULT_JOB_TIMEOUT):
    """Decorator to handle job timeouts."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                # Create task with timeout
                task = asyncio.create_task(func(*args, **kwargs))
                result = await asyncio.wait_for(task, timeout=timeout_seconds)
                return result
            except asyncio.TimeoutError:
                error_msg = f"Job {func.__name__} timed out after {timeout_seconds} seconds"
                logger.error(error_msg)
                raise Exception(error_msg)
            except Exception as e:
                logger.error(f"Job {func.__name__} failed: {str(e)}")
                raise
        return wrapper
    return decorator


def job_retry_handler(max_retries: int = MAX_RETRIES, retry_delay: int = RETRY_DELAY):
    """Decorator to handle job retries."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries + 1):
                try:
                    result = await func(*args, **kwargs)
                    if attempt > 0:
                        logger.info(f"Job {func.__name__} succeeded on attempt {attempt + 1}")
                    return result
                except Exception as e:
                    last_error = e
                    if attempt < max_retries:
                        logger.warning(
                            f"Job {func.__name__} failed on attempt {attempt + 1}, "
                            f"retrying in {retry_delay} seconds: {str(e)}"
                        )
                        await asyncio.sleep(retry_delay)
                    else:
                        logger.error(
                            f"Job {func.__name__} failed after {max_retries + 1} attempts: {str(e)}"
                        )
            raise last_error
        return wrapper
    return decorator


def job_metrics_and_logging(metrics: JobMetrics):
    """Decorator to track job metrics and add logging."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            job_name = func.__name__
            start_time = datetime.now()
            
            try:
                logger.info(f"Starting job: {job_name}")
                result = await func(*args, **kwargs)
                
                execution_time = (datetime.now() - start_time).total_seconds()
                await metrics.record_execution(job_name, True, execution_time)
                
                logger.info(f"Job {job_name} completed successfully in {execution_time:.2f}s")
                return result
                
            except Exception as e:
                execution_time = (datetime.now() - start_time).total_seconds()
                error_msg = str(e)
                await metrics.record_execution(job_name, False, execution_time, error_msg)
                
                logger.error(f"Job {job_name} failed: {error_msg}")
                logger.debug(f"Job {job_name} traceback: {traceback.format_exc()}")
                
                raise
        return wrapper
    return decorator


class WNBAScheduler:
    """Main scheduler class for WNBA data pipeline operations."""
    
    def __init__(self, db_session_factory: Optional[Callable] = None):
        """Initialize the scheduler with configuration."""
        # Initialize Redis for job state and locking
        try:
            self.redis_client = redis.from_url(REDIS_URL)
            # Test connection
            self.redis_client.ping()
            logger.info("Connected to Redis successfully")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Some features will be limited.")
            self.redis_client = None
        
        # Initialize components
        self.metrics = JobMetrics()
        self.state_manager = JobStateManager(self.redis_client) if self.redis_client else None
        
        # Initialize APScheduler
        self.scheduler = AsyncIOScheduler(
            timezone=EASTERN_TZ,
            jobstores={
                'default': {
                    'type': 'redis',
                    'host': os.getenv('REDIS_HOST', 'localhost'),
                    'port': int(os.getenv('REDIS_PORT', '6379')),
                    'db': 0,
                }
            },
            executors={
                'default': ThreadPoolExecutor(max_workers=20),
            },
            job_defaults={
                'coalesce': False,
                'max_instances': 1,
                'misfire_grace_time': 300,  # 5 minutes
            }
        )
        
        self.db_session_factory = db_session_factory
        self.is_running = False
        
        # Job functions
        self.job_functions = {
            'daily_updates': self._execute_daily_updates,
            'live_updates': self._execute_live_updates,
            'weekly_aggregates': self._execute_weekly_aggregates,
            'annual_ingestion': self._execute_annual_ingestion,
        }
    
    async def _get_db_session(self) -> Optional[Session]:
        """Get database session if available."""
        if self.db_session_factory:
            return self.db_session_factory()
        return None
    
    async def _job_wrapper(self, job_function: Callable, job_name: str):
        """Wrapper to handle job execution with state management."""
        # Check if job is already running
        if self.state_manager and not await self.state_manager.acquire_job_lock(job_name):
            logger.warning(f"Job {job_name} is already running, skipping this execution")
            return
        
        try:
            # Check job state for deduplication
            if self.state_manager:
                job_state = await self.state_manager.get_job_state(job_name)
                if job_state and job_state.get('status') == 'running':
                    logger.info(f"Job {job_name} is already in progress, skipping")
                    return
            
            # Set job state to running
            if self.state_manager:
                await self.state_manager.set_job_state(job_name, {
                    'status': 'running',
                    'started_at': datetime.now().isoformat()
                })
            
            # Execute the job
            await job_function()
            
            # Set job state to completed
            if self.state_manager:
                await self.state_manager.set_job_state(job_name, {
                    'status': 'completed',
                    'completed_at': datetime.now().isoformat()
                })
                
        except Exception as e:
            logger.error(f"Job {job_name} failed: {str(e)}")
            
            # Set job state to failed
            if self.state_manager:
                await self.state_manager.set_job_state(job_name, {
                    'status': 'failed',
                    'error': str(e),
                    'failed_at': datetime.now().isoformat()
                })
            
            raise
        finally:
            # Release job lock
            if self.state_manager:
                await self.state_manager.release_job_lock(job_name)
    
    @job_timeout_handler()
    @job_retry_handler()
    @job_metrics_and_logging(lambda: scheduler_instance.metrics)
    async def _execute_daily_updates(self):
        """Execute daily updates - Update previous day's games."""
        logger.info("Starting daily updates job")
        
        try:
            db_session = await self._get_db_session()
            
            # Import data pipeline functions
            from app.data_pipeline.game_data_updater import GameDataUpdater
            
            updater = GameDataUpdater(db_session)
            
            # Update previous day's games
            yesterday = datetime.now(EASTERN_TZ) - timedelta(days=1)
            await updater.update_games_for_date(yesterday.date())
            
            logger.info(f"Daily updates completed for {yesterday.date()}")
            
        except Exception as e:
            logger.error(f"Daily updates failed: {str(e)}")
            raise
    
    @job_timeout_handler(180)  # 3 minutes timeout for live updates
    @job_metrics_and_logging(lambda: scheduler_instance.metrics)
    async def _execute_live_updates(self):
        """Execute live updates - Update current games."""
        logger.info("Starting live updates job")
        
        try:
            db_session = await self._get_db_session()
            
            from app.data_pipeline.game_data_updater import GameDataUpdater
            
            updater = GameDataUpdater(db_session)
            
            # Check if we're in season and update live games
            today = datetime.now(EASTERN_TZ).date()
            await updater.update_live_games(today)
            
            logger.info("Live updates completed")
            
        except Exception as e:
            logger.error(f"Live updates failed: {str(e)}")
            raise
    
    @job_timeout_handler()
    @job_metrics_and_logging(lambda: scheduler_instance.metrics)
    async def _execute_weekly_aggregates(self):
        """Execute weekly aggregates - Recalculate season aggregates."""
        logger.info("Starting weekly aggregates job")
        
        try:
            db_session = await self._get_db_session()
            
            from app.data_pipeline.stats_aggregator import StatsAggregator
            
            aggregator = StatsAggregator(db_session)
            
            # Recalculate season aggregates
            current_season = datetime.now(EASTERN_TZ).year
            await aggregator.recalculate_season_aggregates(current_season)
            
            logger.info("Weekly aggregates completed")
            
        except Exception as e:
            logger.error(f"Weekly aggregates failed: {str(e)}")
            raise
    
    @job_timeout_handler(1800)  # 30 minutes timeout for annual ingestion
    @job_metrics_and_logging(lambda: scheduler_instance.metrics)
    async def _execute_annual_ingestion(self):
        """Execute annual ingestion - Full historical season data."""
        logger.info("Starting annual ingestion job")
        
        try:
            db_session = await self._get_db_session()
            
            from app.data_pipeline.data_ingestion import DataIngestion
            
            ingestion = DataIngestion(db_session)
            
            # Perform full historical season data ingestion
            current_season = datetime.now(EASTERN_TZ).year
            await ingestion.ingest_full_season(current_season)
            
            logger.info("Annual ingestion completed")
            
        except Exception as e:
            logger.error(f"Annual ingestion failed: {str(e)}")
            raise
    
    def schedule_daily_updates(self):
        """Schedule daily job at 2am ET: Update previous day's games."""
        try:
            self.scheduler.add_job(
                func=self._job_wrapper,
                trigger=CronTrigger(
                    hour=JOB_CONFIG['daily_update_hour'],
                    minute=JOB_CONFIG['daily_update_minute'],
                    timezone=EASTERN_TZ
                ),
                args=[self._execute_daily_updates, 'daily_updates'],
                id='daily_updates',
                name='Daily Game Updates',
                replace_existing=True,
                max_instances=1,
                coalesce=False
            )
            logger.info("Daily updates job scheduled for 2:00 AM ET")
        except Exception as e:
            logger.error(f"Failed to schedule daily updates: {e}")
    
    def schedule_live_updates(self):
        """Schedule in-season job every 10 minutes during game times."""
        try:
            self.scheduler.add_job(
                func=self._job_wrapper,
                trigger=IntervalTrigger(
                    minutes=JOB_CONFIG['live_update_interval'],
                    timezone=EASTERN_TZ
                ),
                args=[self._execute_live_updates, 'live_updates'],
                id='live_updates',
                name='Live Game Updates',
                replace_existing=True,
                max_instances=1,
                coalesce=True
            )
            logger.info(f"Live updates job scheduled every {JOB_CONFIG['live_update_interval']} minutes")
        except Exception as e:
            logger.error(f"Failed to schedule live updates: {e}")
    
    def schedule_weekly_aggregates(self):
        """Schedule weekly job Sunday 3am ET: Recalculate season aggregates."""
        try:
            self.scheduler.add_job(
                func=self._job_wrapper,
                trigger=CronTrigger(
                    day_of_week=JOB_CONFIG['weekly_update_day'],
                    hour=JOB_CONFIG['weekly_update_hour'],
                    timezone=EASTERN_TZ
                ),
                args=[self._execute_weekly_aggregates, 'weekly_aggregates'],
                id='weekly_aggregates',
                name='Weekly Aggregates',
                replace_existing=True,
                max_instances=1,
                coalesce=False
            )
            logger.info("Weekly aggregates job scheduled for Sunday 3:00 AM ET")
        except Exception as e:
            logger.error(f"Failed to schedule weekly aggregates: {e}")
    
    def schedule_annual_ingestion(self):
        """Schedule annual job Nov 1: Full historical season data."""
        try:
            self.scheduler.add_job(
                func=self._job_wrapper,
                trigger=CronTrigger(
                    month=JOB_CONFIG['annual_update_month'],
                    day=JOB_CONFIG['annual_update_day'],
                    hour=JOB_CONFIG['annual_update_hour'],
                    timezone=EASTERN_TZ
                ),
                args=[self._execute_annual_ingestion, 'annual_ingestion'],
                id='annual_ingestion',
                name='Annual Data Ingestion',
                replace_existing=True,
                max_instances=1,
                coalesce=False
            )
            logger.info("Annual ingestion job scheduled for November 1st, 1:00 AM ET")
        except Exception as e:
            logger.error(f"Failed to schedule annual ingestion: {e}")
    
    def start_scheduler(self):
        """Start all scheduled jobs."""
        try:
            if self.is_running:
                logger.warning("Scheduler is already running")
                return
            
            # Start the scheduler
            self.scheduler.start()
            self.is_running = True
            
            # Schedule all jobs
            self.schedule_daily_updates()
            self.schedule_live_updates()
            self.schedule_weekly_aggregates()
            self.schedule_annual_ingestion()
            
            logger.info("WNBA Scheduler started successfully")
            logger.info("Scheduled jobs:")
            for job in self.scheduler.get_jobs():
                logger.info(f"  - {job.name} ({job.id})")
                
        except Exception as e:
            logger.error(f"Failed to start scheduler: {e}")
            raise
    
    def stop_scheduler(self):
        """Gracefully stop all jobs."""
        try:
            if not self.is_running:
                logger.warning("Scheduler is not running")
                return
            
            # Shutdown scheduler
            self.scheduler.shutdown(wait=True)
            self.is_running = False
            
            logger.info("WNBA Scheduler stopped successfully")
            
        except Exception as e:
            logger.error(f"Failed to stop scheduler: {e}")
            raise
    
    def get_job_status(self) -> Dict[str, Any]:
        """Check health of all scheduled jobs."""
        try:
            jobs = self.scheduler.get_jobs()
            job_status = {
                'scheduler_running': self.is_running,
                'total_jobs': len(jobs),
                'jobs': {}
            }
            
            for job in jobs:
                job_id = job.id
                job_info = {
                    'name': job.name,
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger),
                    'max_instances': job.max_instances,
                    'misfire_grace_time': job.misfire_grace_time
                }
                
                # Get job state if available
                if self.state_manager:
                    state = asyncio.run(self.state_manager.get_job_state(job_id))
                    if state:
                        job_info['state'] = state
                
                # Get metrics if available
                metrics = asyncio.run(self.metrics.get_metrics(job_id))
                if metrics:
                    job_info['metrics'] = metrics
                
                job_status['jobs'][job_id] = job_info
            
            return job_status
            
        except Exception as e:
            logger.error(f"Failed to get job status: {e}")
            return {'error': str(e), 'scheduler_running': self.is_running}
    
    def trigger_manual_job(self, job_name: str) -> Dict[str, Any]:
        """Manually trigger any scheduled job."""
        try:
            if job_name not in self.job_functions:
                return {
                    'success': False,
                    'error': f'Job {job_name} not found',
                    'available_jobs': list(self.job_functions.keys())
                }
            
            # Check if job already exists in scheduler
            job = self.scheduler.get_job(job_name)
            if not job:
                return {
                    'success': False,
                    'error': f'Job {job_name} is not scheduled'
                }
            
            # Run job directly
            asyncio.run(self._job_wrapper(self.job_functions[job_name], job_name))
            
            return {
                'success': True,
                'message': f'Job {job_name} triggered successfully',
                'triggered_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to trigger job {job_name}: {e}")
            return {
                'success': False,
                'error': str(e),
                'triggered_at': datetime.now().isoformat()
            }
    
    def reschedule_job(self, job_name: str, **trigger_kwargs) -> Dict[str, Any]:
        """Reschedule a job with new trigger parameters."""
        try:
            if not self.scheduler.get_job(job_name):
                return {'success': False, 'error': f'Job {job_name} not found'}
            
            # Remove existing job
            self.scheduler.remove_job(job_name)
            
            # Add job with new trigger
            if job_name == 'daily_updates':
                self.schedule_daily_updates()
            elif job_name == 'live_updates':
                self.schedule_live_updates()
            elif job_name == 'weekly_aggregates':
                self.schedule_weekly_aggregates()
            elif job_name == 'annual_ingestion':
                self.schedule_annual_ingestion()
            
            return {
                'success': True,
                'message': f'Job {job_name} rescheduled successfully'
            }
            
        except Exception as e:
            logger.error(f"Failed to reschedule job {job_name}: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_scheduler_health(self) -> Dict[str, Any]:
        """Get overall scheduler health information."""
        try:
            jobs = self.scheduler.get_jobs()
            
            health = {
                'status': 'healthy',
                'scheduler_running': self.is_running,
                'timestamp': datetime.now().isoformat(),
                'jobs': {
                    'total': len(jobs),
                    'scheduled': 0,
                    'running': 0,
                    'failed': 0
                },
                'issues': []
            }
            
            # Analyze job health
            for job in jobs:
                health['jobs']['scheduled'] += 1
                
                # Check if job has next run time
                if not job.next_run_time:
                    health['issues'].append(f"Job {job.name} has no next run time")
                
                # Check if next run is too far in the future
                if job.next_run_time and job.next_run_time > datetime.now(EASTERN_TZ) + timedelta(days=7):
                    health['issues'].append(f"Job {job.name} next run is too far in the future")
                
                # Check job state
                if self.state_manager:
                    state = asyncio.run(self.state_manager.get_job_state(job.id))
                    if state and state.get('status') == 'failed':
                        health['jobs']['failed'] += 1
                        health['issues'].append(f"Job {job.name} is in failed state")
            
            # Overall health assessment
            if not self.is_running:
                health['status'] = 'unhealthy'
                health['issues'].append('Scheduler is not running')
            
            if health['jobs']['failed'] > 0:
                health['status'] = 'degraded'
            
            return health
            
        except Exception as e:
            logger.error(f"Failed to get scheduler health: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }


# Global scheduler instance
scheduler_instance = None


def get_scheduler(db_session_factory: Optional[Callable] = None) -> WNBAScheduler:
    """Get or create the global scheduler instance."""
    global scheduler_instance
    if scheduler_instance is None:
        scheduler_instance = WNBAScheduler(db_session_factory)
    return scheduler_instance


def start_scheduler(db_session_factory: Optional[Callable] = None) -> WNBAScheduler:
    """Start the global scheduler instance."""
    global scheduler_instance
    scheduler = get_scheduler(db_session_factory)
    scheduler.start_scheduler()
    return scheduler


def stop_global_scheduler():
    """Stop the global scheduler instance."""
    global scheduler_instance
    if scheduler_instance:
        scheduler_instance.stop_scheduler()
        scheduler_instance = None


# Health check endpoint function
def get_scheduler_health_check():
    """Health check endpoint for the scheduler system."""
    global scheduler_instance
    if not scheduler_instance:
        return {
            'status': 'unhealthy',
            'error': 'Scheduler not initialized',
            'timestamp': datetime.now().isoformat()
        }
    
    return scheduler_instance.get_scheduler_health()


if __name__ == "__main__":
    # Example usage
    import sys
    
    def create_db_session():
        """Example database session factory."""
        # This would be replaced with actual session factory
        return None
    
    try:
        # Initialize and start scheduler
        scheduler = start_scheduler(create_db_session)
        
        print("WNBA Data Pipeline Scheduler Started")
        print("Available commands:")
        print("  status - Show job status")
        print("  health - Show scheduler health")
        print("  trigger <job_name> - Trigger manual job")
        print("  reschedule <job_name> - Reschedule job")
        print("  quit - Exit")
        
        while True:
            try:
                command = input("\nEnter command: ").strip().lower()
                
                if command == "quit":
                    break
                elif command == "status":
                    status = scheduler.get_job_status()
                    print(json.dumps(status, indent=2))
                elif command == "health":
                    health = scheduler.get_scheduler_health()
                    print(json.dumps(health, indent=2))
                elif command.startswith("trigger "):
                    job_name = command.split(" ", 1)[1]
                    result = scheduler.trigger_manual_job(job_name)
                    print(json.dumps(result, indent=2))
                elif command.startswith("reschedule "):
                    job_name = command.split(" ", 1)[1]
                    result = scheduler.reschedule_job(job_name)
                    print(json.dumps(result, indent=2))
                else:
                    print("Unknown command")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error: {e}")
        
        # Stop scheduler
        stop_global_scheduler()
        print("Scheduler stopped")
        
    except Exception as e:
        print(f"Failed to start scheduler: {e}")
        sys.exit(1)