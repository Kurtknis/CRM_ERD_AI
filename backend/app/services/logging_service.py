"""
Enterprise Logging Service
Centralized logging with rotation, structured data, and observability
"""

import logging
import logging.handlers
import json
import traceback
from datetime import datetime
from flask import request, g
from functools import wraps
from app import db
from app.models import AuditLog
import os

class EnterpriseLogger:
    """Enterprise-grade logging service with structured output"""
    
    def __init__(self, app=None):
        self.app = app
        self.loggers = {}
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize logging service with Flask app"""
        self.app = app
        
        # Create logs directory if it doesn't exist
        log_dir = app.config.get('LOG_DIR', 'logs')
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # Configure different loggers for different components
        self._setup_request_logger(log_dir)
        self._setup_auth_logger(log_dir)
        self._setup_finance_logger(log_dir)
        self._setup_inventory_logger(log_dir)
        self._setup_procurement_logger(log_dir)
        self._setup_socket_logger(log_dir)
        self._setup_export_logger(log_dir)
        self._setup_error_logger(log_dir)
        
        # Setup request logging middleware
        app.before_request(self._before_request)
        app.after_request(self._after_request)
        app.teardown_appcontext(self._teardown_request)
    
    def _setup_request_logger(self, log_dir):
        """Setup request logger with rotation"""
        self.loggers['request'] = logging.getLogger('burgerpos.request')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'requests.log'),
            maxBytes=50*1024*1024,  # 50MB
            backupCount=10
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['request'].addHandler(handler)
        self.loggers['request'].setLevel(logging.INFO)
    
    def _setup_auth_logger(self, log_dir):
        """Setup authentication logger"""
        self.loggers['auth'] = logging.getLogger('burgerpos.auth')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'auth.log'),
            maxBytes=20*1024*1024,  # 20MB
            backupCount=5
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['auth'].addHandler(handler)
        self.loggers['auth'].setLevel(logging.INFO)
    
    def _setup_finance_logger(self, log_dir):
        """Setup finance logger"""
        self.loggers['finance'] = logging.getLogger('burgerpos.finance')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'finance.log'),
            maxBytes=30*1024*1024,  # 30MB
            backupCount=8
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['finance'].addHandler(handler)
        self.loggers['finance'].setLevel(logging.INFO)
    
    def _setup_inventory_logger(self, log_dir):
        """Setup inventory logger"""
        self.loggers['inventory'] = logging.getLogger('burgerpos.inventory')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'inventory.log'),
            maxBytes=30*1024*1024,  # 30MB
            backupCount=8
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['inventory'].addHandler(handler)
        self.loggers['inventory'].setLevel(logging.INFO)
    
    def _setup_procurement_logger(self, log_dir):
        """Setup procurement logger"""
        self.loggers['procurement'] = logging.getLogger('burgerpos.procurement')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'procurement.log'),
            maxBytes=25*1024*1024,  # 25MB
            backupCount=6
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['procurement'].addHandler(handler)
        self.loggers['procurement'].setLevel(logging.INFO)
    
    def _setup_socket_logger(self, log_dir):
        """Setup SocketIO logger"""
        self.loggers['socket'] = logging.getLogger('burgerpos.socket')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'socket.log'),
            maxBytes=20*1024*1024,  # 20MB
            backupCount=5
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['socket'].addHandler(handler)
        self.loggers['socket'].setLevel(logging.INFO)
    
    def _setup_export_logger(self, log_dir):
        """Setup export logger"""
        self.loggers['export'] = logging.getLogger('burgerpos.export')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'export.log'),
            maxBytes=15*1024*1024,  # 15MB
            backupCount=4
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['export'].addHandler(handler)
        self.loggers['export'].setLevel(logging.INFO)
    
    def _setup_error_logger(self, log_dir):
        """Setup error logger"""
        self.loggers['error'] = logging.getLogger('burgerpos.error')
        handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, 'errors.log'),
            maxBytes=40*1024*1024,  # 40MB
            backupCount=10
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s\n%(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.loggers['error'].addHandler(handler)
        self.loggers['error'].setLevel(logging.ERROR)
    
    def _before_request(self):
        """Log request start"""
        g.start_time = datetime.utcnow()
        g.request_id = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{id(request)}"
        
        # Log request details
        log_data = {
            'request_id': g.request_id,
            'method': request.method,
            'url': request.url,
            'remote_addr': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', ''),
            'content_length': request.content_length or 0,
            'start_time': g.start_time.isoformat()
        }
        
        self.loggers['request'].info(json.dumps(log_data))
    
    def _after_request(self, response):
        """Log request completion"""
        if hasattr(g, 'start_time') and hasattr(g, 'request_id'):
            end_time = datetime.utcnow()
            duration = (end_time - g.start_time).total_seconds()
            
            log_data = {
                'request_id': g.request_id,
                'method': request.method,
                'url': request.url,
                'status_code': response.status_code,
                'duration_ms': round(duration * 1000, 2),
                'response_size': len(response.get_data()) if hasattr(response, 'get_data') else 0,
                'end_time': end_time.isoformat()
            }
            
            self.loggers['request'].info(json.dumps(log_data))
        
        return response
    
    def _teardown_request(self, exception):
        """Log request teardown and any exceptions"""
        if exception:
            self.log_error('request_exception', exception, {
                'request_id': getattr(g, 'request_id', 'unknown'),
                'url': request.url if request else 'unknown',
                'method': request.method if request else 'unknown'
            })
    
    def log_auth(self, action, user_id=None, details=None):
        """Log authentication events"""
        log_data = {
            'action': action,
            'user_id': user_id,
            'ip_address': request.remote_addr if request else 'unknown',
            'user_agent': request.headers.get('User-Agent', '') if request else '',
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self.loggers['auth'].info(json.dumps(log_data))
    
    def log_finance(self, action, amount=None, transaction_type=None, branch_id=None, details=None):
        """Log finance events"""
        log_data = {
            'action': action,
            'amount': float(amount) if amount else None,
            'transaction_type': transaction_type,
            'branch_id': branch_id,
            'user_id': getattr(g, 'user_id', None),
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self.loggers['finance'].info(json.dumps(log_data))
    
    def log_inventory(self, action, product_id=None, quantity=None, branch_id=None, details=None):
        """Log inventory events"""
        log_data = {
            'action': action,
            'product_id': product_id,
            'quantity': quantity,
            'branch_id': branch_id,
            'user_id': getattr(g, 'user_id', None),
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self.loggers['inventory'].info(json.dumps(log_data))
    
    def log_procurement(self, action, document_type=None, document_number=None, branch_id=None, details=None):
        """Log procurement events"""
        log_data = {
            'action': action,
            'document_type': document_type,
            'document_number': document_number,
            'branch_id': branch_id,
            'user_id': getattr(g, 'user_id', None),
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self.loggers['procurement'].info(json.dumps(log_data))
    
    def log_socket_event(self, event_type, room=None, user_id=None, details=None):
        """Log SocketIO events"""
        log_data = {
            'event_type': event_type,
            'room': room,
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self.loggers['socket'].info(json.dumps(log_data))
    
    def log_export(self, export_type, user_id=None, branch_id=None, file_size=None, details=None):
        """Log export events"""
        log_data = {
            'export_type': export_type,
            'user_id': user_id,
            'branch_id': branch_id,
            'file_size': file_size,
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self.loggers['export'].info(json.dumps(log_data))
    
    def log_error(self, error_type, error, context=None):
        """Log errors with full context"""
        log_data = {
            'error_type': error_type,
            'error_message': str(error),
            'error_class': error.__class__.__name__,
            'traceback': traceback.format_exc(),
            'context': context or {},
            'timestamp': datetime.utcnow().isoformat(),
            'request_id': getattr(g, 'request_id', None),
            'url': request.url if request else 'unknown',
            'method': request.method if request else 'unknown',
            'user_id': getattr(g, 'user_id', None)
        }
        
        self.loggers['error'].error(json.dumps(log_data))
    
    def get_logger(self, logger_name):
        """Get specific logger by name"""
        return self.loggers.get(logger_name, logging.getLogger('burgerpos.default'))
    
    def get_log_stats(self):
        """Get logging statistics"""
        stats = {}
        
        for name, logger in self.loggers.items():
            try:
                # Get file size for each log file
                for handler in logger.handlers:
                    if hasattr(handler, 'baseFilename'):
                        file_size = os.path.getsize(handler.baseFilename)
                        stats[name] = {
                            'file_size_bytes': file_size,
                            'file_size_mb': round(file_size / (1024 * 1024), 2),
                            'file_path': handler.baseFilename
                        }
                        break
            except Exception:
                stats[name] = {'error': 'Unable to get stats'}
        
        return stats

# Decorators for automatic logging
def log_action(action_type, logger_name='request'):
    """Decorator to automatically log function calls"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = enterprise_logger.get_logger(logger_name)
            start_time = datetime.utcnow()
            
            try:
                result = func(*args, **kwargs)
                end_time = datetime.utcnow()
                duration = (end_time - start_time).total_seconds()
                
                log_data = {
                    'action': action_type,
                    'function': func.__name__,
                    'duration_ms': round(duration * 1000, 2),
                    'status': 'success',
                    'timestamp': start_time.isoformat()
                }
                
                logger.info(json.dumps(log_data))
                return result
                
            except Exception as e:
                end_time = datetime.utcnow()
                duration = (end_time - start_time).total_seconds()
                
                log_data = {
                    'action': action_type,
                    'function': func.__name__,
                    'duration_ms': round(duration * 1000, 2),
                    'status': 'error',
                    'error': str(e),
                    'timestamp': start_time.isoformat()
                }
                
                logger.error(json.dumps(log_data))
                raise
        
        return wrapper
    return decorator

def log_audit(action, resource_type, resource_id=None, changes=None):
    """Decorator to automatically log audit trail"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            from flask_jwt_extended import get_jwt_identity
            
            user_id = None
            try:
                user_id = get_jwt_identity()
            except:
                pass
            
            start_time = datetime.utcnow()
            
            try:
                result = func(*args, **kwargs)
                
                # Create audit log entry
                audit_log = AuditLog(
                    user_id=user_id,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    changes=changes or {},
                    ip_address=request.remote_addr if request else None,
                    user_agent=request.headers.get('User-Agent') if request else None,
                    branch_id=getattr(g, 'branch_id', None),
                    created_at=start_time
                )
                
                db.session.add(audit_log)
                db.session.commit()
                
                return result
                
            except Exception as e:
                # Log error but don't fail the request
                enterprise_logger.log_error('audit_error', e, {
                    'action': action,
                    'resource_type': resource_type,
                    'resource_id': resource_id
                })
                raise
        
        return wrapper
    return decorator

# Global enterprise logger instance
enterprise_logger = EnterpriseLogger()
