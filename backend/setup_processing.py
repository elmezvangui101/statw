#!/usr/bin/env python3
"""Setup script for async processing and caching infrastructure."""
import os
import sys
import asyncio
import subprocess
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_redis():
    """Check if Redis is running."""
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, db=0)
        r.ping()
        logger.info("✓ Redis is running")
        return True
    except Exception as e:
        logger.error(f"✗ Redis is not running: {e}")
        logger.info("  Start Redis with: redis-server")
        return False


def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        'celery',
        'kombu', 
        'redis',
        'prometheus-client'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            logger.info(f"✓ {package} is installed")
        except ImportError:
            logger.warning(f"✗ {package} is not installed")
            missing_packages.append(package)
    
    if missing_packages:
        logger.info(f"Install missing packages with: pip install {' '.join(missing_packages)}")
        return False
    
    return True


def create_directories():
    """Create necessary directories."""
    directories = [
        'logs/celery',
        'data/cache',
        'tmp/tasks',
        'exports'
    ]
    
    for directory in directories:
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        logger.info(f"✓ Created directory: {directory}")


def setup_environment():
    """Setup environment variables."""
    env_file = Path('.env')
    
    if not env_file.exists():
        logger.info("Creating .env file with default settings...")
        
        env_content = """# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# Celery Configuration  
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Cache TTL Settings (seconds)
CACHE_TTL_PLAYERS=3600
CACHE_TTL_TEAMS=3600
CACHE_TTL_GAMES=300
CACHE_TTL_STATS=1800
CACHE_TTL_LIVE=60

# Task Queue Configuration
CELERY_WORKER_CONCURRENCY=4
CELERY_TASK_TIME_LIMIT=1800
CELERY_TASK_SOFT_TIME_LIMIT=1500

# Monitoring Configuration
METRICS_RETENTION_HOURS=24
ALERT_THRESHOLD_TASK_DURATION=300
ALERT_THRESHOLD_MEMORY_USAGE=500
ALERT_THRESHOLD_CACHE_HIT_RATE=70
"""
        
        with open(env_file, 'w') as f:
            f.write(env_content)
        
        logger.info("✓ Created .env file with default settings")
        logger.info("  Please review and adjust settings as needed")
    else:
        logger.info("✓ .env file already exists")


def create_service_files():
    """Create systemd service files for production deployment."""
    services_dir = Path('deployment/services')
    services_dir.mkdir(parents=True, exist_ok=True)
    
    # Celery Worker Service
    worker_service = """[Unit]
Description=StatW Celery Worker
After=network.target redis.service

[Service]
Type=simple
User=statw
Group=statw
WorkingDirectory=/opt/statw
Environment=PATH=/opt/statw/venv/bin
ExecStart=/opt/statw/venv/bin/python worker.py worker --concurrency=4
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    # Celery Beat Service
    beat_service = """[Unit]
Description=StatW Celery Beat Scheduler
After=network.target redis.service

[Service]
Type=simple
User=statw
Group=statw
WorkingDirectory=/opt/statw
Environment=PATH=/opt/statw/venv/bin
ExecStart=/opt/statw/venv/bin/python worker.py beat
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    # Flower Service (Monitoring)
    flower_service = """[Unit]
Description=StatW Flower Monitoring
After=network.target redis.service

[Service]
Type=simple
User=statw
Group=statw
WorkingDirectory=/opt/statw
Environment=PATH=/opt/statw/venv/bin
ExecStart=/opt/statw/venv/bin/python worker.py flower
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    service_files = {
        'celery-worker.service': worker_service,
        'celery-beat.service': beat_service,
        'celery-flower.service': flower_service
    }
    
    for filename, content in service_files.items():
        service_path = services_dir / filename
        with open(service_path, 'w') as f:
            f.write(content)
        logger.info(f"✓ Created service file: {services_dir / filename}")


def create_docker_compose():
    """Create Docker Compose file for development."""
    compose_content = """version: '3.8'

services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    
  celery-worker:
    build: .
    command: python worker.py worker --concurrency=4
    volumes:
      - .:/app
    environment:
      - REDIS_HOST=redis
      - CELERY_BROKER_URL=redis://redis:6379/0
      - CELERY_RESULT_BACKEND=redis://redis:6379/0
    depends_on:
      - redis
    deploy:
      replicas: 2
      
  celery-beat:
    build: .
    command: python worker.py beat
    volumes:
      - .:/app
    environment:
      - REDIS_HOST=redis
      - CELERY_BROKER_URL=redis://redis:6379/0
      - CELERY_RESULT_BACKEND=redis://redis:6379/0
    depends_on:
      - redis
      
  celery-flower:
    build: .
    command: python worker.py flower
    ports:
      - "5555:5555"
    volumes:
      - .:/app
    environment:
      - REDIS_HOST=redis
      - CELERY_BROKER_URL=redis://redis:6379/0
      - CELERY_RESULT_BACKEND=redis://redis:6379/0
    depends_on:
      - redis

volumes:
  redis_data:
"""
    
    compose_path = Path('docker-compose.dev.yml')
    with open(compose_path, 'w') as f:
        f.write(compose_content)
    
    logger.info(f"✓ Created Docker Compose file: {compose_path}")
    logger.info("  Start with: docker-compose -f docker-compose.dev.yml up")


def create_monitoring_config():
    """Create monitoring and alerting configuration."""
    monitoring_dir = Path('deployment/monitoring')
    monitoring_dir.mkdir(parents=True, exist_ok=True)
    
    # Prometheus configuration
    prometheus_config = """global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alert_rules.yml"

scrape_configs:
  - job_name: 'statw-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    
  - job_name: 'celery-worker'
    static_configs:
      - targets: ['localhost:5555']
    metrics_path: '/metrics'
"""
    
    alert_rules = """groups:
- name: statw.rules
  rules:
  - alert: HighTaskDuration
    expr: statw_task_duration_seconds > 300
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "Task running for too long"
      
  - alert: HighMemoryUsage
    expr: statw_memory_usage_mb > 500
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High memory usage detected"
      
  - alert: LowCacheHitRate
    expr: statw_cache_hit_rate < 70
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "Cache hit rate is low"
"""
    
    with open(monitoring_dir / 'prometheus.yml', 'w') as f:
        f.write(prometheus_config)
    
    with open(monitoring_dir / 'alert_rules.yml', 'w') as f:
        f.write(alert_rules)
    
    logger.info(f"✓ Created monitoring configuration in {monitoring_dir}")


def create_startup_scripts():
    """Create startup scripts for development."""
    scripts_dir = Path('scripts')
    scripts_dir.mkdir(exist_ok=True)
    
    # Start all services script
    start_script = """#!/bin/bash
echo "Starting StatW Processing Infrastructure..."

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "Starting Redis..."
    redis-server --daemonize yes
    sleep 2
fi

# Start Celery worker in background
echo "Starting Celery worker..."
python worker.py worker --concurrency=4 &
WORKER_PID=$!

# Start Celery beat
echo "Starting Celery beat scheduler..."
python worker.py beat &
BEAT_PID=$!

# Start Flower monitoring (optional)
echo "Starting Flower monitoring (optional)..."
python worker.py flower &
FLOWER_PID=$!

# Start FastAPI application
echo "Starting FastAPI application..."
uvicorn app.main:app --reload &
API_PID=$!

echo "All services started!"
echo "API: http://localhost:8000"
echo "Flower: http://localhost:5555"
echo "API Docs: http://localhost:8000/api/docs"

# Wait for services
wait $API_PID
"""
    
    # Stop all services script
    stop_script = """#!/bin/bash
echo "Stopping StatW Processing Infrastructure..."

# Stop all Python processes
pkill -f "worker.py"
pkill -f "uvicorn"
pkill -f "flower"

echo "All services stopped!"
"""
    
    with open(scripts_dir / 'start-services.sh', 'w') as f:
        f.write(start_script)
    
    with open(scripts_dir / 'stop-services.sh', 'w') as f:
        f.write(stop_script)
    
    # Make scripts executable
    os.chmod(scripts_dir / 'start-services.sh', 0o755)
    os.chmod(scripts_dir / 'stop-services.sh', 0o755)
    
    logger.info(f"✓ Created startup scripts in {scripts_dir}")


def test_installation():
    """Test the installation by importing modules."""
    try:
        from app.services.processing.celery_app import celery
        from app.services.processing.cache_manager import cache_manager
        from app.services.processing.metrics import metrics_collector
        logger.info("✓ All modules imported successfully")
        return True
    except Exception as e:
        logger.error(f"✗ Module import failed: {e}")
        return False


def main():
    """Main setup function."""
    print("Setting up StatW Async Processing and Caching Infrastructure")
    print("=" * 60)
    
    # Check prerequisites
    logger.info("Checking prerequisites...")
    redis_ok = check_redis()
    deps_ok = check_dependencies()
    
    if not deps_ok:
        logger.error("Please install missing dependencies before proceeding")
        sys.exit(1)
    
    # Setup directories and files
    logger.info("Creating directory structure...")
    create_directories()
    
    logger.info("Setting up environment...")
    setup_environment()
    
    logger.info("Creating service files...")
    create_service_files()
    
    logger.info("Creating Docker Compose configuration...")
    create_docker_compose()
    
    logger.info("Creating monitoring configuration...")
    create_monitoring_config()
    
    logger.info("Creating startup scripts...")
    create_startup_scripts()
    
    # Test installation
    logger.info("Testing installation...")
    if test_installation():
        logger.info("\n" + "=" * 60)
        logger.info("✓ Setup completed successfully!")
        logger.info("\nNext steps:")
        logger.info("1. Review and update .env file")
        logger.info("2. Start services: ./scripts/start-services.sh")
        logger.info("3. Test the API at http://localhost:8000/api/docs")
        logger.info("4. Monitor workers at http://localhost:5555")
        logger.info("\nFor production deployment:")
        logger.info("- Use systemd services in deployment/services/")
        logger.info("- Configure monitoring with deployment/monitoring/")
        logger.info("- Use docker-compose for containerized deployment")
        logger.info("=" * 60)
    else:
        logger.error("Setup failed - please check the errors above")
        sys.exit(1)


if __name__ == '__main__':
    main()