"""
Comprehensive Test Suite for WNBA Data Pipeline Scheduler

This test suite provides thorough coverage of the scheduler system including:
- APScheduler integration and mocking
- Job execution and scheduling
- Error handling and recovery
- Timezone-aware operations
- State management and persistence
- Metrics collection
- Manual job triggering
- Performance testing
"""

import os
import sys
import json
import asyncio
import pytest
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from unittest.mock import Mock, patch, MagicMock, AsyncMock, call
from freezegun import freeze_time
import redis
import tempfile

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

# Configure logging for tests
logging.basicConfig(level=logging.INFO)

# Import the scheduler module
from app.data_pipeline.scheduler import (
    WNBAScheduler,
    JobMetrics,
    JobStateManager,
    job_timeout_handler,
    job_retry_handler,
    job_metrics_and_logging,
    scheduler_instance,
    get_scheduler,
    start_scheduler,
    stop_global_scheduler,
    EASTERN_TZ,
    JOB_CONFIG
)

# Global fixtures and constants
pytest_plugins = ('pytest_asyncio',)


class TestJobMetrics:
    """Test JobMetrics class for tracking job execution metrics."""

    @pytest.mark.asyncio
    async def test_record_execution_success(self):
        """Test recording successful job execution."""
        metrics = JobMetrics()
        await metrics.record_execution(
            job_name='test_job',
            success=True,
            execution_time=10.5,
            error=None
        )
        
        result = await metrics.get_metrics('test_job')
        assert result['total_runs'] == 1
        assert result['successes'] == 1
        assert result['failures'] == 0
        assert result['total_execution_time'] == 10.5
        assert result['average_execution_time'] == 10.5
        assert result['success_rate'] == 1.0
        assert result['last_success'] is not None

    @pytest.mark.asyncio
    async def test_record_execution_failure(self):
        """Test recording failed job execution."""
        metrics = JobMetrics()
        await metrics.record_execution(
            job_name='test_job',
            success=False,
            execution_time=15.2,
            error="Connection timeout"
        )
        
        result = await metrics.get_metrics('test_job')
        assert result['total_runs'] == 1
        assert result['successes'] == 0
        assert result['failures'] == 1
        assert result['total_execution_time'] == 15.2
        assert result['last_error'] == "Connection timeout"

    @pytest.mark.asyncio
    async def test_multiple_executions(self):
        """Test metrics aggregation across multiple executions."""
        metrics = JobMetrics()
        
        # Record multiple executions
        await metrics.record_execution('test_job', True, 10.0)
        await metrics.record_execution('test_job', True, 20.0)
        await metrics.record_execution('test_job', False, 5.0, "Error")
        
        result = await metrics.get_metrics('test_job')
        assert result['total_runs'] == 3
        assert result['successes'] == 2
        assert result['failures'] == 1
        assert result['total_execution_time'] == 35.0
        assert result['average_execution_time'] == pytest.approx(11.67, rel=1e-2)
        assert result['success_rate'] == pytest.approx(0.667, rel=1e-2)

    @pytest.mark.asyncio
    async def test_nonexistent_job_metrics(self):
        """Test getting metrics for a job that hasn't run."""
        metrics = JobMetrics()
        result = await metrics.get_metrics('nonexistent_job')
        assert result == {}

    @pytest.mark.asyncio
    async def test_metrics_thread_safety(self):
        """Test thread safety of metrics recording."""
        metrics = JobMetrics()
        
        async def record_many(job_name: str, count: int):
            for i in range(count):
                await metrics.record_execution(
                    job_name,
                    success=(i % 2 == 0),
                    execution_time=float(i),
                    error=None
                )
        
        # Run concurrent metric recordings
        await asyncio.gather(
            record_many('job1', 10),
            record_many('job1', 10),
            record_many('job2', 5)
        )
        
        job1_metrics = await metrics.get_metrics('job1')
        job2_metrics = await metrics.get_metrics('job2')
        
        assert job1_metrics['total_runs'] == 20
        assert job2_metrics['total_runs'] == 5


class TestJobStateManager:
    """Test JobStateManager for state persistence and job locking."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis client."""
        return AsyncMock(spec=redis.Redis)

    @pytest.mark.asyncio
    async def test_set_and_get_job_state(self, mock_redis):
        """Test setting and getting job state."""
        state_manager = JobStateManager(mock_redis)
        
        test_state = {
            'status': 'running',
            'started_at': datetime.now().isoformat()
        }
        
        await state_manager.set_job_state('test_job', test_state)
        mock_redis.setex.assert_called_once()
        
        mock_redis.get.return_value = json.dumps(test_state).encode()
        result = await state_manager.get_job_state('test_job')
        
        assert result == test_state

    @pytest.mark.asyncio
    async def test_get_nonexistent_state(self, mock_redis):
        """Test getting state that doesn't exist."""
        mock_redis.get.return_value = None
        state_manager = JobStateManager(mock_redis)
        
        result = await state_manager.get_job_state('nonexistent_job')
        assert result is None

    @pytest.mark.asyncio
    async def test_acquire_job_lock_success(self, mock_redis):
        """Test successfully acquiring a job lock."""
        mock_redis.set.return_value = "1"  # Lock acquired
        state_manager = JobStateManager(mock_redis)
        
        result = await state_manager.acquire_job_lock('test_job', timeout=300)
        
        assert result is True
        mock_redis.set.assert_called_once_with(
            'job_lock:test_job', '1', nx=True, ex=300
        )

    @pytest.mark.asyncio
    async def test_acquire_job_lock_already_held(self, mock_redis):
        """Test trying to acquire a lock that's already held."""
        mock_redis.set.return_value = None  # Lock not acquired
        state_manager = JobStateManager(mock_redis)
        
        result = await state_manager.acquire_job_lock('test_job', timeout=300)
        
        assert result is False

    @pytest.mark.asyncio
    async def test_release_job_lock(self, mock_redis):
        """Test releasing a job lock."""
        state_manager = JobStateManager(mock_redis)
        
        await state_manager.release_job_lock('test_job')
        
        mock_redis.delete.assert_called_once_with('job_lock:test_job')

    @pytest.mark.asyncio
    async def test_job_state_manager_without_redis(self):
        """Test that state manager gracefully handles Redis unavailability."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis_from_url:
            mock_redis_from_url.side_effect = Exception("Connection failed")
            
            scheduler = WNBAScheduler()
            
            # State manager should be None when Redis is unavailable
            assert scheduler.state_manager is None


class TestJobDecorators:
    """Test job decorator functions."""

    @pytest.mark.asyncio
    async def test_job_timeout_handler_success(self):
        """Test job completes within timeout."""
        @job_timeout_handler(timeout_seconds=5)
        async def quick_job():
            await asyncio.sleep(0.1)
            return "success"
        
        result = await quick_job()
        assert result == "success"

    @pytest.mark.asyncio
    async def test_job_timeout_handler_timeout(self):
        """Test job times out when exceeding timeout."""
        @job_timeout_handler(timeout_seconds=0.1)
        async def slow_job():
            await asyncio.sleep(1.0)
            return "success"
        
        with pytest.raises(Exception, match="timed out"):
            await slow_job()

    @pytest.mark.asyncio
    async def test_job_retry_handler_success_first_attempt(self):
        """Test job succeeds on first attempt."""
        call_count = 0
        
        @job_retry_handler(max_retries=3, retry_delay=0.01)
        async def reliable_job():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = await reliable_job()
        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_job_retry_handler_success_after_retries(self):
        """Test job succeeds after initial failures."""
        call_count = 0
        
        @job_retry_handler(max_retries=3, retry_delay=0.01)
        async def flaky_job():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception(f"Attempt {call_count} failed")
            return "success"
        
        result = await flaky_job()
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_job_retry_handler_max_retries_exceeded(self):
        """Test job fails after max retries."""
        call_count = 0
        
        @job_retry_handler(max_retries=2, retry_delay=0.01)
        async def failing_job():
            nonlocal call_count
            call_count += 1
            raise Exception(f"Attempt {call_count} failed")
        
        with pytest.raises(Exception, match="Attempt 3 failed"):
            await failing_job()
        
        assert call_count == 3  # 3 total attempts (2 retries + 1 initial)

    @pytest.mark.asyncio
    async def test_job_metrics_and_logging(self):
        """Test job metrics and logging decorator."""
        metrics = JobMetrics()
        
        @job_metrics_and_logging(lambda: metrics)
        async def test_job():
            await asyncio.sleep(0.01)
            return "completed"
        
        result = await test_job()
        assert result == "completed"
        
        job_metrics = await metrics.get_metrics('test_job')
        assert job_metrics['total_runs'] == 1
        assert job_metrics['successes'] == 1
        assert job_metrics['last_success'] is not None

    @pytest.mark.asyncio
    async def test_job_metrics_and_logging_failure(self):
        """Test job metrics recording on failure."""
        metrics = JobMetrics()
        
        @job_metrics_and_logging(lambda: metrics)
        async def failing_job():
            await asyncio.sleep(0.01)
            raise Exception("Test error")
        
        with pytest.raises(Exception, match="Test error"):
            await failing_job()
        
        job_metrics = await metrics.get_metrics('failing_job')
        assert job_metrics['total_runs'] == 1
        assert job_metrics['failures'] == 1
        assert job_metrics['last_error'] == "Test error"


class TestWNBAScheduler:
    """Test the main WNBAScheduler class."""

    @pytest.fixture
    def mock_db_session(self):
        """Create a mock database session factory."""
        return Mock(return_value=Mock())

    @pytest.fixture
    def mock_scheduler(self, mock_db_session):
        """Create a scheduler instance with mocked dependencies."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis.return_value.ping.return_value = True
            
            scheduler = WNBAScheduler(db_session_factory=mock_db_session)
            
            # Mock the scheduler
            scheduler.scheduler = Mock()
            scheduler.scheduler.get_jobs.return_value = []
            scheduler.scheduler.add_job = Mock()
            scheduler.scheduler.get_job.return_value = Mock()
            scheduler.scheduler.remove_job = Mock()
            
            return scheduler

    def test_scheduler_initialization(self, mock_db_session):
        """Test scheduler initialization."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis.return_value.ping.return_value = True
            
            scheduler = WNBAScheduler(db_session_factory=mock_db_session)
            
            assert scheduler.db_session_factory == mock_db_session
            assert scheduler.metrics is not None
            assert scheduler.state_manager is not None
            assert not scheduler.is_running
            assert len(scheduler.job_functions) == 4

    def test_scheduler_initialization_without_redis(self, mock_db_session):
        """Test scheduler gracefully handles Redis unavailability."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis.side_effect = Exception("Redis unavailable")
            
            scheduler = WNBAScheduler(db_session_factory=mock_db_session)
            
            assert scheduler.state_manager is None

    @pytest.mark.asyncio
    async def test_get_db_session(self, mock_scheduler):
        """Test database session retrieval."""
        session = await mock_scheduler._get_db_session()
        
        assert session is not None
        assert mock_scheduler.db_session_factory.called

    @pytest.mark.asyncio
    async def test_job_wrapper_with_lock(self, mock_scheduler):
        """Test job wrapper with lock acquisition."""
        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True
        mock_scheduler.redis_client = mock_redis
        mock_scheduler.state_manager = JobStateManager(mock_redis)
        
        mock_job_function = AsyncMock(return_value="success")
        
        with patch.object(mock_scheduler.state_manager, 'acquire_job_lock', return_value=True) as mock_acquire:
            with patch.object(mock_scheduler.state_manager, 'set_job_state') as mock_set_state:
                with patch.object(mock_scheduler.state_manager, 'release_job_lock') as mock_release:
                    await mock_scheduler._job_wrapper(mock_job_function, 'test_job')
                    
                    mock_acquire.assert_called_once_with('test_job')
                    mock_job_function.assert_called_once()
                    mock_set_state.assert_called()
                    mock_release.assert_called_once()

    @pytest.mark.asyncio
    async def test_job_wrapper_lock_already_held(self, mock_scheduler):
        """Test job wrapper when lock is already held."""
        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True
        mock_scheduler.redis_client = mock_redis
        mock_scheduler.state_manager = JobStateManager(mock_redis)
        
        mock_job_function = AsyncMock()
        
        with patch.object(mock_scheduler.state_manager, 'acquire_job_lock', return_value=False):
            await mock_scheduler._job_wrapper(mock_job_function, 'test_job')
            
            # Job function should not be called when lock is held
            mock_job_function.assert_not_called()

    @pytest.mark.asyncio
    async def test_job_wrapper_exception_handling(self, mock_scheduler):
        """Test job wrapper exception handling."""
        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True
        mock_scheduler.redis_client = mock_redis
        mock_scheduler.state_manager = JobStateManager(mock_redis)
        
        mock_job_function = AsyncMock(side_effect=Exception("Test error"))
        
        with patch.object(mock_scheduler.state_manager, 'acquire_job_lock', return_value=True):
            with patch.object(mock_scheduler.state_manager, 'set_job_state') as mock_set_state:
                with patch.object(mock_scheduler.state_manager, 'release_job_lock') as mock_release:
                    with pytest.raises(Exception, match="Test error"):
                        await mock_scheduler._job_wrapper(mock_job_function, 'test_job')
                    
                    # Verify state is set to failed
                    assert mock_set_state.call_count == 2  # running + failed
                    mock_release.assert_called_once()

    @patch('app.data_pipeline.scheduler.GameDataUpdater')
    @pytest.mark.asyncio
    async def test_execute_daily_updates(self, mock_updater_class, mock_scheduler):
        """Test daily updates job execution."""
        mock_db_session = Mock()
        mock_scheduler.db_session_factory = Mock(return_value=mock_db_session)
        
        mock_updater_instance = AsyncMock()
        mock_updater_class.return_value = mock_updater_instance
        
        with freeze_time("2023-10-15 12:00:00"):
            await mock_scheduler._execute_daily_updates()
            
            mock_updater_class.assert_called_once_with(mock_db_session)
            mock_updater_instance.update_games_for_date.assert_called_once()
            
            # Verify the date passed is yesterday
            call_date = mock_updater_instance.update_games_for_date.call_args[0][0]
            assert call_date == datetime.now(EASTERN_TZ).date() - timedelta(days=1)

    @patch('app.data_pipeline.scheduler.GameDataUpdater')
    @pytest.mark.asyncio
    async def test_execute_live_updates(self, mock_updater_class, mock_scheduler):
        """Test live updates job execution."""
        mock_db_session = Mock()
        mock_scheduler.db_session_factory = Mock(return_value=mock_db_session)
        
        mock_updater_instance = AsyncMock()
        mock_updater_class.return_value = mock_updater_instance
        
        await mock_scheduler._execute_live_updates()
        
        mock_updater_class.assert_called_once_with(mock_db_session)
        mock_updater_instance.update_live_games.assert_called_once()

    @patch('app.data_pipeline.scheduler.StatsAggregator')
    @pytest.mark.asyncio
    async def test_execute_weekly_aggregates(self, mock_aggregator_class, mock_scheduler):
        """Test weekly aggregates job execution."""
        mock_db_session = Mock()
        mock_scheduler.db_session_factory = Mock(return_value=mock_db_session)
        
        mock_aggregator_instance = AsyncMock()
        mock_aggregator_class.return_value = mock_aggregator_instance
        
        with freeze_time("2023-10-15 12:00:00"):
            await mock_scheduler._execute_weekly_aggregates()
            
            mock_aggregator_class.assert_called_once_with(mock_db_session)
            mock_aggregator_instance.recalculate_season_aggregates.assert_called_once()
            
            # Verify the current season is used
            current_season = mock_aggregator_instance.recalculate_season_aggregates.call_args[0][0]
            assert current_season == 2023

    @patch('app.data_pipeline.scheduler.DataIngestion')
    @pytest.mark.asyncio
    async def test_execute_annual_ingestion(self, mock_ingestion_class, mock_scheduler):
        """Test annual ingestion job execution."""
        mock_db_session = Mock()
        mock_scheduler.db_session_factory = Mock(return_value=mock_db_session)
        
        mock_ingestion_instance = AsyncMock()
        mock_ingestion_class.return_value = mock_ingestion_instance
        
        with freeze_time("2023-10-15 12:00:00"):
            await mock_scheduler._execute_annual_ingestion()
            
            mock_ingestion_class.assert_called_once_with(mock_db_session)
            mock_ingestion_instance.ingest_full_season.assert_called_once()
            
            # Verify the current season is used
            current_season = mock_ingestion_instance.ingest_full_season.call_args[0][0]
            assert current_season == 2023

    @patch('app.data_pipeline.scheduler.CronTrigger')
    @patch('app.data_pipeline.scheduler.Job')
    def test_schedule_daily_updates(self, mock_job, mock_cron_trigger, mock_scheduler):
        """Test scheduling daily updates job."""
        with freeze_time("2023-10-15 12:00:00"):
            mock_trigger_instance = Mock()
            mock_cron_trigger.return_value = mock_trigger_instance
            
            mock_job_instance = Mock()
            mock_job_instance.id = 'daily_updates'
            mock_job.return_value = mock_job_instance
            
            mock_scheduler.schedule_daily_updates()
            
            mock_scheduler.scheduler.add_job.assert_called_once()
            call_args = mock_scheduler.scheduler.add_job.call_args
            
            assert call_args[1]['func'] == mock_scheduler._job_wrapper
            assert call_args[1]['id'] == 'daily_updates'
            assert call_args[1]['name'] == 'Daily Game Updates'
            assert call_args[1]['replace_existing'] is True
            assert call_args[1]['max_instances'] == 1
            assert call_args[1]['coalesce'] is False

    @patch('app.data_pipeline.scheduler.IntervalTrigger')
    @patch('app.data_pipeline.scheduler.Job')
    def test_schedule_live_updates(self, mock_job, mock_interval_trigger, mock_scheduler):
        """Test scheduling live updates job."""
        mock_trigger_instance = Mock()
        mock_interval_trigger.return_value = mock_trigger_instance
        
        mock_job_instance = Mock()
        mock_job_instance.id = 'live_updates'
        mock_job.return_value = mock_job_instance
        
        mock_scheduler.schedule_live_updates()
        
        mock_scheduler.scheduler.add_job.assert_called_once()
        call_args = mock_scheduler.scheduler.add_job.call_args
        
        assert call_args[1]['id'] == 'live_updates'
        assert call_args[1]['name'] == 'Live Game Updates'
        assert call_args[1]['coalesce'] is True

    @patch('app.data_pipeline.scheduler.CronTrigger')
    @patch('app.data_pipeline.scheduler.Job')
    def test_schedule_weekly_aggregates(self, mock_job, mock_cron_trigger, mock_scheduler):
        """Test scheduling weekly aggregates job."""
        mock_trigger_instance = Mock()
        mock_cron_trigger.return_value = mock_trigger_instance
        
        mock_job_instance = Mock()
        mock_job_instance.id = 'weekly_aggregates'
        mock_job.return_value = mock_job_instance
        
        mock_scheduler.schedule_weekly_aggregates()
        
        mock_scheduler.scheduler.add_job.assert_called_once()
        call_args = mock_scheduler.scheduler.add_job.call_args
        
        assert call_args[1]['id'] == 'weekly_aggregates'
        assert call_args[1]['name'] == 'Weekly Aggregates'

    @patch('app.data_pipeline.scheduler.CronTrigger')
    @patch('app.data_pipeline.scheduler.Job')
    def test_schedule_annual_ingestion(self, mock_job, mock_cron_trigger, mock_scheduler):
        """Test scheduling annual ingestion job."""
        mock_trigger_instance = Mock()
        mock_cron_trigger.return_value = mock_trigger_instance
        
        mock_job_instance = Mock()
        mock_job_instance.id = 'annual_ingestion'
        mock_job.return_value = mock_job_instance
        
        mock_scheduler.schedule_annual_ingestion()
        
        mock_scheduler.scheduler.add_job.assert_called_once()
        call_args = mock_scheduler.scheduler.add_job.call_args
        
        assert call_args[1]['id'] == 'annual_ingestion'
        assert call_args[1]['name'] == 'Annual Data Ingestion'

    def test_start_scheduler(self, mock_scheduler):
        """Test starting the scheduler."""
        mock_scheduler.scheduler.start = Mock()
        mock_scheduler.schedule_daily_updates = Mock()
        mock_scheduler.schedule_live_updates = Mock()
        mock_scheduler.schedule_weekly_aggregates = Mock()
        mock_scheduler.schedule_annual_ingestion = Mock()
        
        mock_scheduler.start_scheduler()
        
        assert mock_scheduler.is_running is True
        mock_scheduler.scheduler.start.assert_called_once()
        mock_scheduler.schedule_daily_updates.assert_called_once()
        mock_scheduler.schedule_live_updates.assert_called_once()
        mock_scheduler.schedule_weekly_aggregates.assert_called_once()
        mock_scheduler.schedule_annual_ingestion.assert_called_once()

    def test_start_scheduler_already_running(self, mock_scheduler):
        """Test starting scheduler when it's already running."""
        mock_scheduler.is_running = True
        mock_scheduler.scheduler.start = Mock()
        
        with patch('app.data_pipeline.scheduler.logger.warning') as mock_warning:
            mock_scheduler.start_scheduler()
            
            mock_warning.assert_called_once()
            mock_scheduler.scheduler.start.assert_not_called()

    def test_stop_scheduler(self, mock_scheduler):
        """Test stopping the scheduler."""
        mock_scheduler.is_running = True
        mock_scheduler.scheduler.shutdown = Mock()
        
        mock_scheduler.stop_scheduler()
        
        assert mock_scheduler.is_running is False
        mock_scheduler.scheduler.shutdown.assert_called_once_with(wait=True)

    def test_stop_scheduler_not_running(self, mock_scheduler):
        """Test stopping scheduler when it's not running."""
        mock_scheduler.is_running = False
        
        with patch('app.data_pipeline.scheduler.logger.warning') as mock_warning:
            mock_scheduler.stop_scheduler()
            
            mock_warning.assert_called_once()

    def test_get_job_status(self, mock_scheduler):
        """Test getting job status."""
        mock_job = Mock()
        mock_job.id = 'test_job'
        mock_job.name = 'Test Job'
        mock_job.next_run_time = datetime.now(EASTERN_TZ)
        mock_job.trigger = 'cron'
        mock_job.max_instances = 1
        mock_job.misfire_grace_time = 300
        
        mock_scheduler.scheduler.get_jobs.return_value = [mock_job]
        
        status = mock_scheduler.get_job_status()
        
        assert status['scheduler_running'] is False
        assert status['total_jobs'] == 1
        assert 'test_job' in status['jobs']

    def test_trigger_manual_job_success(self, mock_scheduler):
        """Test successfully triggering a manual job."""
        mock_job = Mock()
        mock_scheduler.scheduler.get_job.return_value = mock_job
        
        async def mock_job_function():
            return "success"
        
        mock_scheduler.job_functions['test_job'] = mock_job_function
        
        with patch.object(mock_scheduler, '_job_wrapper', new_callable=AsyncMock) as mock_wrapper:
            result = mock_scheduler.trigger_manual_job('test_job')
            
            assert result['success'] is True
            assert result['message'] == 'Job test_job triggered successfully'
            mock_wrapper.assert_called_once_with(mock_job_function, 'test_job')

    def test_trigger_manual_job_not_found(self, mock_scheduler):
        """Test triggering a job that doesn't exist."""
        result = mock_scheduler.trigger_manual_job('nonexistent_job')
        
        assert result['success'] is False
        assert 'not found' in result['error']
        assert 'available_jobs' in result

    def test_trigger_manual_job_not_scheduled(self, mock_scheduler):
        """Test triggering a job that exists but isn't scheduled."""
        mock_scheduler.scheduler.get_job.return_value = None
        
        result = mock_scheduler.trigger_manual_job('daily_updates')
        
        assert result['success'] is False
        assert 'not scheduled' in result['error']

    def test_get_scheduler_health_healthy(self, mock_scheduler):
        """Test getting scheduler health when everything is healthy."""
        mock_job = Mock()
        mock_job.id = 'test_job'
        mock_job.name = 'Test Job'
        mock_job.next_run_time = datetime.now(EASTERN_TZ) + timedelta(hours=1)
        mock_scheduler.scheduler.get_jobs.return_value = [mock_job]
        mock_scheduler.is_running = True
        
        health = mock_scheduler.get_scheduler_health()
        
        assert health['status'] == 'healthy'
        assert health['scheduler_running'] is True
        assert len(health['jobs']) > 0
        assert len(health['issues']) == 0

    def test_get_scheduler_health_unhealthy_no_jobs(self, mock_scheduler):
        """Test scheduler health when no jobs are scheduled."""
        mock_scheduler.scheduler.get_jobs.return_value = []
        mock_scheduler.is_running = False
        
        health = mock_scheduler.get_scheduler_health()
        
        assert health['status'] == 'unhealthy'
        assert not health['scheduler_running']

    def test_get_scheduler_health_failed_jobs(self, mock_scheduler):
        """Test scheduler health with failed jobs."""
        mock_job = Mock()
        mock_job.id = 'test_job'
        mock_job.name = 'Test Job'
        mock_job.next_run_time = datetime.now(EASTERN_TZ) + timedelta(hours=1)
        mock_scheduler.scheduler.get_jobs.return_value = [mock_job]
        mock_scheduler.is_running = True
        
        # Mock failed job state
        with patch.object(mock_scheduler.state_manager, 'get_job_state') as mock_get_state:
            mock_get_state.return_value = {'status': 'failed'}
            
            health = mock_scheduler.get_scheduler_health()
            
            assert health['status'] == 'degraded'
            assert health['jobs']['failed'] > 0
            assert len(health['issues']) > 0


class TestSchedulerIntegration:
    """Integration tests for the scheduler system."""

    @pytest.mark.asyncio
    async def test_full_scheduler_lifecycle(self):
        """Test complete scheduler lifecycle."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            with patch.object(WNBAScheduler, 'scheduler', Mock()):
                mock_db_session = Mock()
                
                scheduler = WNBAScheduler(db_session_factory=Mock(return_value=mock_db_session))
                
                # Start scheduler
                with patch.object(scheduler.scheduler, 'start'):
                    scheduler.start_scheduler()
                    assert scheduler.is_running is True
                
                # Check job status
                scheduler.scheduler.get_jobs.return_value = []
                status = scheduler.get_job_status()
                assert status['scheduler_running'] is True
                
                # Stop scheduler
                with patch.object(scheduler.scheduler, 'shutdown'):
                    scheduler.stop_scheduler()
                    assert scheduler.is_running is False

    @pytest.mark.asyncio
    async def test_manual_job_execution_integration(self):
        """Test manual job execution integration."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            mock_db_session = Mock()
            scheduler = WNBAScheduler(db_session_factory=Mock(return_value=mock_db_session))
            
            # Mock scheduler and job functions
            mock_job = Mock()
            scheduler.scheduler.get_job.return_value = mock_job
            scheduler.scheduler.add_job = Mock()
            
            # Test manual trigger
            mock_job_wrapper = AsyncMock()
            with patch.object(scheduler, '_job_wrapper', mock_job_wrapper):
                result = scheduler.trigger_manual_job('daily_updates')
                
                assert result['success'] is True
                assert result['triggered_at'] is not None

    @pytest.mark.asyncio
    async def test_concurrent_job_execution(self):
        """Test concurrent job execution with locking."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis_instance.set.return_value = None  # Lock is not available
            mock_redis.return_value = mock_redis_instance
            
            mock_db_session = Mock()
            scheduler = WNBAScheduler(db_session_factory=Mock(return_value=mock_db_session))
            
            mock_job_function = AsyncMock()
            
            # Try to run multiple jobs concurrently - only first should succeed
            await asyncio.gather(
                scheduler._job_wrapper(mock_job_function, 'test_job'),
                scheduler._job_wrapper(mock_job_function, 'test_job'),
                scheduler._job_wrapper(mock_job_function, 'test_job')
            )
            
            # Job function should only be called once due to locking
            assert mock_job_function.call_count == 1

    @pytest.mark.asyncio
    async def test_job_timeout_integration(self):
        """Test job timeout in integration scenario."""
        @job_timeout_handler(timeout_seconds=0.1)
        async def slow_job():
            await asyncio.sleep(1.0)
            return "completed"
        
        with pytest.raises(Exception, match="timed out"):
            await slow_job()


class TestSchedulerEdgeCases:
    """Test edge cases and error scenarios."""

    @pytest.mark.asyncio
    async def test_redis_connection_failure_recovery(self):
        """Test scheduler handles Redis connection failure gracefully."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            # Simulate Redis connection failure
            mock_redis.side_effect = Exception("Connection refused")
            
            scheduler = WNBAScheduler(db_session_factory=Mock())
            
            # Scheduler should still work but without state management
            assert scheduler.state_manager is None
            
            # Job wrapper should still execute
            mock_job_function = AsyncMock()
            await scheduler._job_wrapper(mock_job_function, 'test_job')
            mock_job_function.assert_called_once()

    @pytest.mark.asyncio
    async def test_job_state_persistence(self):
        """Test job state is properly persisted."""
        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True
        mock_redis_instance = AsyncMock()
        mock_redis_instance.get.return_value = None
        mock_redis.return_value = mock_redis_instance
        
        state_manager = JobStateManager(mock_redis)
        
        # Set job state
        test_state = {
            'status': 'running',
            'started_at': datetime.now().isoformat(),
            'data': {'key': 'value'}
        }
        
        await state_manager.set_job_state('test_job', test_state)
        
        # Verify Redis call
        mock_redis_instance.setex.assert_called_once()
        
        # Get job state back
        mock_redis_instance.get.return_value = json.dumps(test_state).encode()
        retrieved_state = await state_manager.get_job_state('test_job')
        
        assert retrieved_state == test_state

    @pytest.mark.asyncio
    async def test_timezone_aware_scheduling(self):
        """Test that scheduling uses Eastern Time correctly."""
        with patch('app.data_pipeline.scheduler.CronTrigger') as mock_cron_trigger:
            with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
                mock_redis_instance = AsyncMock()
                mock_redis_instance.ping.return_value = True
                mock_redis.return_value = mock_redis_instance
                
                mock_db_session = Mock()
                scheduler = WNBAScheduler(db_session_factory=mock_db_session)
                
                scheduler.schedule_daily_updates()
                
                # Verify CronTrigger was called with timezone
                mock_cron_trigger.assert_called_once()
                trigger_args = mock_cron_trigger.call_args[1]
                assert 'timezone' in trigger_args
                assert trigger_args['timezone'] == EASTERN_TZ

    def test_job_scheduling_configuration(self):
        """Test job scheduling uses correct configuration."""
        # Verify default configuration values
        assert JOB_CONFIG['daily_update_hour'] == 2
        assert JOB_CONFIG['daily_update_minute'] == 0
        assert JOB_CONFIG['weekly_update_day'] == 6
        assert JOB_CONFIG['live_update_interval'] == 10
        assert JOB_CONFIG['annual_update_month'] == 11
        assert JOB_CONFIG['annual_update_day'] == 1

    def test_scheduler_repr(self):
        """Test scheduler string representation."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            scheduler = WNBAScheduler()
            
            repr_str = repr(scheduler)
            assert 'WNBAScheduler' in repr_str

    @pytest.mark.asyncio
    async def test_metrics_persistence_across_restarts(self):
        """Test that metrics can persist across scheduler restarts."""
        metrics = JobMetrics()
        
        # Record some executions
        await metrics.record_execution('test_job', True, 10.0)
        await metrics.record_execution('test_job', False, 5.0, "Error")
        
        # Get metrics
        metrics_data = await metrics.get_metrics('test_job')
        
        assert metrics_data['total_runs'] == 2
        assert metrics_data['successes'] == 1
        assert metrics_data['failures'] == 1

    @pytest.mark.asyncio
    async def test_multiple_decorators_combination(self):
        """Test combining multiple job decorators."""
        call_log = []
        
        @job_timeout_handler(timeout_seconds=1.0)
        @job_retry_handler(max_retries=2, retry_delay=0.01)
        async def complex_job():
            call_log.append('job_executed')
            return "completed"
        
        result = await complex_job()
        assert result == "completed"
        assert len(call_log) == 1

    @pytest.mark.asyncio
    async def test_failed_job_with_all_decorators(self):
        """Test failed job with all decorators applied."""
        @job_timeout_handler(timeout_seconds=1.0)
        @job_retry_handler(max_retries=1, retry_delay=0.01)
        async def failing_job():
            raise Exception("Always fails")
        
        with pytest.raises(Exception):
            await failing_job()


class TestSchedulerPerformance:
    """Performance tests for scheduler operations."""

    @pytest.mark.asyncio
    async def test_job_scheduling_performance(self):
        """Test performance of scheduling multiple jobs."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            scheduler = WNBAScheduler()
            
            start_time = datetime.now()
            
            # Schedule multiple jobs
            scheduler.schedule_daily_updates()
            scheduler.schedule_live_updates()
            scheduler.schedule_weekly_aggregates()
            scheduler.schedule_annual_ingestion()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # Should complete very quickly
            assert duration < 1.0

    @pytest.mark.asyncio
    async def test_concurrent_job_status_checks(self):
        """Test performance of concurrent job status checks."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            scheduler = WNBAScheduler()
            
            # Create mock jobs
            mock_jobs = [Mock() for _ in range(10)]
            for i, job in enumerate(mock_jobs):
                job.id = f'test_job_{i}'
                job.name = f'Test Job {i}'
                job.next_run_time = datetime.now(EASTERN_TZ)
                job.trigger = 'cron'
                job.max_instances = 1
                job.misfire_grace_time = 300
            
            scheduler.scheduler.get_jobs.return_value = mock_jobs
            
            start_time = datetime.now()
            
            # Perform concurrent status checks
            tasks = [scheduler.get_job_status() for _ in range(10)]
            results = await asyncio.gather(*tasks)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            assert len(results) == 10
            assert duration < 0.5  # Should be very fast

    @pytest.mark.asyncio
    async def test_job_metrics_performance(self):
        """Test performance of metrics recording with many executions."""
        metrics = JobMetrics()
        
        start_time = datetime.now()
        
        # Record many executions
        tasks = []
        for i in range(100):
            task = metrics.record_execution(
                'test_job',
                success=(i % 2 == 0),
                execution_time=float(i),
                error=None
            )
            tasks.append(task)
        
        await asyncio.gather(*tasks)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Should complete quickly even with many recordings
        assert duration < 5.0
        
        # Verify final metrics
        final_metrics = await metrics.get_metrics('test_job')
        assert final_metrics['total_runs'] == 100
        assert final_metrics['successes'] == 50
        assert final_metrics['failures'] == 50


# Global Functions Tests
class TestGlobalSchedulerFunctions:
    """Test global scheduler management functions."""

    def test_get_scheduler_creates_instance(self):
        """Test get_scheduler creates a new instance when needed."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            global scheduler_instance
            scheduler_instance = None
            
            scheduler = get_scheduler()
            
            assert scheduler is not None
            assert scheduler_instance == scheduler

    def test_get_scheduler_reuses_instance(self):
        """Test get_scheduler reuses existing instance."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            global scheduler_instance
            scheduler_instance = Mock()
            
            scheduler = get_scheduler()
            
            assert scheduler == scheduler_instance

    def test_start_scheduler_creates_and_starts(self):
        """Test start_scheduler creates and starts scheduler."""
        with patch('app.data_pipeline.scheduler.redis.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            global scheduler_instance
            scheduler_instance = None
            
            scheduler = start_scheduler()
            
            assert scheduler.is_running is True
            assert scheduler_instance == scheduler

    def test_stop_global_scheduler(self):
        """Test stop_global_scheduler stops and resets instance."""
        global scheduler_instance
        scheduler_instance = Mock()
        scheduler_instance.stop_scheduler = Mock()
        
        stop_global_scheduler()
        
        scheduler_instance.stop_scheduler.assert_called_once()
        assert scheduler_instance is None

    def test_get_scheduler_health_check_no_instance(self):
        """Test health check when scheduler instance doesn't exist."""
        global scheduler_instance
        scheduler_instance = None
        
        health = get_scheduler_health_check()
        
        assert health['status'] == 'unhealthy'
        assert 'not initialized' in health['error']

    @patch('app.data_pipeline.scheduler.WNBAScheduler.get_scheduler_health')
    def test_get_scheduler_health_check_with_instance(self, mock_health):
        """Test health check with existing scheduler instance."""
        global scheduler_instance
        scheduler_instance = Mock()
        scheduler_instance.get_scheduler_health.return_value = {'status': 'healthy'}
        
        health = get_scheduler_health_check()
        
        assert health == {'status': 'healthy'}


# Pytest configuration and fixtures
@pytest.fixture(scope='session')
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def reset_scheduler_instance():
    """Reset global scheduler instance before each test."""
    global scheduler_instance
    original_instance = scheduler_instance
    scheduler_instance = None
    yield
    scheduler_instance = original_instance


# Test markers and configuration
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )


if __name__ == "__main__":
    # Run tests if executed directly
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])
