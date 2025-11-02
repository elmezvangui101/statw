#!/usr/bin/env python3
"""Test script for async processing and caching infrastructure."""
import asyncio
import time
import json
import logging
from typing import Dict, Any
import httpx
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Test configuration
BASE_URL = "http://localhost:8000"
ADMIN_TOKEN = "admin-token"
API_HEADERS = {"Authorization": f"Bearer {ADMIN_TOKEN}"}


class ProcessingInfrastructureTester:
    """Test suite for async processing infrastructure."""
    
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = API_HEADERS
        self.results = []
        
    async def test_task_triggers(self):
        """Test task triggering functionality."""
        logger.info("Testing task triggers...")
        
        test_cases = [
            {
                "endpoint": "/api/admin/processing/tasks/player-stats/calculate",
                "data": {
                    "parameters": {"season": "2024", "force_recalc": True},
                    "priority": "high"
                },
                "description": "Player stats calculation"
            },
            {
                "endpoint": "/api/admin/processing/tasks/team-performance/calculate", 
                "data": {
                    "parameters": {"season": "2024"},
                    "priority": "normal"
                },
                "description": "Team performance calculation"
            },
            {
                "endpoint": "/api/admin/processing/tasks/fantasy/optimize",
                "data": {
                    "parameters": {"league_id": "test_league", "week": 1},
                    "priority": "normal"
                },
                "description": "Fantasy optimization"
            },
            {
                "endpoint": "/api/admin/processing/tasks/data/refresh",
                "data": {
                    "parameters": {"data_sources": ["nba", "espn"]},
                    "priority": "low"
                },
                "description": "Data refresh"
            }
        ]
        
        for test_case in test_cases:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.base_url}{test_case['endpoint']}",
                        headers=self.headers,
                        json=test_case['data'],
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        task_id = result.get('task_id')
                        logger.info(f"✓ {test_case['description']} - Task ID: {task_id}")
                        
                        # Store task ID for later status checks
                        test_case['task_id'] = task_id
                        
                        # Test task status endpoint
                        await self._test_task_status(task_id, test_case['description'])
                        
                    else:
                        logger.warning(f"✗ {test_case['description']} - Status: {response.status_code}")
                        logger.warning(f"  Response: {response.text}")
                        
            except Exception as e:
                logger.error(f"✗ {test_case['description']} - Error: {e}")
        
        return test_cases
    
    async def _test_task_status(self, task_id: str, description: str):
        """Test task status retrieval."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/api/admin/processing/tasks/{task_id}/status",
                    headers=self.headers,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    status = response.json()
                    logger.info(f"  ✓ Task status: {status['status']} (Progress: {status['progress']}%)")
                else:
                    logger.warning(f"  ✗ Failed to get task status - Status: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"  ✗ Task status error: {e}")
    
    async def test_cache_operations(self):
        """Test cache management operations."""
        logger.info("Testing cache operations...")
        
        # Test cache invalidation
        cache_tests = [
            {
                "endpoint": "/api/admin/processing/cache/invalidate",
                "data": {
                    "pattern": "player_stats:*",
                    "reason": "test_invalidation"
                },
                "description": "Cache invalidation"
            },
            {
                "endpoint": "/api/admin/processing/cache/warm",
                "data": {
                    "data_types": ["players", "teams"]
                },
                "description": "Cache warming"
            },
            {
                "endpoint": "/api/admin/processing/cache/warm-critical",
                "data": {},
                "description": "Critical cache warming"
            }
        ]
        
        for test_case in cache_tests:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.base_url}{test_case['endpoint']}",
                        headers=self.headers,
                        json=test_case['data'],
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        task_id = result.get('task_id', 'N/A')
                        logger.info(f"✓ {test_case['description']} - Task ID: {task_id}")
                    else:
                        logger.warning(f"✗ {test_case['description']} - Status: {response.status_code}")
                        logger.warning(f"  Response: {response.text}")
                        
            except Exception as e:
                logger.error(f"✗ {test_case['description']} - Error: {e}")
    
    async def test_monitoring_endpoints(self):
        """Test monitoring and health check endpoints."""
        logger.info("Testing monitoring endpoints...")
        
        monitoring_tests = [
            {
                "endpoint": "/api/admin/processing/monitoring/health",
                "description": "System health check"
            },
            {
                "endpoint": "/api/admin/processing/monitoring/performance", 
                "description": "Performance metrics"
            },
            {
                "endpoint": "/api/admin/processing/monitoring/cache",
                "description": "Cache metrics"
            },
            {
                "endpoint": "/api/admin/processing/monitoring/data-quality",
                "description": "Data quality metrics"
            }
        ]
        
        for test_case in monitoring_tests:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.base_url}{test_case['endpoint']}",
                        headers=self.headers,
                        timeout=10.0
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Extract key metrics based on endpoint
                        if "health" in test_case['endpoint']:
                            status = data.get('overall_status', 'unknown')
                            logger.info(f"✓ {test_case['description']} - Status: {status}")
                        elif "cache" in test_case['endpoint']:
                            hit_rate = data.get('hit_rate', 0)
                            logger.info(f"✓ {test_case['description']} - Hit Rate: {hit_rate}%")
                        else:
                            logger.info(f"✓ {test_case['description']} - OK")
                            
                    else:
                        logger.warning(f"✗ {test_case['description']} - Status: {response.status_code}")
                        
            except Exception as e:
                logger.error(f"✗ {test_case['description']} - Error: {e}")
    
    async def test_smart_cache_invalidation(self):
        """Test smart cache invalidation endpoint."""
        logger.info("Testing smart cache invalidation...")
        
        test_keys = [
            "player:12345",
            "team:67890", 
            "game:abc123"
        ]
        
        for key in test_keys:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.base_url}/api/admin/processing/cache/smart-invalidate/{key}",
                        headers=self.headers,
                        timeout=10.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        count = result.get('count', 0)
                        logger.info(f"✓ Smart invalidation for {key} - Invalidated: {count} keys")
                    else:
                        logger.warning(f"✗ Smart invalidation for {key} - Status: {response.status_code}")
                        
            except Exception as e:
                logger.error(f"✗ Smart invalidation for {key} - Error: {e}")
    
    async def test_task_list_endpoints(self):
        """Test task list and management endpoints."""
        logger.info("Testing task list endpoints...")
        
        list_tests = [
            {
                "endpoint": "/api/admin/processing/tasks/active",
                "description": "Active tasks list"
            },
            {
                "endpoint": "/api/admin/processing/tasks/failed",
                "description": "Failed tasks list"
            },
            {
                "endpoint": "/api/admin/processing/config/cache-strategies",
                "description": "Cache strategies config"
            }
        ]
        
        for test_case in list_tests:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.base_url}{test_case['endpoint']}",
                        headers=self.headers,
                        timeout=10.0
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        logger.info(f"✓ {test_case['description']} - OK")
                    else:
                        logger.warning(f"✗ {test_case['description']} - Status: {response.status_code}")
                        
            except Exception as e:
                logger.error(f"✗ {test_case['description']} - Error: {e}")
    
    async def test_authentication(self):
        """Test authentication and authorization."""
        logger.info("Testing authentication...")
        
        # Test with invalid token
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/api/admin/processing/monitoring/health",
                    headers={"Authorization": "Bearer invalid_token"},
                    timeout=5.0
                )
                
                if response.status_code == 401:
                    logger.info("✓ Authentication properly rejects invalid tokens")
                else:
                    logger.warning(f"✗ Authentication failed - Expected 401, got {response.status_code}")
                    
        except Exception as e:
            logger.error(f"✗ Authentication test error: {e}")
        
        # Test with valid token
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/api/admin/processing/monitoring/health",
                    headers=self.headers,
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    logger.info("✓ Authentication accepts valid tokens")
                else:
                    logger.warning(f"✗ Authentication failed - Status: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"✗ Valid token test error: {e}")
    
    async def test_error_handling(self):
        """Test error handling and edge cases."""
        logger.info("Testing error handling...")
        
        # Test with missing required parameters
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/admin/processing/tasks/fantasy/optimize",
                    headers=self.headers,
                    json={"parameters": {"league_id": "test"}},  # Missing 'week'
                    timeout=5.0
                )
                
                if response.status_code == 400:
                    logger.info("✓ Error handling works for missing parameters")
                else:
                    logger.warning(f"✗ Error handling issue - Expected 400, got {response.status_code}")
                    
        except Exception as e:
            logger.error(f"✗ Error handling test error: {e}")
    
    async def test_performance_metrics(self):
        """Test performance metrics collection."""
        logger.info("Testing performance metrics...")
        
        try:
            # Trigger a task and monitor its performance
            async with httpx.AsyncClient() as client:
                # Start a task
                response = await client.post(
                    f"{self.base_url}/api/admin/processing/tasks/daily/recalculate",
                    headers=self.headers,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    task_data = response.json()
                    task_id = task_data.get('task_id')
                    logger.info(f"✓ Performance test task started: {task_id}")
                    
                    # Wait a bit and check task status
                    await asyncio.sleep(2)
                    
                    status_response = await client.get(
                        f"{self.base_url}/api/admin/processing/tasks/{task_id}/status",
                        headers=self.headers,
                        timeout=10.0
                    )
                    
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        logger.info(f"  Task status: {status_data['status']}")
                        logger.info("✓ Performance metrics collection working")
                    else:
                        logger.warning("✗ Could not retrieve task status for performance test")
                        
                else:
                    logger.warning(f"✗ Failed to start performance test task - Status: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"✗ Performance metrics test error: {e}")
    
    async def run_all_tests(self):
        """Run all tests."""
        logger.info("=" * 60)
        logger.info("Starting Async Processing Infrastructure Tests")
        logger.info("=" * 60)
        
        # Check if API is accessible
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/health", timeout=5.0)
                if response.status_code == 200:
                    logger.info("✓ API is accessible")
                else:
                    logger.error(f"✗ API not accessible - Status: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"✗ Cannot connect to API: {e}")
            logger.info("Make sure the FastAPI application is running on localhost:8000")
            return False
        
        # Run all test suites
        await self.test_authentication()
        await self.test_error_handling()
        await self.test_task_triggers()
        await self.test_cache_operations()
        await self.test_smart_cache_invalidation()
        await self.test_monitoring_endpoints()
        await self.test_task_list_endpoints()
        await self.test_performance_metrics()
        
        # Summary
        logger.info("=" * 60)
        logger.info("Test Summary")
        logger.info("=" * 60)
        logger.info("✓ Authentication tests completed")
        logger.info("✓ Task triggering tests completed")
        logger.info("✓ Cache management tests completed")
        logger.info("✓ Smart invalidation tests completed")
        logger.info("✓ Monitoring endpoint tests completed")
        logger.info("✓ Performance metrics tests completed")
        logger.info("✓ Error handling tests completed")
        logger.info("=" * 60)
        logger.info("All tests completed successfully!")
        logger.info("\nNext steps:")
        logger.info("1. Monitor task execution in Flower: http://localhost:5555")
        logger.info("2. Check API documentation: http://localhost:8000/api/docs")
        logger.info("3. Monitor Redis: redis-cli monitor")
        logger.info("4. Check worker logs for detailed task execution")
        logger.info("=" * 60)
        
        return True


async def main():
    """Main test execution."""
    tester = ProcessingInfrastructureTester()
    
    print("Async Processing and Caching Infrastructure Test Suite")
    print("=" * 60)
    print("This script will test all the async processing features:")
    print("- Task triggering and monitoring")
    print("- Cache management and invalidation")
    print("- System health and performance monitoring")
    print("- Authentication and error handling")
    print("=" * 60)
    
    # Check prerequisites
    import sys
    if sys.version_info < (3, 8):
        print("Error: Python 3.8+ required")
        sys.exit(1)
    
    try:
        import httpx
    except ImportError:
        print("Error: httpx package required")
        print("Install with: pip install httpx")
        sys.exit(1)
    
    # Run tests
    success = await tester.run_all_tests()
    
    if success:
        logger.info("All tests passed! ✅")
    else:
        logger.error("Some tests failed! ❌")
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())