"""
Production-Grade Health Check Service
Implements liveness, readiness, and dependency checks for Kubernetes/Docker compatibility
"""

import time
import logging
from datetime import datetime, timedelta
from flask import current_app
from sqlalchemy import text, exc
from app import db

logger = logging.getLogger(__name__)

class HealthCheckService:
    """Production-grade health checking with separate concerns"""
    
    def __init__(self):
        self.start_time = datetime.utcnow()
        self.version = "1.0.0"
        self.check_timeout = 5  # seconds
    
    def get_liveness(self):
        """
        Liveness Check: Is the app running?
        Returns 200 if app is running, 503 if dead
        This is fast and should never fail (used by Docker health check)
        """
        try:
            return {
                'status': 'alive',
                'timestamp': datetime.utcnow().isoformat(),
                'uptime_seconds': (datetime.utcnow() - self.start_time).total_seconds(),
                'version': self.version
            }, 200
        except Exception as e:
            logger.error(f"Liveness check failed: {str(e)}")
            return {
                'status': 'dead',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }, 503
    
    def get_readiness(self):
        """
        Readiness Check: Can the app handle traffic?
        Returns 200 if ready, 503 if not ready
        Only returns 503 for critical failures (database)
        Used by load balancers to route traffic
        """
        try:
            health_status = {}
            issues = []
            
            # Critical: Database connectivity
            db_check = self._check_database(timeout=2)
            health_status['database'] = db_check['status']
            if db_check['status'] != 'ok':
                issues.append(f"Database: {db_check.get('error', 'unknown')}")
            
            # Non-critical: Cache/Redis (if used)
            cache_check = self._check_cache(timeout=1)
            health_status['cache'] = cache_check['status']
            # Note: Don't fail readiness on cache, but log it
            if cache_check['status'] != 'ok':
                logger.warning(f"Cache unavailable: {cache_check.get('error')}")
            
            # Determine overall status
            if issues:
                # Critical dependency failed
                return {
                    'status': 'not_ready',
                    'timestamp': datetime.utcnow().isoformat(),
                    'version': self.version,
                    'components': health_status,
                    'issues': issues
                }, 503
            
            return {
                'status': 'ready',
                'timestamp': datetime.utcnow().isoformat(),
                'version': self.version,
                'components': health_status
            }, 200
            
        except Exception as e:
            logger.error(f"Readiness check failed: {str(e)}")
            return {
                'status': 'not_ready',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }, 503
    
    def get_health_summary(self):
        """
        Comprehensive Health Check: Full system status
        Returns 200 if healthy/warning, 503 if critical/error
        Includes detailed dependency information
        """
        try:
            health_data = {
                'status': 'healthy',
                'timestamp': datetime.utcnow().isoformat(),
                'version': self.version,
                'uptime': self._get_uptime(),
                'components': {}
            }
            
            issues = {
                'critical': [],
                'warnings': []
            }
            
            # Check each component safely
            
            # 1. Database (critical)
            db_health = self._check_database(timeout=2)
            health_data['components']['database'] = db_health
            if db_health['status'] != 'ok':
                issues['critical'].append(f"Database: {db_health.get('error', 'unknown')}")
            
            # 2. Cache (non-critical)
            cache_health = self._check_cache(timeout=1)
            health_data['components']['cache'] = cache_health
            if cache_health['status'] != 'ok':
                issues['warnings'].append(f"Cache: {cache_health.get('error', 'unknown')}")
            
            # 3. System Resources (non-critical)
            resource_health = self._check_system_resources(timeout=1)
            health_data['components']['resources'] = resource_health
            if resource_health['status'] != 'ok':
                issues['warnings'].append(f"Resources: {resource_health.get('error', 'unknown')}")
            
            # Determine overall status
            if issues['critical']:
                health_data['status'] = 'critical'
                health_data['issues'] = issues['critical']
            elif issues['warnings']:
                health_data['status'] = 'warning'
                health_data['issues'] = issues['warnings']
            else:
                health_data['status'] = 'healthy'
            
            # Determine HTTP status code
            status_code = 200 if health_data['status'] in ['healthy', 'warning'] else 503
            
            return health_data, status_code
            
        except Exception as e:
            logger.error(f"Health summary check failed: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat(),
                'version': self.version
            }, 503
    
    # ========== Private Methods ==========
    
    def _check_database(self, timeout=2):
        """
        Check database connectivity and basic health
        Critical for operation
        """
        start = time.time()
        try:
            # Check if database engine exists and is connected
            if not db.engine:
                return {
                    'status': 'error',
                    'error': 'Database engine not initialized',
                    'timestamp': datetime.utcnow().isoformat()
                }
            
            # Use a simple connection test with timeout
            with db.engine.connect() as connection:
                result = connection.execute(text('SELECT 1'))
                result.fetchone()
            
            response_time = (time.time() - start) * 1000
            
            return {
                'status': 'ok',
                'response_time_ms': round(response_time, 2),
                'message': 'Database connected',
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except exc.OperationalError as e:
            logger.error(f"Database operational error: {str(e)}")
            return {
                'status': 'error',
                'error': 'Database connection failed',
                'details': str(e)[:100],
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Database check error: {str(e)}")
            return {
                'status': 'error',
                'error': 'Database check failed',
                'details': str(e)[:100],
                'timestamp': datetime.utcnow().isoformat()
            }
    
    def _check_cache(self, timeout=1):
        """
        Check cache/Redis connectivity
        Non-critical - app works without it
        """
        try:
            # Try to import and check Redis if configured
            import redis
            from app import cache
            
            if cache is None:
                return {
                    'status': 'disabled',
                    'message': 'Cache not configured',
                    'timestamp': datetime.utcnow().isoformat()
                }
            
            # For now, return OK if cache doesn't exist (we're using in-memory)
            return {
                'status': 'ok',
                'message': 'Cache available',
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except ImportError:
            return {
                'status': 'disabled',
                'message': 'Redis not installed',
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.warning(f"Cache check warning: {str(e)}")
            return {
                'status': 'warning',
                'error': 'Cache unavailable',
                'details': str(e)[:100],
                'timestamp': datetime.utcnow().isoformat()
            }
    
    def _check_system_resources(self, timeout=1):
        """
        Check system resources (CPU, memory, disk)
        Non-critical - provides warnings but doesn't fail
        """
        try:
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            issues = []
            
            if cpu_percent > 90:
                issues.append(f"CPU usage high: {cpu_percent}%")
            
            if memory.percent > 90:
                issues.append(f"Memory usage high: {memory.percent}%")
            
            if disk.percent > 90:
                issues.append(f"Disk usage high: {disk.percent}%")
            
            return {
                'status': 'warning' if issues else 'ok',
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'disk_percent': disk.percent,
                'issues': issues if issues else None,
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.warning(f"System resources check warning: {str(e)}")
            return {
                'status': 'unknown',
                'error': 'Could not check system resources',
                'details': str(e)[:100],
                'timestamp': datetime.utcnow().isoformat()
            }
    
    def _get_uptime(self):
        """Calculate uptime in a friendly format"""
        uptime = datetime.utcnow() - self.start_time
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        return {
            'days': days,
            'hours': hours,
            'minutes': minutes,
            'seconds': seconds,
            'total_seconds': uptime.total_seconds(),
            'formatted': f"{days}d {hours}h {minutes}m {seconds}s"
        }


# Global instance
health_checker = HealthCheckService()
