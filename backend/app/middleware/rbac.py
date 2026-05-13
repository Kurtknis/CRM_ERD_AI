"""
Enterprise Role-Based Access Control (RBAC) Middleware
Production-grade permission system with audit logging
"""

from functools import wraps
from flask import jsonify, request, current_app
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models import User, AuditLog
from app import db
import traceback

# Role hierarchy and permissions matrix
ROLE_PERMISSIONS = {
    'admin': {
        'modules': ['dashboard', 'pos', 'inventory', 'finance', 'employees', 
                   'procurement', 'analytics', 'audit', 'reports'],
        'actions': ['create', 'read', 'update', 'delete', 'approve', 'export'],
        'description': 'Full system access'
    },
    'manager': {
        'modules': ['dashboard', 'analytics', 'employees', 'procurement', 
                   'reports', 'inventory'],
        'actions': ['read', 'update', 'approve', 'export'],
        'description': 'Management and oversight'
    },
    'cashier': {
        'modules': ['pos', 'sales_history'],
        'actions': ['create', 'read'],
        'description': 'POS operations only'
    },
    'finance': {
        'modules': ['finance', 'analytics', 'reports', 'dashboard'],
        'actions': ['create', 'read', 'update', 'export'],
        'description': 'Financial management'
    },
    'procurement': {
        'modules': ['procurement', 'inventory', 'dashboard'],
        'actions': ['create', 'read', 'update'],
        'description': 'Procurement and inventory'
    }
}


def get_current_user():
    """
    Safely retrieve current authenticated user
    Returns: (User object, error message)
    """
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return None, "No user identity in token"
        
        user = User.query.get(user_id)
        if not user:
            return None, "User not found"
        
        if not user.is_active:
            return None, "User account is inactive"
        
        return user, None
        
    except Exception as e:
        current_app.logger.error(f"Error getting current user: {str(e)}")
        return None, str(e)


def audit_access_denied(user_id, required_roles, endpoint, reason):
    """
    Audit denied access attempts for security monitoring
    """
    try:
        audit_log = AuditLog(
            user_id=user_id,
            action='access_denied',
            entity_type='rbac',
            description=f"Access denied to {endpoint}. Required roles: {required_roles}. Reason: {reason}",
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f"Failed to audit access denial: {str(e)}")
        db.session.rollback()


def standardized_403_response(message="Insufficient permissions", code="FORBIDDEN"):
    """
    Standardized 403 Forbidden response format
    """
    return jsonify({
        'success': False,
        'code': code,
        'error': message
    }), 403


def role_required(allowed_roles):
    """
    Decorator to enforce role-based access control
    
    Usage:
        @role_required(['admin', 'manager'])
        def my_endpoint():
            pass
    
    Args:
        allowed_roles: List of role names that can access the endpoint
    
    Returns:
        Decorated function with RBAC enforcement
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                # Verify JWT token
                verify_jwt_in_request()
                
                # Get current user
                user, error = get_current_user()
                
                if error:
                    current_app.logger.warning(f"RBAC: User retrieval failed - {error}")
                    return standardized_403_response(f"Authentication error: {error}")
                
                # Check if user role is in allowed roles
                if user.role not in allowed_roles:
                    current_app.logger.warning(
                        f"RBAC: Access denied for user {user.username} ({user.role}) "
                        f"to {request.endpoint}. Required: {allowed_roles}"
                    )
                    
                    # Audit the denial
                    audit_access_denied(
                        user.id,
                        allowed_roles,
                        request.endpoint,
                        f"User role '{user.role}' not in allowed roles"
                    )
                    
                    return standardized_403_response(
                        f"Access denied. Required roles: {', '.join(allowed_roles)}"
                    )
                
                # Log successful access for audit trail
                current_app.logger.debug(
                    f"RBAC: Access granted for user {user.username} ({user.role}) "
                    f"to {request.endpoint}"
                )
                
                # Execute the protected function
                return fn(*args, **kwargs)
                
            except Exception as e:
                current_app.logger.error(f"RBAC: Unexpected error - {str(e)}")
                current_app.logger.error(traceback.format_exc())
                return standardized_403_response("Access control error")
        
        return wrapper
    return decorator


def admin_required(fn):
    """
    Decorator to restrict access to admin users only
    
    Usage:
        @admin_required
        def admin_only_endpoint():
            pass
    """
    return role_required(['admin'])(fn)


def manager_or_admin_required(fn):
    """
    Decorator for manager and admin access
    """
    return role_required(['admin', 'manager'])(fn)


def finance_required(fn):
    """
    Decorator for finance and admin access
    """
    return role_required(['admin', 'finance'])(fn)


def has_permission(user, module, action=None):
    """
    Check if user has permission for a specific module/action
    
    Args:
        user: User object
        module: Module name (e.g., 'finance', 'procurement')
        action: Optional action (e.g., 'create', 'delete')
    
    Returns:
        Boolean indicating permission status
    """
    if not user or not user.role:
        return False
    
    role_perms = ROLE_PERMISSIONS.get(user.role, {})
    
    # Check module access
    if module not in role_perms.get('modules', []):
        return False
    
    # Check action permission if specified
    if action and action not in role_perms.get('actions', []):
        return False
    
    return True


def get_user_permissions(user):
    """
    Get all permissions for a user
    
    Returns:
        Dictionary with modules and actions
    """
    if not user or not user.role:
        return {'modules': [], 'actions': []}
    
    return ROLE_PERMISSIONS.get(user.role, {'modules': [], 'actions': []})


def permission_required(module, action=None):
    """
    Decorator to check specific module/action permissions
    
    Usage:
        @permission_required('finance', 'export')
        def export_financial_report():
            pass
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request()
                user, error = get_current_user()
                
                if error:
                    return standardized_403_response(f"Authentication error: {error}")
                
                if not has_permission(user, module, action):
                    audit_access_denied(
                        user.id,
                        [module],
                        request.endpoint,
                        f"Missing permission for module '{module}' action '{action}'"
                    )
                    
                    return standardized_403_response(
                        f"Access denied. Required permission: {module}" + 
                        (f" ({action})" if action else "")
                    )
                
                return fn(*args, **kwargs)
                
            except Exception as e:
                current_app.logger.error(f"Permission check error: {str(e)}")
                return standardized_403_response("Permission check failed")
        
        return wrapper
    return decorator
