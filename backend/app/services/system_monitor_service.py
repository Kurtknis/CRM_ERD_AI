"""
Enterprise System Monitoring Service
Comprehensive health monitoring for BurgerPOS Enterprise CRM
"""

import psutil
import time
import os
from datetime import datetime, timedelta
from flask import current_app
from sqlalchemy import text
from app import db, socketio_service
import logging

logger = logging.getLogger(__name__)

class SystemMonitorService:
    """Enterprise-grade system health monitoring"""
    
    def __init__(self):
        self.start_time = datetime.utcnow()
        self.health_cache = {}
        self.cache_timeout = 30  # seconds
    
    def get_system_health(self):
        """Get comprehensive system health status"""
        try:
            # Check cache first
            cache_key = 'system_health'
            if cache_key in self.health_cache:
                cached_data, cached_time = self.health_cache[cache_key]
                if (datetime.utcnow() - cached_time).seconds < self.cache_timeout:
                    return cached_data
            
            # Wrap each component in try/except so one failure doesn't crash everything
            health_data = {
                'timestamp': datetime.utcnow().isoformat(),
                'uptime': self._get_uptime(),
                'environment': os.getenv('FLASK_ENV', 'development'),
                'status': 'healthy'
            }
            
            # Safely get each component
            try:
                health_data['database'] = self._get_database_health()
            except Exception as e:
                logger.error(f"Database health check failed: {str(e)}")
                health_data['database'] = {'status': 'error', 'error': str(e)}
            
            try:
                health_data['websocket'] = self._get_websocket_health()
            except Exception as e:
                logger.error(f"WebSocket health check failed: {str(e)}")
                health_data['websocket'] = {'status': 'error', 'error': str(e)}
            
            try:
                health_data['memory'] = self._get_memory_usage()
            except Exception as e:
                logger.error(f"Memory health check failed: {str(e)}")
                health_data['memory'] = {'status': 'error', 'error': str(e)}
            
            try:
                health_data['branches'] = self._get_branch_stats()
            except Exception as e:
                logger.error(f"Branch stats check failed: {str(e)}")
                health_data['branches'] = {'status': 'error', 'error': str(e)}
            
            try:
                health_data['users'] = self._get_user_stats()
            except Exception as e:
                logger.error(f"User stats check failed: {str(e)}")
                health_data['users'] = {'status': 'error', 'error': str(e)}
            
            try:
                health_data['performance'] = self._get_performance_metrics()
            except Exception as e:
                logger.error(f"Performance metrics check failed: {str(e)}")
                health_data['performance'] = {'status': 'error', 'error': str(e), 'avg_response_time': 0}
            
            try:
                health_data['system'] = self._get_system_info()
            except Exception as e:
                logger.error(f"System info check failed: {str(e)}")
                health_data['system'] = {'status': 'error', 'error': str(e)}
            
            # Determine overall status with safe dictionary access
            critical_issues = []
            warning_issues = []
            
            if health_data.get('database', {}).get('status') != 'healthy':
                critical_issues.append('Database connection issues')
            
            if health_data.get('memory', {}).get('usage_percent', 0) > 90:
                critical_issues.append('High memory usage')
            elif health_data.get('memory', {}).get('usage_percent', 0) > 80:
                warning_issues.append('Elevated memory usage')
            
            if health_data.get('performance', {}).get('avg_response_time', 0) > 2000:  # 2 seconds
                warning_issues.append('High response times')
            
            if critical_issues:
                health_data['status'] = 'critical'
                health_data['issues'] = critical_issues
            elif warning_issues:
                health_data['status'] = 'warning'
                health_data['issues'] = warning_issues
            
            # Cache the result
            self.health_cache[cache_key] = (health_data, datetime.utcnow())
            
            return health_data
            
        except Exception as e:
            logger.error(f"System health check error: {str(e)}")
            return {
                'status': 'degraded',
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e),
                'uptime': self._get_uptime()
            }
    
    def _get_uptime(self):
        """Calculate system uptime"""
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
    
    def _get_database_health(self):
        """Get database connection health"""
        try:
            start_time = time.time()
            
            # Test basic connectivity
            result = db.session.execute(text('SELECT 1'))
            result.fetchone()
            
            response_time = (time.time() - start_time) * 1000  # milliseconds
            
            # Get connection pool info
            pool_status = self._get_db_pool_status()
            
            # Get table counts
            table_stats = self._get_table_stats()
            
            return {
                'status': 'healthy',
                'response_time_ms': round(response_time, 2),
                'connection_pool': pool_status,
                'tables': table_stats,
                'last_check': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Database health check error: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'last_check': datetime.utcnow().isoformat()
            }
    
    def _get_db_pool_status(self):
        """Get database connection pool status"""
        try:
            engine = db.engine
            pool = engine.pool
            
            return {
                'size': pool.size(),
                'checked_in': pool.checkedin(),
                'checked_out': pool.checkedout(),
                'overflow': pool.overflow(),
                'invalid': pool.invalid()
            }
        except Exception:
            return {'status': 'unavailable'}
    
    def _get_table_stats(self):
        """Get basic table statistics"""
        try:
            tables = {
                'users': 'users',
                'branches': 'branches',
                'products': 'products',
                'sales': 'sales',
                'inventory_movements': 'inventory_movements',
                'purchase_requests': 'purchase_requests'
            }
            
            stats = {}
            for name, table in tables.items():
                try:
                    result = db.session.execute(text(f'SELECT COUNT(*) FROM {table}'))
                    count = result.fetchone()[0]
                    stats[name] = count
                except Exception:
                    stats[name] = 'unavailable'
            
            return stats
            
        except Exception:
            return {'status': 'unavailable'}
    
    def _get_websocket_health(self):
        """Get WebSocket/SocketIO health"""
        try:
            if not socketio_service or not socketio_service.socketio:
                return {
                    'status': 'disabled',
                    'message': 'SocketIO not initialized'
                }
            
            connected_users = socketio_service.get_connected_users_count()
            
            return {
                'status': 'healthy',
                'connected_users': connected_users,
                'server_running': True,
                'last_check': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'last_check': datetime.utcnow().isoformat()
            }
    
    def _get_memory_usage(self):
        """Get memory usage statistics"""
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            
            # System memory
            system_memory = psutil.virtual_memory()
            
            return {
                'process': {
                    'rss_mb': round(memory_info.rss / 1024 / 1024, 2),
                    'vms_mb': round(memory_info.vms / 1024 / 1024, 2),
                    'percent': round(process.memory_percent(), 2)
                },
                'system': {
                    'total_gb': round(system_memory.total / 1024 / 1024 / 1024, 2),
                    'available_gb': round(system_memory.available / 1024 / 1024 / 1024, 2),
                    'used_gb': round(system_memory.used / 1024 / 1024 / 1024, 2),
                    'usage_percent': system_memory.percent
                },
                'usage_percent': system_memory.percent
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _get_branch_stats(self):
        """Get branch statistics"""
        try:
            from app.models.branch import Branch
            
            total_branches = Branch.query.count()
            active_branches = Branch.query.filter_by(is_active=True).count()
            
            # Get recent activity per branch
            branch_activity = []
            for branch in Branch.query.filter_by(is_active=True).limit(5).all():
                recent_sales = db.session.execute(text(
                    'SELECT COUNT(*) FROM sales WHERE branch_id = :branch_id AND created_at >= :time'
                ), {
                    'branch_id': branch.id,
                    'time': datetime.utcnow() - timedelta(hours=24)
                }).fetchone()[0]
                
                branch_activity.append({
                    'id': branch.id,
                    'name': branch.name,
                    'code': branch.code,
                    'recent_sales_24h': recent_sales
                })
            
            return {
                'total': total_branches,
                'active': active_branches,
                'inactive': total_branches - active_branches,
                'recent_activity': branch_activity
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _get_user_stats(self):
        """Get user statistics"""
        try:
            from app.models.user import User
            from app.models.employee import Employee
            
            total_users = User.query.count()
            active_users = User.query.filter_by(is_active=True).count()
            
            # Users by role
            role_stats = {}
            for role in ['admin', 'manager', 'cashier', 'finance', 'procurement']:
                count = User.query.filter_by(role=role, is_active=True).count()
                role_stats[role] = count
            
            # Recent logins (last 24 hours)
            recent_logins = db.session.execute(text(
                'SELECT COUNT(DISTINCT user_id) FROM audit_logs WHERE action = :action AND created_at >= :time'
            ), {
                'action': 'login',
                'time': datetime.utcnow() - timedelta(hours=24)
            }).fetchone()[0]
            
            return {
                'total': total_users,
                'active': active_users,
                'inactive': total_users - active_users,
                'by_role': role_stats,
                'recent_logins_24h': recent_logins
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _get_performance_metrics(self):
        """Get performance metrics"""
        try:
            # Simulate response time measurement
            start_time = time.time()
            db.session.execute(text('SELECT 1'))
            db_response_time = (time.time() - start_time) * 1000
            
            # Get recent API response times from audit logs
            # Note: audit_logs table does not have completed_at column, so use default
            recent_api_times = 0
            try:
                result = db.session.execute(text(
                    'SELECT COUNT(*) as count FROM audit_logs WHERE action LIKE :pattern AND created_at >= :time'
                ), {
                    'pattern': 'api_%',
                    'time': datetime.utcnow() - timedelta(hours=1)
                }).fetchone()
                # Default to 0 since we can't calculate actual response time from audit logs
                recent_api_times = 0 if not result else 0
            except Exception:
                recent_api_times = 0
            
            return {
                'db_response_time_ms': round(db_response_time, 2),
                'avg_api_response_time_ms': round(recent_api_times, 2),
                'avg_response_time': round(db_response_time, 2),
                'cache_hit_ratio': 0.85,  # Placeholder - would need Redis integration
                'last_check': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Performance metrics check error: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'db_response_time_ms': 0,
                'avg_api_response_time_ms': 0,
                'avg_response_time': 0,
                'cache_hit_ratio': 0,
                'last_check': datetime.utcnow().isoformat()
            }
    
    def _get_system_info(self):
        """Get system information"""
        try:
            return {
                'python_version': os.sys.version,
                'platform': os.name,
                'cpu_count': psutil.cpu_count(),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'disk_usage': self._get_disk_usage(),
                'load_average': os.getloadavg() if hasattr(os, 'getloadavg') else None
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _get_disk_usage(self):
        """Get disk usage statistics"""
        try:
            disk = psutil.disk_usage('/')
            return {
                'total_gb': round(disk.total / 1024 / 1024 / 1024, 2),
                'used_gb': round(disk.used / 1024 / 1024 / 1024, 2),
                'free_gb': round(disk.free / 1024 / 1024 / 1024, 2),
                'usage_percent': disk.percent
            }
        except Exception:
            return {'status': 'unavailable'}
    
    def get_component_health(self, component):
        """Get health status for specific component"""
        health_map = {
            'database': self._get_database_health,
            'websocket': self._get_websocket_health,
            'memory': self._get_memory_usage,
            'branches': self._get_branch_stats,
            'users': self._get_user_stats,
            'performance': self._get_performance_metrics
        }
        
        if component in health_map:
            return health_map[component]()
        else:
            return {'status': 'unknown', 'error': f'Unknown component: {component}'}
    
    def clear_cache(self):
        """Clear health monitoring cache"""
        self.health_cache.clear()
    
    def get_health_summary(self):
        """Get simplified health summary for dashboard"""
        full_health = self.get_system_health()
        
        return {
            'status': full_health.get('status', 'unknown'),
            'uptime': full_health.get('uptime', {}).get('formatted', 'unknown'),
            'database_status': full_health.get('database', {}).get('status', 'unknown'),
            'websocket_status': full_health.get('websocket', {}).get('status', 'unknown'),
            'memory_usage': full_health.get('memory', {}).get('usage_percent', 0),
            'active_branches': full_health.get('branches', {}).get('active', 0),
            'active_users': full_health.get('users', {}).get('active', 0),
            'connected_users': full_health.get('websocket', {}).get('connected_users', 0),
            'issues': full_health.get('issues', []),
            'timestamp': full_health.get('timestamp', datetime.utcnow().isoformat())
        }

# Global monitor instance
system_monitor = SystemMonitorService()
