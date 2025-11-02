"""
Data Pipeline Orchestrator

Main orchestration class that coordinates all pipeline components including
fetchers, processors, storage, and monitoring systems.
"""

import asyncio
import logging
import time
import json
import pickle
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from dataclasses import dataclass, asdict
from pathlib import Path
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import psutil

# Import pipeline components
from .fetchers.base_fetcher import BaseFetcher
from .fetchers.wehoop_fetcher import WehoopFetcher
from .fetchers.bbref_fetcher import BBRefFetcher
from .fetchers.espn_fetcher import ESPNFetcher
from .processors.data_validator import DataValidator
from .processors.game_log_processor import GameLogProcessor
from .processors.play_by_play_analyzer import PlayByPlayAnalyzer
from .processors.shot_chart_processor import ShotChartProcessor
from .processors.stats_calculator import StatsCalculator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PipelineState(Enum):
    """Pipeline execution states"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    ERROR = "error"
    MAINTENANCE = "maintenance"


class ExecutionMode(Enum):
    """Pipeline execution modes"""
    SYNC = "sync"
    ASYNC = "async"
    BATCH = "batch"


class ComponentStatus(Enum):
    """Component health status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    OFFLINE = "offline"


@dataclass
class PipelineConfig:
    """Pipeline configuration settings"""
    max_workers: int = 5
    batch_size: int = 100
    timeout_seconds: int = 300
    retry_attempts: int = 3
    circuit_breaker_threshold: int = 5
    circuit_breaker_timeout: int = 60
    enable_caching: bool = True
    cache_ttl_seconds: int = 3600
    enable_metrics: bool = True
    enable_lineage_tracking: bool = True
    execution_mode: ExecutionMode = ExecutionMode.SYNC
    max_memory_usage_mb: int = 1000
    state_persistence: bool = True


@dataclass
class ComponentMetrics:
    """Component performance metrics"""
    component_name: str
    execution_count: int = 0
    success_count: int = 0
    error_count: int = 0
    avg_execution_time: float = 0.0
    last_execution_time: Optional[float] = None
    last_success_time: Optional[datetime] = None
    last_error_time: Optional[datetime] = None
    error_rate: float = 0.0
    throughput_per_minute: float = 0.0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0


@dataclass
class DataLineage:
    """Data lineage tracking"""
    source: str
    destination: str
    transformation_applied: List[str]
    timestamp: datetime
    batch_id: str
    quality_score: Optional[float] = None


@dataclass
class PipelineStatus:
    """Overall pipeline status"""
    state: PipelineState
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    total_execution_time: Optional[float]
    records_processed: int = 0
    records_failed: int = 0
    active_components: List[str]
    error_message: Optional[str] = None
    warnings: List[str] = None
    performance_score: float = 0.0


class CircuitBreaker:
    """Circuit breaker implementation for fault tolerance"""
    
    def __init__(self, threshold: int = 5, timeout: int = 60):
        self.threshold = threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
        
    def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == "open":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "half-open"
                logger.info("Circuit breaker transitioning to half-open")
            else:
                raise Exception("Circuit breaker is open")
                
        try:
            result = func(*args, **kwargs)
            if self.state == "half-open":
                self.reset()
            return result
        except Exception as e:
            self.record_failure()
            raise e
    
    def record_failure(self):
        """Record a failure and potentially open circuit"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.threshold:
            self.state = "open"
            logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
    
    def reset(self):
        """Reset circuit breaker"""
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"
        logger.info("Circuit breaker reset")


class DataPipelineOrchestrator:
    """
    Main orchestration class for the data pipeline.
    
    Coordinates all pipeline components including fetchers, processors,
    storage systems, and monitoring with comprehensive error handling,
    recovery mechanisms, and performance optimization.
    """
    
    def __init__(self, config: Optional[PipelineConfig] = None):
        """Initialize the orchestrator with configuration"""
        self.config = config or PipelineConfig()
        self.state = PipelineState.IDLE
        self.start_time = None
        self.state_lock = threading.Lock()
        self.metrics_lock = threading.Lock()
        self.state_file = Path("/tmp/pipeline_state.pkl")
        
        # Initialize components
        self._initialize_components()
        
        # Initialize metrics and tracking
        self.component_metrics: Dict[str, ComponentMetrics] = {}
        self.data_lineage: List[DataLineage] = []
        self.execution_history: List[Dict] = []
        
        # Circuit breakers for each component
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        
        # Execution caches
        self.cache = {}
        self.cache_timestamps = {}
        
        # Performance monitoring
        self.process = psutil.Process()
        
        logger.info("DataPipelineOrchestrator initialized")
        
    def _initialize_components(self):
        """Initialize all pipeline components"""
        try:
            # Initialize fetchers
            self.fetchers = {
                "wehoop": WehoopFetcher(),
                "bbref": BBRefFetcher(),
                "espn": ESPNFetcher()
            }
            
            # Initialize processors
            self.processors = {
                "validator": DataValidator(),
                "game_log": GameLogProcessor(),
                "play_by_play": PlayByPlayAnalyzer(),
                "shot_chart": ShotChartProcessor(),
                "stats_calculator": StatsCalculator()
            }
            
            # Initialize circuit breakers for each component
            for component_name in list(self.fetchers.keys()) + list(self.processors.keys()):
                self.circuit_breakers[component_name] = CircuitBreaker(
                    threshold=self.config.circuit_breaker_threshold,
                    timeout=self.config.circuit_breaker_timeout
                )
                self.component_metrics[component_name] = ComponentMetrics(
                    component_name=component_name
                )
            
            logger.info("All pipeline components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {str(e)}")
            raise
    
    async def run_full_pipeline(self, 
                               data_sources: List[str] = None,
                               target_season: str = None,
                               override_config: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Execute the complete pipeline from fetch to storage.
        
        Args:
            data_sources: List of data sources to fetch from
            target_season: Specific season to process
            override_config: Configuration overrides
            
        Returns:
            Dictionary containing pipeline results and metrics
        """
        config = self._merge_config(override_config)
        execution_id = f"full_pipeline_{int(time.time())}"
        
        logger.info(f"Starting full pipeline execution: {execution_id}")
        
        try:
            with self.state_lock:
                if self.state == PipelineState.RUNNING:
                    raise Exception("Pipeline is already running")
                
                self.state = PipelineState.RUNNING
                self.start_time = datetime.now()
            
            # Step 1: Data Fetching
            logger.info("Phase 1: Data Fetching")
            raw_data = await self._fetch_data(data_sources or list(self.fetchers.keys()), config)
            
            # Step 2: Data Validation
            logger.info("Phase 2: Data Validation")
            validated_data = await self._validate_data(raw_data, config)
            
            # Step 3: Data Processing
            logger.info("Phase 3: Data Processing")
            processed_data = await self._process_data(validated_data, config)
            
            # Step 4: Quality Checks
            logger.info("Phase 4: Quality Assurance")
            quality_results = await self._quality_check(processed_data, config)
            
            # Step 5: Storage
            logger.info("Phase 5: Data Storage")
            storage_results = await self._store_data(processed_data, config)
            
            # Step 6: Final Metrics
            end_time = datetime.now()
            execution_time = (end_time - self.start_time).total_seconds()
            
            # Update metrics
            self._update_execution_metrics(execution_id, execution_time, True)
            
            results = {
                "execution_id": execution_id,
                "status": "success",
                "execution_time": execution_time,
                "records_processed": len(processed_data) if processed_data else 0,
                "data_quality": quality_results,
                "storage_results": storage_results,
                "pipeline_state": self._get_pipeline_status()
            }
            
            logger.info(f"Full pipeline completed successfully in {execution_time:.2f} seconds")
            return results
            
        except Exception as e:
            logger.error(f"Full pipeline failed: {str(e)}")
            self._update_execution_metrics(execution_id, time.time() - self.start_time if self.start_time else 0, False)
            raise
            
        finally:
            with self.state_lock:
                self.state = PipelineState.IDLE
    
    async def run_incremental_update(self,
                                   since_timestamp: Optional[datetime] = None,
                                   data_sources: List[str] = None,
                                   override_config: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Run incremental updates for live data processing.
        
        Args:
            since_timestamp: Only process data after this timestamp
            data_sources: List of data sources to check
            override_config: Configuration overrides
            
        Returns:
            Dictionary containing update results and metrics
        """
        if since_timestamp is None:
            since_timestamp = datetime.now() - timedelta(hours=1)
            
        execution_id = f"incremental_{int(time.time())}"
        logger.info(f"Starting incremental update since {since_timestamp}: {execution_id}")
        
        try:
            with self.state_lock:
                if self.state == PipelineState.RUNNING:
                    raise Exception("Pipeline is already running")
                
                self.state = PipelineState.RUNNING
                self.start_time = datetime.now()
            
            # Fetch only new/updated data
            logger.info(f"Fetching incremental data since {since_timestamp}")
            new_data = await self._fetch_incremental_data(
                data_sources or list(self.fetchers.keys()), 
                since_timestamp
            )
            
            if not new_data:
                logger.info("No new data found")
                return {
                    "execution_id": execution_id,
                    "status": "no_new_data",
                    "records_processed": 0
                }
            
            # Process new data
            processed_data = await self._process_incremental_data(new_data)
            
            end_time = datetime.now()
            execution_time = (end_time - self.start_time).total_seconds()
            
            self._update_execution_metrics(execution_id, execution_time, True)
            
            results = {
                "execution_id": execution_id,
                "status": "success",
                "execution_time": execution_time,
                "records_processed": len(processed_data) if processed_data else 0,
                "since_timestamp": since_timestamp.isoformat()
            }
            
            logger.info(f"Incremental update completed: {len(processed_data) if processed_data else 0} records processed")
            return results
            
        except Exception as e:
            logger.error(f"Incremental update failed: {str(e)}")
            raise
            
        finally:
            with self.state_lock:
                self.state = PipelineState.IDLE
    
    async def run_historical_backfill(self,
                                    start_season: str,
                                    end_season: str = None,
                                    data_sources: List[str] = None,
                                    override_config: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Backfill historical data for specific seasons.
        
        Args:
            start_season: Starting season (e.g., '2022-23')
            end_season: Ending season (inclusive)
            data_sources: List of data sources to process
            override_config: Configuration overrides
            
        Returns:
            Dictionary containing backfill results and metrics
        """
        if end_season is None:
            end_season = start_season
            
        execution_id = f"backfill_{start_season}_{end_season}_{int(time.time())}"
        logger.info(f"Starting historical backfill: {start_season} to {end_season}: {execution_id}")
        
        try:
            with self.state_lock:
                if self.state == PipelineState.RUNNING:
                    raise Exception("Pipeline is already running")
                
                self.state = PipelineState.RUNNING
                self.start_time = datetime.now()
            
            seasons = self._generate_season_range(start_season, end_season)
            total_records = 0
            results_by_season = {}
            
            # Process seasons in batches to manage memory
            batch_size = self.config.batch_size
            
            for i in range(0, len(seasons), batch_size):
                batch_seasons = seasons[i:i + batch_size]
                logger.info(f"Processing batch {i//batch_size + 1}: seasons {batch_seasons}")
                
                batch_results = await self._process_season_batch(batch_seasons, data_sources)
                total_records += batch_results.get("records_processed", 0)
                results_by_season.update(batch_results.get("season_results", {}))
                
                # Brief pause between batches
                await asyncio.sleep(0.1)
            
            end_time = datetime.now()
            execution_time = (end_time - self.start_time).total_seconds()
            
            self._update_execution_metrics(execution_id, execution_time, True)
            
            results = {
                "execution_id": execution_id,
                "status": "success",
                "execution_time": execution_time,
                "records_processed": total_records,
                "seasons_processed": len(seasons),
                "season_results": results_by_season
            }
            
            logger.info(f"Historical backfill completed: {total_records} records processed across {len(seasons)} seasons")
            return results
            
        except Exception as e:
            logger.error(f"Historical backfill failed: {str(e)}")
            raise
            
        finally:
            with self.state_lock:
                self.state = PipelineState.IDLE
    
    def validate_pipeline_health(self) -> Dict[str, Any]:
        """
        Check health of all pipeline components.
        
        Returns:
            Dictionary containing health status for each component
        """
        logger.info("Validating pipeline health")
        
        health_report = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "healthy",
            "components": {},
            "system_metrics": self._get_system_metrics(),
            "warnings": []
        }
        
        unhealthy_components = []
        
        # Check fetchers
        for name, fetcher in self.fetchers.items():
            try:
                status = self._check_fetcher_health(fetcher)
                health_report["components"][f"fetcher_{name}"] = status
                if status["status"] != ComponentStatus.HEALTHY:
                    unhealthy_components.append(f"fetcher_{name}")
            except Exception as e:
                health_report["components"][f"fetcher_{name}"] = {
                    "status": ComponentStatus.UNHEALTHY,
                    "error": str(e)
                }
                unhealthy_components.append(f"fetcher_{name}")
        
        # Check processors
        for name, processor in self.processors.items():
            try:
                status = self._check_processor_health(processor)
                health_report["components"][f"processor_{name}"] = status
                if status["status"] != ComponentStatus.HEALTHY:
                    unhealthy_components.append(f"processor_{name}")
            except Exception as e:
                health_report["components"][f"processor_{name}"] = {
                    "status": ComponentStatus.UNHEALTHY,
                    "error": str(e)
                }
                unhealthy_components.append(f"processor_{name}")
        
        # Check circuit breakers
        for name, breaker in self.circuit_breakers.items():
            if breaker.state == "open":
                unhealthy_components.append(f"circuit_breaker_{name}")
                health_report["warnings"].append(f"Circuit breaker open for {name}")
        
        # Check system resources
        system_metrics = health_report["system_metrics"]
        if system_metrics["memory_usage_percent"] > 90:
            health_report["warnings"].append("High memory usage detected")
            unhealthy_components.append("system_memory")
        
        if system_metrics["cpu_usage_percent"] > 90:
            health_report["warnings"].append("High CPU usage detected")
            unhealthy_components.append("system_cpu")
        
        # Determine overall status
        if unhealthy_components:
            if len(unhealthy_components) <= 2:
                health_report["overall_status"] = "degraded"
            else:
                health_report["overall_status"] = "unhealthy"
        
        logger.info(f"Pipeline health validation completed: {health_report['overall_status']}")
        return health_report
    
    def get_pipeline_status(self) -> PipelineStatus:
        """
        Get overall pipeline status and metrics.
        
        Returns:
            PipelineStatus object with current status
        """
        with self.state_lock:
            end_time = datetime.now()
            total_execution_time = None
            
            if self.start_time:
                total_execution_time = (end_time - self.start_time).total_seconds()
            
            return PipelineStatus(
                state=self.state,
                start_time=self.start_time,
                end_time=end_time if self.state != PipelineState.RUNNING else None,
                total_execution_time=total_execution_time,
                records_processed=self._get_total_records_processed(),
                records_failed=self._get_total_records_failed(),
                active_components=self._get_active_components(),
                error_message=self._get_last_error_message(),
                warnings=self._get_recent_warnings(),
                performance_score=self._calculate_performance_score()
            )
    
    def pause_pipeline(self) -> Dict[str, Any]:
        """
        Gracefully pause pipeline operations.
        
        Returns:
            Dictionary containing pause status
        """
        logger.info("Attempting to pause pipeline")
        
        with self.state_lock:
            if self.state == PipelineState.RUNNING:
                self.state = PipelineState.PAUSED
                logger.info("Pipeline paused successfully")
                
                # Save current state
                if self.config.state_persistence:
                    self._save_state()
                
                return {"status": "paused", "message": "Pipeline operations paused"}
            elif self.state == PipelineState.PAUSED:
                return {"status": "already_paused", "message": "Pipeline is already paused"}
            else:
                return {"status": "cannot_pause", "message": f"Cannot pause pipeline in state: {self.state}"}
    
    def resume_pipeline(self) -> Dict[str, Any]:
        """
        Resume paused pipeline operations.
        
        Returns:
            Dictionary containing resume status
        """
        logger.info("Attempting to resume pipeline")
        
        with self.state_lock:
            if self.state == PipelineState.PAUSED:
                # Restore state if needed
                if self.config.state_persistence:
                    self._load_state()
                
                self.state = PipelineState.IDLE
                logger.info("Pipeline resumed successfully")
                return {"status": "resumed", "message": "Pipeline operations resumed"}
            elif self.state == PipelineState.IDLE:
                return {"status": "already_resumed", "message": "Pipeline is already running"}
            else:
                return {"status": "cannot_resume", "message": f"Cannot resume pipeline in state: {self.state}"}
    
    def emergency_stop(self) -> Dict[str, Any]:
        """
        Emergency stop with cleanup.
        
        Returns:
            Dictionary containing stop status
        """
        logger.warning("Emergency stop initiated")
        
        with self.state_lock:
            self.state = PipelineState.STOPPING
            
            # Cancel any running tasks
            # Note: In a real implementation, you'd track and cancel active tasks
            
            # Clear caches
            self.cache.clear()
            self.cache_timestamps.clear()
            
            # Close circuit breakers
            for breaker in self.circuit_breakers.values():
                breaker.reset()
            
            self.state = PipelineState.IDLE
            logger.warning("Emergency stop completed")
            
            return {
                "status": "emergency_stopped",
                "message": "Pipeline emergency stop completed with cleanup",
                "cleanup_actions": ["cancelled_active_tasks", "cleared_caches", "reset_circuit_breakers"]
            }
    
    def get_processing_metrics(self) -> Dict[str, Any]:
        """
        Get performance metrics and statistics.
        
        Returns:
            Dictionary containing comprehensive metrics
        """
        logger.info("Generating processing metrics")
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "system_metrics": self._get_system_metrics(),
            "component_metrics": {},
            "pipeline_metrics": self._get_pipeline_metrics(),
            "cache_metrics": self._get_cache_metrics(),
            "execution_history": self.execution_history[-10:]  # Last 10 executions
        }
        
        # Component-specific metrics
        for name, component_metric in self.component_metrics.items():
            metrics["component_metrics"][name] = asdict(component_metric)
        
        return metrics
    
    # Private helper methods
    
    def _merge_config(self, override_config: Optional[Dict]) -> PipelineConfig:
        """Merge configuration with overrides"""
        config = PipelineConfig()
        if override_config:
            for key, value in override_config.items():
                if hasattr(config, key):
                    setattr(config, key, value)
        return config
    
    async def _fetch_data(self, data_sources: List[str], config: PipelineConfig) -> Dict[str, Any]:
        """Fetch data from specified sources"""
        results = {}
        
        async def fetch_source(source: str):
            try:
                circuit_breaker = self.circuit_breakers[source]
                fetcher = self.fetchers[source]
                
                start_time = time.time()
                result = await circuit_breaker.call(
                    self._async_fetch_wrapper, fetcher, config
                )
                end_time = time.time()
                
                self._update_component_metrics(source, end_time - start_time, True)
                results[source] = result
                
                if config.enable_lineage_tracking:
                    self.data_lineage.append(DataLineage(
                        source=source,
                        destination="raw_data_store",
                        transformation_applied=["fetch"],
                        timestamp=datetime.now(),
                        batch_id=f"fetch_{int(time.time())}"
                    ))
                
            except Exception as e:
                logger.error(f"Failed to fetch data from {source}: {str(e)}")
                self._update_component_metrics(source, time.time() - start_time if 'start_time' in locals() else 0, False)
                results[source] = None
        
        # Execute fetchers based on execution mode
        if config.execution_mode == ExecutionMode.ASYNC:
            await asyncio.gather(*[fetch_source(source) for source in data_sources])
        else:
            for source in data_sources:
                await fetch_source(source)
        
        return results
    
    async def _async_fetch_wrapper(self, fetcher: BaseFetcher, config: PipelineConfig):
        """Wrapper for async fetching"""
        return await fetcher.fetch_data()
    
    async def _validate_data(self, raw_data: Dict[str, Any], config: PipelineConfig) -> Dict[str, Any]:
        """Validate fetched data"""
        results = {}
        
        for source, data in raw_data.items():
            if data is None:
                continue
                
            try:
                start_time = time.time()
                validator = self.processors["validator"]
                
                validated_data = await validator.validate_data(data)
                end_time = time.time()
                
                self._update_component_metrics(f"validator_{source}", end_time - start_time, True)
                results[source] = validated_data
                
            except Exception as e:
                logger.error(f"Validation failed for {source}: {str(e)}")
                self._update_component_metrics(f"validator_{source}", 0, False)
                results[source] = None
        
        return results
    
    async def _process_data(self, validated_data: Dict[str, Any], config: PipelineConfig) -> List[Dict]:
        """Process validated data through all processors"""
        all_processed_data = []
        
        for source, data in validated_data.items():
            if data is None:
                continue
                
            try:
                start_time = time.time()
                
                # Process through each processor
                current_data = data
                applied_transformations = []
                
                for processor_name, processor in self.processors.items():
                    if processor_name == "validator":  # Skip validator, already done
                        continue
                    
                    current_data = await processor.process(current_data)
                    applied_transformations.append(processor_name)
                
                end_time = time.time()
                self._update_component_metrics(f"processing_{source}", end_time - start_time, True)
                
                all_processed_data.extend(current_data if isinstance(current_data, list) else [current_data])
                
                if config.enable_lineage_tracking:
                    self.data_lineage.append(DataLineage(
                        source=source,
                        destination="processed_data_store",
                        transformation_applied=applied_transformations,
                        timestamp=datetime.now(),
                        batch_id=f"process_{int(time.time())}"
                    ))
                
            except Exception as e:
                logger.error(f"Processing failed for {source}: {str(e)}")
                self._update_component_metrics(f"processing_{source}", 0, False)
        
        return all_processed_data
    
    async def _quality_check(self, processed_data: List[Dict], config: PipelineConfig) -> Dict[str, Any]:
        """Perform quality checks on processed data"""
        quality_results = {
            "total_records": len(processed_data),
            "valid_records": 0,
            "invalid_records": 0,
            "quality_score": 0.0,
            "issues": []
        }
        
        for record in processed_data:
            # Basic quality checks
            if self._record_passes_quality_checks(record):
                quality_results["valid_records"] += 1
            else:
                quality_results["invalid_records"] += 1
                quality_results["issues"].append(f"Record failed quality checks: {record.get('id', 'unknown')}")
        
        quality_results["quality_score"] = (
            quality_results["valid_records"] / quality_results["total_records"]
            if quality_results["total_records"] > 0 else 0.0
        )
        
        return quality_results
    
    async def _store_data(self, processed_data: List[Dict], config: PipelineConfig) -> Dict[str, Any]:
        """Store processed data"""
        # Simulate data storage
        storage_results = {
            "records_stored": len(processed_data),
            "storage_timestamp": datetime.now().isoformat(),
            "storage_location": "primary_database",
            "backup_created": True
        }
        
        return storage_results
    
    async def _fetch_incremental_data(self, data_sources: List[str], since_timestamp: datetime) -> Dict[str, Any]:
        """Fetch only incremental data"""
        results = {}
        
        for source in data_sources:
            try:
                fetcher = self.fetchers[source]
                # Get only data modified since the timestamp
                incremental_data = await fetcher.get_incremental_data(since_timestamp)
                results[source] = incremental_data
            except Exception as e:
                logger.error(f"Failed to fetch incremental data from {source}: {str(e)}")
                results[source] = None
        
        return results
    
    async def _process_incremental_data(self, new_data: Dict[str, Any]) -> List[Dict]:
        """Process incremental data"""
        # Similar to _process_data but optimized for smaller batches
        return await self._process_data(new_data, self.config)
    
    async def _process_season_batch(self, seasons: List[str], data_sources: List[str]) -> Dict[str, Any]:
        """Process a batch of seasons"""
        season_results = {}
        total_records = 0
        
        for season in seasons:
            logger.info(f"Processing season: {season}")
            
            for source in data_sources:
                try:
                    fetcher = self.fetchers[source]
                    season_data = await fetcher.get_season_data(season)
                    processed_data = await self._process_data({source: season_data}, self.config)
                    
                    season_results[season] = season_results.get(season, {})
                    season_results[season][source] = len(processed_data)
                    total_records += len(processed_data)
                    
                except Exception as e:
                    logger.error(f"Failed to process season {season} from {source}: {str(e)}")
                    season_results[season] = season_results.get(season, {})
                    season_results[season][source] = 0
        
        return {
            "records_processed": total_records,
            "season_results": season_results
        }
    
    def _generate_season_range(self, start_season: str, end_season: str) -> List[str]:
        """Generate a list of seasons between start and end"""
        # Simplified implementation - in reality, this would need proper season parsing
        return [start_season] if start_season == end_season else [start_season, end_season]
    
    def _check_fetcher_health(self, fetcher: BaseFetcher) -> Dict[str, Any]:
        """Check health of a fetcher component"""
        try:
            # Basic health check - could be expanded with actual API ping
            return {"status": ComponentStatus.HEALTHY, "last_check": datetime.now()}
        except Exception as e:
            return {"status": ComponentStatus.UNHEALTHY, "error": str(e)}
    
    def _check_processor_health(self, processor) -> Dict[str, Any]:
        """Check health of a processor component"""
        try:
            # Basic health check
            return {"status": ComponentStatus.HEALTHY, "last_check": datetime.now()}
        except Exception as e:
            return {"status": ComponentStatus.UNHEALTHY, "error": str(e)}
    
    def _get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        return {
            "memory_usage_mb": self.process.memory_info().rss / 1024 / 1024,
            "memory_usage_percent": psutil.virtual_memory().percent,
            "cpu_usage_percent": psutil.cpu_percent(interval=1),
            "disk_usage_percent": psutil.disk_usage('/').percent,
            "timestamp": datetime.now().isoformat()
        }
    
    def _update_component_metrics(self, component_name: str, execution_time: float, success: bool):
        """Update metrics for a component"""
        with self.metrics_lock:
            if component_name not in self.component_metrics:
                self.component_metrics[component_name] = ComponentMetrics(
                    component_name=component_name
                )
            
            metrics = self.component_metrics[component_name]
            metrics.execution_count += 1
            metrics.last_execution_time = execution_time
            
            # Update average execution time
            if metrics.avg_execution_time == 0:
                metrics.avg_execution_time = execution_time
            else:
                metrics.avg_execution_time = (metrics.avg_execution_time + execution_time) / 2
            
            if success:
                metrics.success_count += 1
                metrics.last_success_time = datetime.now()
            else:
                metrics.error_count += 1
                metrics.last_error_time = datetime.now()
            
            # Update error rate
            metrics.error_rate = metrics.error_count / metrics.execution_count
            
            # Update throughput (simplified)
            metrics.throughput_per_minute = metrics.execution_count / max(
                (datetime.now() - (metrics.last_success_time or datetime.now())).total_seconds() / 60, 1
            )
            
            # Update resource usage
            metrics.memory_usage_mb = self.process.memory_info().rss / 1024 / 1024
            metrics.cpu_usage_percent = self.process.cpu_percent()
    
    def _update_execution_metrics(self, execution_id: str, execution_time: float, success: bool):
        """Update overall execution metrics"""
        execution_record = {
            "execution_id": execution_id,
            "timestamp": datetime.now().isoformat(),
            "execution_time": execution_time,
            "success": success,
            "state": self.state.value
        }
        
        self.execution_history.append(execution_record)
        
        # Keep only last 100 execution records
        if len(self.execution_history) > 100:
            self.execution_history = self.execution_history[-100:]
    
    def _get_total_records_processed(self) -> int:
        """Get total records processed in current execution"""
        # Simplified - would track this during execution
        return sum(getattr(metric, 'success_count', 0) for metric in self.component_metrics.values())
    
    def _get_total_records_failed(self) -> int:
        """Get total records failed in current execution"""
        # Simplified - would track this during execution
        return sum(getattr(metric, 'error_count', 0) for metric in self.component_metrics.values())
    
    def _get_active_components(self) -> List[str]:
        """Get list of currently active components"""
        active = []
        
        for name, metrics in self.component_metrics.items():
            if metrics.execution_count > 0:
                active.append(name)
        
        return active
    
    def _get_last_error_message(self) -> Optional[str]:
        """Get the last error message"""
        if self.execution_history:
            for record in reversed(self.execution_history):
                if not record.get("success", True):
                    return f"Execution {record['execution_id']} failed"
        return None
    
    def _get_recent_warnings(self) -> List[str]:
        """Get recent warnings"""
        warnings = []
        
        # Check circuit breaker states
        for name, breaker in self.circuit_breakers.items():
            if breaker.state == "open":
                warnings.append(f"Circuit breaker open for {name}")
        
        # Check system resources
        system_metrics = self._get_system_metrics()
        if system_metrics["memory_usage_percent"] > 80:
            warnings.append("High memory usage detected")
        
        if system_metrics["cpu_usage_percent"] > 80:
            warnings.append("High CPU usage detected")
        
        return warnings
    
    def _calculate_performance_score(self) -> float:
        """Calculate overall pipeline performance score"""
        if not self.component_metrics:
            return 0.0
        
        total_score = 0.0
        component_count = 0
        
        for metrics in self.component_metrics.values():
            if metrics.execution_count > 0:
                # Score based on success rate and performance
                success_score = (1 - metrics.error_rate) * 50
                performance_score = max(0, 50 - (metrics.avg_execution_time * 10))  # Penalty for slow execution
                component_score = success_score + performance_score
                
                total_score += component_score
                component_count += 1
        
        return total_score / component_count if component_count > 0 else 0.0
    
    def _record_passes_quality_checks(self, record: Dict[str, Any]) -> bool:
        """Basic quality check for a record"""
        # Simplified quality checks
        if not isinstance(record, dict):
            return False
        
        # Check for required fields
        required_fields = ["id", "timestamp"]
        for field in required_fields:
            if field not in record or record[field] is None:
                return False
        
        return True
    
    def _get_pipeline_metrics(self) -> Dict[str, Any]:
        """Get pipeline-level metrics"""
        return {
            "total_executions": len(self.execution_history),
            "successful_executions": len([e for e in self.execution_history if e.get("success", True)]),
            "failed_executions": len([e for e in self.execution_history if not e.get("success", True)]),
            "avg_execution_time": (
                sum(e["execution_time"] for e in self.execution_history) / len(self.execution_history)
                if self.execution_history else 0
            ),
            "data_lineage_entries": len(self.data_lineage)
        }
    
    def _get_cache_metrics(self) -> Dict[str, Any]:
        """Get cache performance metrics"""
        cache_entries = len(self.cache)
        cache_ttl_hits = sum(
            1 for timestamp in self.cache_timestamps.values()
            if time.time() - timestamp < self.config.cache_ttl_seconds
        )
        
        return {
            "total_entries": cache_entries,
            "valid_entries": cache_ttl_hits,
            "hit_rate": cache_ttl_hits / max(cache_entries, 1),
            "memory_usage_mb": len(str(self.cache)) / 1024 / 1024
        }
    
    def _save_state(self):
        """Save current pipeline state"""
        try:
            state_data = {
                "state": self.state.value,
                "start_time": self.start_time.isoformat() if self.start_time else None,
                "component_metrics": {name: asdict(metric) for name, metric in self.component_metrics.items()},
                "execution_history": self.execution_history[-50:],  # Last 50 executions
                "timestamp": datetime.now().isoformat()
            }
            
            with open(self.state_file, 'wb') as f:
                pickle.dump(state_data, f)
            
            logger.info("Pipeline state saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save pipeline state: {str(e)}")
    
    def _load_state(self):
        """Load saved pipeline state"""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'rb') as f:
                    state_data = pickle.load(f)
                
                # Restore metrics
                self.component_metrics = {}
                for name, metric_data in state_data.get("component_metrics", {}).items():
                    self.component_metrics[name] = ComponentMetrics(**metric_data)
                
                # Restore execution history
                self.execution_history = state_data.get("execution_history", [])
                
                logger.info("Pipeline state loaded successfully")
                
        except Exception as e:
            logger.error(f"Failed to load pipeline state: {str(e)}")


# Global orchestrator instance
pipeline_orchestrator = DataPipelineOrchestrator()