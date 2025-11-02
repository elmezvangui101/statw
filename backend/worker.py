#!/usr/bin/env python3
"""Celery worker management script."""
import os
import sys
import argparse
import logging
from celery import Celery
from app.services.processing.celery_app import celery_app

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def start_worker(concurrency=2, loglevel='INFO'):
    """Start Celery worker."""
    logger.info(f"Starting Celery worker with concurrency={concurrency}, loglevel={loglevel}")
    
    celery_app.worker_main([
        'worker',
        '--loglevel=' + loglevel,
        '--concurrency=' + str(concurrency),
        '--without-gossip',
        '--without-mingle',
        '--without-heartbeat',
        '--queues=default,high,low'
    ])

def start_beat(scheduler='celery.beat:PersistentScheduler'):
    """Start Celery beat scheduler."""
    logger.info(f"Starting Celery beat scheduler: {scheduler}")
    
    celery_app.worker_main([
        'beat',
        '--scheduler=' + scheduler,
        '--loglevel=INFO'
    ])

def start_flower():
    """Start Celery flower monitoring."""
    logger.info("Starting Celery Flower monitoring")
    
    os.system('celery -A app.services.processing.celery_app:celery_app flower')

def status():
    """Check Celery status."""
    logger.info("Checking Celery status")
    
    inspect = celery_app.control.inspect()
    
    # Get active tasks
    active = inspect.active()
    
    # Get scheduled tasks
    scheduled = inspect.scheduled()
    
    # Get reserved tasks
    reserved = inspect.reserved()
    
    # Get statistics
    stats = inspect.stats()
    
    if active:
        print(f"Active tasks: {len(active)}")
        for worker, tasks in active.items():
            print(f"  Worker {worker}: {len(tasks)} tasks")
            for task in tasks[:3]:  # Show first 3 tasks
                print(f"    - {task['name']} (ID: {task['id']})")
    
    if stats:
        print(f"Active workers: {len(stats)}")
        for worker, stat in stats.items():
            print(f"  Worker {worker}: {stat.get('total', {}).get('tasks', 0)} total tasks")
    
    return {
        'active': active,
        'scheduled': scheduled,
        'reserved': reserved,
        'stats': stats
    }

def purge_queue(queue='default'):
    """Purge all tasks from a queue."""
    logger.warning(f"Purging queue: {queue}")
    
    result = celery_app.control.purge()
    print(f"Queue purged: {result}")

def shutdown():
    """Shutdown all Celery workers."""
    logger.info("Shutting down all Celery workers")
    
    celery_app.control.shutdown()

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description='Celery Worker Management')
    parser.add_argument('command', choices=[
        'worker', 'beat', 'flower', 'status', 'purge', 'shutdown'
    ], help='Command to execute')
    
    parser.add_argument('--concurrency', type=int, default=2,
                       help='Number of worker processes (default: 2)')
    parser.add_argument('--loglevel', default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                       help='Logging level (default: INFO)')
    parser.add_argument('--queue', default='default',
                       help='Queue name for purge command (default: default)')
    parser.add_argument('--scheduler', 
                       choices=['celery.beat:PersistentScheduler', 'celery.beat:Scheduler'],
                       default='celery.beat:PersistentScheduler',
                       help='Beat scheduler (default: PersistentScheduler)')
    
    args = parser.parse_args()
    
    try:
        if args.command == 'worker':
            start_worker(args.concurrency, args.loglevel)
        elif args.command == 'beat':
            start_beat(args.scheduler)
        elif args.command == 'flower':
            start_flower()
        elif args.command == 'status':
            status()
        elif args.command == 'purge':
            purge_queue(args.queue)
        elif args.command == 'shutdown':
            shutdown()
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()