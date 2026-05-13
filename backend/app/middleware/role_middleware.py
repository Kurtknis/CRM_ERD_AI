from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models import User


def role_required(allowed_roles):
    """Decorator to restrict access to users with specific roles."""
    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user_id = get_jwt_identity()
            user = User.query.get(user_id)

            if not user:
                return jsonify({'error': 'User not found'}), 404

            if not user.is_active:
                return jsonify({'error': 'Account is inactive'}), 403

            if user.role not in allowed_roles:
                return jsonify({
                    'error': 'Insufficient permissions',
                    'required_roles': allowed_roles,
                    'your_role': user.role
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator


def admin_required(fn):
    """Shortcut decorator for admin-only routes."""
    return role_required('admin')(fn)


def manager_required(fn):
    """Shortcut decorator for manager+admin routes."""
    return role_required(['admin', 'manager'])(fn)


def cashier_required(fn):
    """Shortcut decorator for cashier+manager+admin routes."""
    return role_required(['admin', 'manager', 'cashier'])(fn)
