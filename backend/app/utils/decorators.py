"""
Enterprise Authentication Middleware for Flask Backend
Production-ready decorators using Flask-JWT-Extended v4.5.x
Compatible with Flask 2.3.x and Python 3.11+
"""

import functools
import logging
from typing import Callable, List, Optional, Union, Any, Dict
from flask import request, jsonify, current_app, g
from flask_jwt_extended import (
    verify_jwt_in_request, 
    get_jwt_identity, 
    get_jwt,
    create_access_token,
    create_refresh_token,
    jwt_required,
    current_user
)
from werkzeug.exceptions import HTTPException
from app.utils.api_response import fail
from app.models.user import User
from app.models.employee import Employee

logger = logging.getLogger(__name__)

class AuthenticationError(Exception):
    """Custom authentication error for better error handling"""
    def __init__(self, message: str, code: str = "AUTH_ERROR", status_code: int = 401):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)

class AuthorizationError(Exception):
    """Custom authorization error for better error handling"""
    def __init__(self, message: str, code: str = "AUTHZ_ERROR", status_code: int = 403):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)

def role_required(roles: Union[str, List[str]], require_all: bool = False):
    """
    Role-based access control decorator for Flask routes.
    
    Uses Flask-JWT-Extended v4.5.x with modern JWT verification.
    
    Args:
        roles: Single role (str) or list of roles required
        require_all: If True, user must have ALL roles. If False, user needs ANY role.
    
    Usage:
        @role_required('admin')
        def admin_only_route():
            return {'message': 'Admin access granted'}
        
        @role_required(['admin', 'manager'])
        def admin_or_manager_route():
            return {'message': 'Admin or Manager access granted'}
        
        @role_required(['admin', 'manager'], require_all=True)
        def admin_and_manager_route():
            return {'message': 'Admin AND Manager access required'}
    
    Returns:
        JSON error response if access denied or authentication fails
    """
    def decorator(f: Callable) -> Callable:
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Modern JWT verification with v4.5.x syntax
                verify_jwt_in_request()
                
                # Get current user identity using v4.5.x API
                current_user_id = get_jwt_identity()
                if not current_user_id:
                    logger.warning("JWT verification failed - no identity found")
                    raise AuthenticationError(
                        "Authentication required",
                        code="AUTH_REQUIRED",
                        status_code=401
                    )
                
                # Get user from database with error handling
                try:
                    user = User.query.filter_by(id=current_user_id).first()
                    if not user:
                        logger.warning(f"User not found in database: {current_user_id}")
                        raise AuthenticationError(
                            "User not found",
                            code="USER_NOT_FOUND",
                            status_code=401
                        )
                except Exception as db_error:
                    logger.error(f"Database error during user lookup: {str(db_error)}")
                    raise AuthenticationError(
                        "Authentication system error",
                        code="DB_ERROR",
                        status_code=500
                    )
                
                # Check if user is active
                if not user.is_active:
                    logger.warning(f"Inactive user attempted access: {user.username}")
                    raise AuthorizationError(
                        "Account is inactive",
                        code="ACCOUNT_INACTIVE",
                        status_code=403
                    )
                
                # Normalize roles to list for consistent processing
                if isinstance(roles, str):
                    required_roles = [roles]
                else:
                    required_roles = roles
                
                # Enhanced role validation with detailed logging
                role_validation_result = _validate_user_roles(user, required_roles, require_all)
                
                if not role_validation_result['valid']:
                    logger.warning(
                        f"Role validation failed for user {user.username} ({user.role}): "
                        f"required={required_roles}, require_all={require_all}, "
                        f"reason={role_validation_result['reason']}"
                    )
                    raise AuthorizationError(
                        role_validation_result['message'],
                        code="INSUFFICIENT_PERMISSIONS",
                        status_code=403
                    )
                
                # Add user and employee to Flask global context (g) for better access
                g.current_user = user
                request.current_user = user
                
                # Add employee info if available with error handling
                try:
                    employee = Employee.query.filter_by(user_id=user.id).first()
                    if employee:
                        g.current_employee = employee
                        request.current_employee = employee
                except Exception as emp_error:
                    logger.warning(f"Employee lookup failed for user {user.id}: {str(emp_error)}")
                    # Continue without employee info - non-critical
                
                logger.debug(f"Role-based access granted: {user.username} ({user.role})")
                return f(*args, **kwargs)
                
            except AuthenticationError as auth_error:
                # Handle custom authentication errors
                logger.warning(f"Authentication error: {auth_error.message} (code: {auth_error.code})")
                return fail(
                    message=auth_error.message,
                    code=auth_error.code,
                    status_code=auth_error.status_code
                ), auth_error.status_code
                
            except AuthorizationError as authz_error:
                # Handle custom authorization errors
                logger.warning(f"Authorization error: {authz_error.message} (code: {authz_error.code})")
                return fail(
                    message=authz_error.message,
                    code=authz_error.code,
                    details={
                        "required_roles": roles if isinstance(roles, list) else [roles],
                        "user_role": getattr(g.current_user, 'role', 'unknown') if hasattr(g, 'current_user') else 'unknown'
                    },
                    status_code=authz_error.status_code
                ), authz_error.status_code
                
            except Exception as e:
                # Handle JWT specific errors with modern v4.5.x error messages
                error_message = str(e)
                logger.error(f"Unexpected authentication error: {error_message}")
                
                # Map common JWT errors to appropriate responses
                if "No authorization header" in error_message or "Missing Authorization Header" in error_message:
                    return fail(
                        message="Authorization header required",
                        code="AUTH_HEADER_REQUIRED",
                        status_code=401
                    ), 401
                elif "Token has expired" in error_message:
                    return fail(
                        message="Token has expired",
                        code="TOKEN_EXPIRED",
                        details={"refresh_required": True},
                        status_code=401
                    ), 401
                elif "Not enough segments" in error_message or "Invalid header string" in error_message:
                    return fail(
                        message="Invalid token format",
                        code="INVALID_TOKEN",
                        status_code=401
                    ), 401
                elif "Invalid audience" in error_message:
                    return fail(
                        message="Invalid token audience",
                        code="INVALID_AUDIENCE",
                        status_code=401
                    ), 401
                elif "Invalid issuer" in error_message:
                    return fail(
                        message="Invalid token issuer",
                        code="INVALID_ISSUER",
                        status_code=401
                    ), 401
                else:
                    return fail(
                        message="Authentication error",
                        code="AUTH_ERROR",
                        details={"error": error_message},
                        status_code=401
                    ), 401
        
        return decorated_function
    return decorator

def _validate_user_roles(user: User, required_roles: List[str], require_all: bool) -> Dict[str, Any]:
    """
    Helper function to validate user roles with detailed feedback.
    
    Args:
        user: User object from database
        required_roles: List of required roles
        require_all: Whether all roles are required (AND) or any role is sufficient (OR)
    
    Returns:
        Dictionary with validation result and reason
    """
    if require_all:
        # User must have ALL required roles
        missing_roles = [role for role in required_roles if role != user.role]
        if missing_roles:
            return {
                'valid': False,
                'message': f"Missing required roles: {', '.join(missing_roles)}",
                'reason': f"User role '{user.role}' missing: {missing_roles}",
                'missing_roles': missing_roles
            }
    else:
        # User needs ANY of the required roles
        if user.role not in required_roles:
            return {
                'valid': False,
                'message': f"Access denied. Required roles: {', '.join(required_roles)}",
                'reason': f"User role '{user.role}' not in allowed roles: {required_roles}",
                'allowed_roles': required_roles,
                'user_role': user.role
            }
    
    return {
        'valid': True,
        'message': "Role validation successful",
        'reason': "User has required permissions"
    }

def admin_required(f: Callable) -> Callable:
    """
    Shortcut decorator for admin-only routes using modern JWT.
    
    Args:
        f: Flask route function
    
    Usage:
        @admin_required
        def admin_dashboard():
            return {'message': 'Admin dashboard'}
    """
    return role_required('admin')(f)

def manager_or_admin_required(f: Callable) -> Callable:
    """
    Shortcut decorator for manager or admin routes.
    
    Args:
        f: Flask route function
    
    Usage:
        @manager_or_admin_required
        def management_dashboard():
            return {'message': 'Management dashboard'}
    """
    return role_required(['admin', 'manager'])(f)

def finance_or_admin_required(f: Callable) -> Callable:
    """
    Shortcut decorator for finance or admin routes.
    
    Args:
        f: Flask route function
    
    Usage:
        @finance_or_admin_required
        def financial_reports():
            return {'message': 'Financial reports'}
    """
    return role_required(['admin', 'finance'])(f)

def procurement_or_admin_required(f: Callable) -> Callable:
    """
    Shortcut decorator for procurement or admin routes.
    
    Args:
        f: Flask route function
    
    Usage:
        @procurement_or_admin_required
        def procurement_dashboard():
            return {'message': 'Procurement dashboard'}
    """
    return role_required(['admin', 'procurement'])(f)

def optional_auth(f: Callable) -> Callable:
    """
    Optional authentication decorator using modern Flask-JWT-Extended v4.5.x.
    Allows access without authentication but provides user info if token is present.
    
    Args:
        f: Flask route function
    
    Usage:
        @optional_auth
        def public_endpoint():
            if hasattr(request, 'current_user'):
                return {'message': f'Hello {request.current_user.username}'}
            else:
                return {'message': 'Hello guest'}
    """
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # Modern optional JWT verification with v4.5.x syntax
            verify_jwt_in_request(optional=True)
            
            current_user_id = get_jwt_identity()
            if current_user_id:
                try:
                    user = User.query.filter_by(id=current_user_id).first()
                    if user and user.is_active:
                        g.current_user = user
                        request.current_user = user
                        
                        # Add employee info if available
                        try:
                            employee = Employee.query.filter_by(user_id=user.id).first()
                            if employee:
                                g.current_employee = employee
                                request.current_employee = employee
                        except Exception as emp_error:
                            logger.debug(f"Employee lookup failed for optional auth: {str(emp_error)}")
                except Exception as user_error:
                    logger.debug(f"User lookup failed for optional auth: {str(user_error)}")
            
            return f(*args, **kwargs)
            
        except Exception as e:
            # Log but don't fail - this is optional auth
            logger.debug(f"Optional authentication failed: {str(e)}")
            return f(*args, **kwargs)
    
    return decorated_function

def branch_access_required(f: Callable) -> Callable:
    """
    Decorator to ensure user has access to requested branch.
    Works with role_required decorator and uses modern JWT.
    
    Args:
        f: Flask route function
    
    Usage:
        @role_required(['admin', 'manager'])
        @branch_access_required
        def branch_data(branch_id):
            return {'message': 'Branch data access granted'}
    """
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # Ensure user is authenticated (should be handled by role_required)
            if not hasattr(g, 'current_user') and not hasattr(request, 'current_user'):
                return fail(
                    message="Authentication required",
                    code="AUTH_REQUIRED",
                    status_code=401
                ), 401
            
            user = getattr(g, 'current_user', None) or getattr(request, 'current_user', None)
            if not user:
                return fail(
                    message="User context not available",
                    code="USER_CONTEXT_MISSING",
                    status_code=401
                ), 401
            
            # Extract branch_id from multiple sources with validation
            branch_id = (
                kwargs.get('branch_id') or 
                request.args.get('branch_id', type=int) or 
                (request.get_json(silent=True) or {}).get('branch_id')
            )
            
            if not branch_id:
                return fail(
                    message="Branch ID required",
                    code="BRANCH_ID_REQUIRED",
                    details={"provided_params": list(kwargs.keys()), "query_params": dict(request.args)},
                    status_code=400
                ), 400
            
            # Convert to int for consistent comparison
            try:
                branch_id = int(branch_id)
            except (ValueError, TypeError):
                return fail(
                    message="Invalid branch ID format",
                    code="INVALID_BRANCH_ID",
                    details={"branch_id": str(branch_id)},
                    status_code=400
                ), 400
            
            # Enhanced branch access validation
            access_result = _validate_branch_access(user, branch_id)
            
            if not access_result['allowed']:
                logger.warning(
                    f"Branch access denied: user {user.username} ({user.role}) "
                    f"to branch {branch_id}: {access_result['reason']}"
                )
                return fail(
                    message=access_result['message'],
                    code=access_result['code'],
                    details=access_result.get('details', {}),
                    status_code=403
                ), 403
            
            # Add branch context to request
            g.requested_branch_id = branch_id
            request.requested_branch_id = branch_id
            
            logger.debug(f"Branch access granted: {user.username} ({user.role}) to branch {branch_id}")
            return f(*args, **kwargs)
            
        except Exception as e:
            logger.error(f"Branch access validation error: {str(e)}")
            return fail(
                message="Branch access validation failed",
                code="BRANCH_ACCESS_ERROR",
                details={"error": str(e)},
                status_code=500
            ), 500
    
    return decorated_function

def _validate_branch_access(user: User, branch_id: int) -> Dict[str, Any]:
    """
    Helper function to validate branch access with detailed feedback.
    
    Args:
        user: User object from database
        branch_id: Branch ID to validate access for
    
    Returns:
        Dictionary with access result and reason
    """
    # Admin can access all branches
    if user.role == 'admin':
        return {
            'allowed': True,
            'message': "Admin has full branch access",
            'code': "ADMIN_ACCESS"
        }
    
    # Get employee information for branch-based validation
    employee = getattr(g, 'current_employee', None) or getattr(request, 'current_employee', None)
    
    if not employee:
        return {
            'allowed': False,
            'message': "Employee record not found for branch validation",
            'code': "EMPLOYEE_NOT_FOUND",
            'details': {"user_role": user.role, "user_id": user.id}
        }
    
    # Role-based branch access logic
    if user.role == 'manager':
        # Manager can access their own branch and managed branches
        if employee.branch_id == branch_id:
            return {
                'allowed': True,
                'message': "Manager access to own branch",
                'code': "OWN_BRANCH_ACCESS"
            }
        elif (employee.is_branch_manager and 
              hasattr(employee, 'managed_branch_ids') and 
              branch_id in employee.managed_branch_ids):
            return {
                'allowed': True,
                'message': "Manager access to managed branch",
                'code': "MANAGED_BRANCH_ACCESS"
            }
        else:
            return {
                'allowed': False,
                'message': "Manager cannot access this branch",
                'code': "BRANCH_ACCESS_DENIED",
                'details': {
                    "requested_branch": branch_id,
                    "own_branch": employee.branch_id,
                    "managed_branches": getattr(employee, 'managed_branch_ids', [])
                }
            }
    
    elif user.role in ['finance', 'procurement']:
        # Finance and procurement can access all branches for analysis
        return {
            'allowed': True,
            'message': f"{user.role.title()} has cross-branch access",
            'code': "CROSS_BRANCH_ACCESS"
        }
    
    elif user.role == 'cashier':
        # Cashier can only access their own branch
        if employee.branch_id == branch_id:
            return {
                'allowed': True,
                'message': "Cashier access to own branch",
                'code': "OWN_BRANCH_ACCESS"
            }
        else:
            return {
                'allowed': False,
                'message': "Cashier can only access their own branch",
                'code': "BRANCH_ACCESS_DENIED",
                'details': {
                    "requested_branch": branch_id,
                    "own_branch": employee.branch_id
                }
            }
    
    # Default deny for unknown roles
    return {
        'allowed': False,
        'message': f"Unknown role '{user.role}' for branch access",
        'code': "UNKNOWN_ROLE",
        'details': {"user_role": user.role, "branch_id": branch_id}
    }

def rate_limit(limit: int = 100, window: int = 60):
    """
    Rate limiting decorator (basic implementation).
    In production, use Redis-based rate limiting.
    
    Args:
        limit: Maximum number of requests
        window: Time window in seconds
    
    Usage:
        @rate_limit(limit=10, window=60)  # 10 requests per minute
        def api_endpoint():
            return {'message': 'Rate limited endpoint'}
    """
    def decorator(f: Callable) -> Callable:
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            # Basic in-memory rate limiting (not production-ready)
            # In production, use Redis or similar
            client_ip = request.remote_addr
            endpoint = request.endpoint
            
            # This is a placeholder - implement proper rate limiting in production
            logger.debug(f"Rate limit check: {client_ip} -> {endpoint} ({limit}/{window}s)")
            
            # TODO: Implement Redis-based rate limiting
            # Example Redis logic:
            # key = f"rate_limit:{client_ip}:{endpoint}"
            # current_count = redis_client.incr(key)
            # redis_client.expire(key, window)
            # if current_count > limit:
            #     return fail("Rate limit exceeded", code="RATE_LIMIT_EXCEEDED", status_code=429)
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def validate_json(schema: Optional[Dict[str, type]] = None):
    """
    JSON validation decorator with enhanced error handling.
    
    Args:
        schema: Dictionary defining required fields and their types
    
    Usage:
        @validate_json({'name': str, 'email': str})
        def create_user():
            return {'message': 'User created'}
    """
    def decorator(f: Callable) -> Callable:
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Check Content-Type header
                if not request.is_json:
                    return fail(
                        message="JSON content required",
                        code="INVALID_CONTENT_TYPE",
                        details={"content_type": request.content_type},
                        status_code=400
                    ), 400
                
                # Parse JSON with error handling
                try:
                    data = request.get_json()
                except Exception as json_error:
                    return fail(
                        message="Invalid JSON format",
                        code="INVALID_JSON",
                        details={"error": str(json_error)},
                        status_code=400
                    ), 400
                
                if not data:
                    return fail(
                        message="JSON body is required",
                        code="EMPTY_JSON",
                        status_code=400
                    ), 400
                
                # Enhanced validation if schema provided
                if schema:
                    validation_result = _validate_json_schema(data, schema)
                    if not validation_result['valid']:
                        return fail(
                            message="JSON validation failed",
                            code="VALIDATION_ERROR",
                            details=validation_result,
                            status_code=400
                        ), 400
                
                # Add validated data to request context
                g.validated_json = data
                request.validated_json = data
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"JSON validation error: {str(e)}")
                return fail(
                    message="JSON validation error",
                    code="VALIDATION_ERROR",
                    details={"error": str(e)},
                    status_code=400
                ), 400
        
        return decorated_function
    return decorator

def _validate_json_schema(data: Dict[str, Any], schema: Dict[str, type]) -> Dict[str, Any]:
    """
    Helper function to validate JSON schema with detailed feedback.
    
    Args:
        data: JSON data to validate
        schema: Schema definition dictionary
    
    Returns:
        Dictionary with validation result and details
    """
    errors = []
    warnings = []
    
    for field, expected_type in schema.items():
        # Check required fields
        if field not in data:
            errors.append(f"Missing required field: {field}")
            continue
        
        # Check field types
        value = data[field]
        if not isinstance(value, expected_type):
            errors.append(f"Field '{field}' must be of type {expected_type.__name__}, got {type(value).__name__}")
        else:
            # Additional type-specific validations
            if expected_type == str and not value.strip():
                warnings.append(f"Field '{field}' is empty string")
            elif expected_type == int and value < 0:
                warnings.append(f"Field '{field}' should be non-negative")
    
    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings,
        'schema': schema
    }

def log_requests(f: Callable) -> Callable:
    """
    Request logging decorator for debugging and monitoring.
    
    Args:
        f: Flask route function
    
    Usage:
        @log_requests
        def api_endpoint():
            return {'message': 'Logged endpoint'}
    """
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = None
        user = getattr(g, 'current_user', None) or getattr(request, 'current_user', None)
        username = user.username if user else 'anonymous'
        
        # Enhanced request logging
        request_info = {
            'method': request.method,
            'path': request.path,
            'query_params': dict(request.args),
            'user': username,
            'ip': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', 'Unknown'),
            'content_length': request.content_length
        }
        
        logger.info(f"API Request: {request.method} {request.path} by {username} from {request.remote_addr}")
        
        try:
            # Measure execution time if available
            if hasattr(current_app, 'before_request'):
                start_time = current_app.timer() if hasattr(current_app, 'timer') else None
            
            response = f(*args, **kwargs)
            
            if start_time:
                duration = (current_app.timer() - start_time) if hasattr(current_app, 'timer') else 0
                logger.info(f"API Response: {request.path} completed in {duration:.3f}s")
            
            # Log response info
            logger.debug(f"API Response: {request.method} {request.path} - Success")
            return response
            
        except Exception as e:
            error_info = {
                'error': str(e),
                'traceback': logger.exception if hasattr(logger, 'exception') else str(e),
                'request': request_info
            }
            
            logger.error(
                f"API Error: {request.method} {request.path} by {username} - {str(e)}",
                extra=error_info
            )
            raise
    
    return decorated_function

def cache_response(timeout: int = 300):
    """
    Simple response caching decorator.
    In production, use Redis or Memcached.
    
    Args:
        timeout: Cache timeout in seconds
    
    Usage:
        @cache_response(timeout=60)  # Cache for 1 minute
        def expensive_operation():
            return {'data': 'computed data'}
    """
    def decorator(f: Callable) -> Callable:
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            # This is a placeholder - implement proper caching in production
            cache_key = f"{request.endpoint}:{request.args}"
            logger.debug(f"Cache check: {cache_key} (timeout: {timeout}s)")
            
            # TODO: Implement Redis-based caching
            # Example Redis logic:
            # cached_response = redis_client.get(cache_key)
            # if cached_response:
            #     return json.loads(cached_response)
            # response = f(*args, **kwargs)
            # redis_client.setex(cache_key, timeout, json.dumps(response))
            # return response
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator
