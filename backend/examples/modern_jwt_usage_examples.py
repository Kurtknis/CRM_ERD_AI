"""
Modern Flask-JWT-Extended v4.5.x Usage Examples
Production-ready authentication and authorization patterns for BurgerPOS Enterprise CRM
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
    current_user
)
from app.utils.decorators import (
    role_required,
    admin_required,
    manager_or_admin_required,
    finance_or_admin_required,
    procurement_or_admin_required,
    optional_auth,
    branch_access_required,
    validate_json,
    rate_limit,
    log_requests,
    cache_response
)
from app.utils.api_response import success, fail
from app.models.user import User
from app.models.employee import Employee

# Create example blueprint
modern_auth_bp = Blueprint('modern_auth', __name__)

# ============================================================================
# AUTHENTICATION EXAMPLES
# ============================================================================

@modern_auth_bp.route('/login', methods=['POST'])
@validate_json({
    'username': str,
    'password': str,
    'remember_me': bool
})
@rate_limit(limit=5, window=300)  # 5 login attempts per 5 minutes
@log_requests
def login():
    """
    Modern login endpoint using Flask-JWT-Extended v4.5.x
    
    Returns both access and refresh tokens for enhanced security
    """
    try:
        data = request.validated_json
        username = data['username']
        password = data['password']
        remember_me = data.get('remember_me', False)
        
        # Authenticate user (implement your authentication logic)
        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            return fail(
                message="Invalid username or password",
                code="INVALID_CREDENTIALS",
                status_code=401
            ), 401
        
        if not user.is_active:
            return fail(
                message="Account is inactive",
                code="ACCOUNT_INACTIVE",
                status_code=403
            ), 403
        
        # Create tokens using v4.5.x API
        additional_claims = {
            'role': user.role,
            'branch_id': getattr(user.employee, 'branch_id', None)
        }
        
        access_token = create_access_token(
            identity=user.id,
            additional_claims=additional_claims,
            expires_delta=None if remember_me else timedelta(hours=1)
        )
        
        refresh_token = create_refresh_token(identity=user.id)
        
        return success(
            data={
                'access_token': access_token,
                'refresh_token': refresh_token,
                'token_type': 'Bearer',
                'expires_in': 3600 if not remember_me else None,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'role': user.role,
                    'email': user.email
                }
            },
            message="Login successful"
        )
        
    except Exception as e:
        return fail(
            message="Login failed",
            code="LOGIN_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

@modern_auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)  # Modern refresh token validation
@validate_json({'refresh_token': str})
@rate_limit(limit=3, window=300)
@log_requests
def refresh_token():
    """
    Modern token refresh endpoint using v4.5.x refresh token validation
    """
    try:
        data = request.validated_json
        current_user_id = get_jwt_identity()
        
        # Create new access token
        additional_claims = {
            'role': getattr(current_user, 'role', 'unknown'),
            'branch_id': getattr(current_user, 'branch_id', None)
        }
        
        new_access_token = create_access_token(
            identity=current_user_id,
            additional_claims=additional_claims
        )
        
        return success(
            data={
                'access_token': new_access_token,
                'token_type': 'Bearer',
                'expires_in': 3600
            },
            message="Token refreshed successfully"
        )
        
    except Exception as e:
        return fail(
            message="Token refresh failed",
            code="REFRESH_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

# ============================================================================
# ROLE-BASED ACCESS EXAMPLES
# ============================================================================

@modern_auth_bp.route('/admin/dashboard', methods=['GET'])
@admin_required
@log_requests
@cache_response(timeout=60)  # Cache for 1 minute
def admin_dashboard():
    """
    Admin-only dashboard using modern JWT
    """
    try:
        user = current_user  # v4.5.x current_user
        if not user:
            return fail(
                message="User context not available",
                code="USER_CONTEXT_MISSING",
                status_code=401
            ), 401
        
        return success(
            data={
                'dashboard_data': {
                    'total_users': User.query.count(),
                    'total_branches': Branch.query.count(),
                    'system_status': 'operational'
                },
                'user_info': {
                    'id': user.id,
                    'username': user.username,
                    'role': user.role
                }
            },
            message="Admin dashboard loaded"
        )
        
    except Exception as e:
        return fail(
            message="Dashboard loading failed",
            code="DASHBOARD_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

@modern_auth_bp.route('/management/reports', methods=['GET'])
@manager_or_admin_required
@branch_access_required
@validate_json({'report_type': str, 'date_range': dict})
@log_requests
@cache_response(timeout=300)  # Cache for 5 minutes
def management_reports():
    """
    Management reports with role-based and branch access control
    """
    try:
        user = current_user
        branch_id = request.requested_branch_id
        
        # Get validated JSON data
        data = request.validated_json
        report_type = data['report_type']
        date_range = data.get('date_range', {})
        
        # Generate report based on type
        if report_type == 'sales':
            report_data = generate_sales_report(branch_id, date_range)
        elif report_type == 'inventory':
            report_data = generate_inventory_report(branch_id, date_range)
        elif report_type == 'employees':
            report_data = generate_employee_report(branch_id, date_range)
        else:
            return fail(
                message="Invalid report type",
                code="INVALID_REPORT_TYPE",
                details={"allowed_types": ['sales', 'inventory', 'employees']},
                status_code=400
            ), 400
        
        return success(
            data={
                'report_type': report_type,
                'branch_id': branch_id,
                'date_range': date_range,
                'generated_at': datetime.utcnow().isoformat(),
                'report_data': report_data,
                'generated_by': {
                    'id': user.id,
                    'username': user.username,
                    'role': user.role
                }
            },
            message="Report generated successfully"
        )
        
    except Exception as e:
        return fail(
            message="Report generation failed",
            code="REPORT_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

@modern_auth_bp.route('/financial/summary', methods=['GET'])
@finance_or_admin_required
@branch_access_required
@rate_limit(limit=10, window=60)  # 10 requests per minute
@log_requests
@cache_response(timeout=1800)  # Cache for 30 minutes
def financial_summary():
    """
    Financial summary with role-based access and caching
    """
    try:
        user = current_user
        branch_id = request.requested_branch_id
        
        # Generate financial summary
        summary_data = {
            'total_revenue': calculate_total_revenue(branch_id),
            'total_expenses': calculate_total_expenses(branch_id),
            'net_profit': calculate_net_profit(branch_id),
            'transaction_count': count_transactions(branch_id),
            'period': 'Last 30 days'
        }
        
        return success(
            data={
                'branch_id': branch_id,
                'summary': summary_data,
                'accessed_by': {
                    'id': user.id,
                    'username': user.username,
                    'role': user.role
                }
            },
            message="Financial summary retrieved"
        )
        
    except Exception as e:
        return fail(
            message="Financial summary failed",
            code="FINANCIAL_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

# ============================================================================
# OPTIONAL AUTHENTICATION EXAMPLES
# ============================================================================

@modern_auth_bp.route('/public/data', methods=['GET'])
@optional_auth
@cache_response(timeout=600)  # Cache for 10 minutes
@log_requests
def public_data():
    """
    Public endpoint with optional authentication
    """
    try:
        # Check if user is authenticated
        if hasattr(request, 'current_user') and request.current_user:
            user = request.current_user
            return success(
                data={
                    'message': f'Welcome back, {user.username}!',
                    'authenticated': True,
                    'user_role': user.role,
                    'data': get_public_data_for_user(user)
                },
                message="Authenticated user data"
            )
        else:
            return success(
                data={
                    'message': 'Welcome, guest!',
                    'authenticated': False,
                    'data': get_public_data_for_guest()
                },
                message="Public data"
            )
        
    except Exception as e:
        return fail(
            message="Public data retrieval failed",
            code="PUBLIC_DATA_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

@modern_auth_bp.route('/user/profile', methods=['GET'])
@optional_auth
@log_requests
def user_profile():
    """
    User profile endpoint with optional authentication
    """
    try:
        if hasattr(request, 'current_user') and request.current_user:
            user = request.current_user
            employee = getattr(request, 'current_employee', None)
            
            profile_data = {
                'user_id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'is_active': user.is_active,
                'created_at': user.created_at.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None
            }
            
            if employee:
                profile_data.update({
                    'employee_id': employee.id,
                    'first_name': employee.first_name,
                    'last_name': employee.last_name,
                    'position': employee.position,
                    'department': employee.department,
                    'branch_id': employee.branch_id,
                    'hire_date': employee.hire_date.isoformat(),
                    'salary': float(employee.salary)
                })
            
            return success(
                data=profile_data,
                message="User profile retrieved"
            )
        else:
            return fail(
                message="Authentication required for profile access",
                code="AUTH_REQUIRED_FOR_PROFILE",
                status_code=401
            ), 401
        
    except Exception as e:
        return fail(
            message="Profile retrieval failed",
            code="PROFILE_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

# ============================================================================
# ADVANCED JWT EXAMPLES
# ============================================================================

@modern_auth_bp.route('/token/info', methods=['GET'])
@jwt_required()
@log_requests
def token_info():
    """
    Get detailed information about current JWT token
    """
    try:
        # Get full JWT data using v4.5.x API
        jwt_data = get_jwt()
        current_user_id = get_jwt_identity()
        
        return success(
            data={
                'jwt_data': jwt_data,
                'user_id': current_user_id,
                'token_info': {
                    'issued_at': jwt_data.get('iat'),
                    'expires_at': jwt_data.get('exp'),
                    'issuer': jwt_data.get('iss'),
                    'audience': jwt_data.get('aud'),
                    'algorithm': jwt_data.get('alg')
                }
            },
            message="Token information retrieved"
        )
        
    except Exception as e:
        return fail(
            message="Token info retrieval failed",
            code="TOKEN_INFO_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

@modern_auth_bp.route('/multi-role-access', methods=['GET'])
@role_required(['admin', 'manager'], require_all=True)  # User must have BOTH roles
@log_requests
def multi_role_access():
    """
    Example requiring multiple roles (AND logic)
    """
    try:
        user = current_user
        return success(
            data={
                'message': 'Access granted - user has both admin and manager roles',
                'user_info': {
                    'id': user.id,
                    'username': user.username,
                    'roles': ['admin', 'manager']
                }
            },
            message="Multi-role access successful"
        )
        
    except Exception as e:
        return fail(
            message="Multi-role access failed",
            code="MULTI_ROLE_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

# ============================================================================
# ERROR HANDLING EXAMPLES
# ============================================================================

@modern_auth_bp.route('/error-handling', methods=['GET'])
@jwt_required()
@log_requests
def error_handling_example():
    """
    Example of comprehensive error handling
    """
    try:
        user = current_user
        if not user:
            return fail(
                message="User context not available",
                code="USER_CONTEXT_MISSING",
                status_code=401
            ), 401
        
        # Simulate different types of errors
        error_type = request.args.get('type', 'none')
        
        if error_type == 'database':
            # Simulate database error
            raise Exception("Database connection failed")
        elif error_type == 'permission':
            # Simulate permission error
            return fail(
                message="Insufficient permissions",
                code="PERMISSION_DENIED",
                details={
                    "required_permission": "admin_access",
                    "user_role": user.role
                },
                status_code=403
            ), 403
        elif error_type == 'validation':
            # Simulate validation error
            return fail(
                message="Invalid input data",
                code="VALIDATION_ERROR",
                details={
                    "field": "email",
                    "error": "Invalid email format"
                },
                status_code=400
            ), 400
        else:
            return success(
                data={'message': 'No error simulated'},
                message="Request completed successfully"
            )
        
    except Exception as e:
        # Comprehensive error logging
        error_info = {
            'error_type': error_type,
            'error_message': str(e),
            'user_id': getattr(current_user, 'id', None) if hasattr(current_user, 'id') else None,
            'timestamp': datetime.utcnow().isoformat(),
            'traceback': traceback.format_exc() if 'traceback' in globals() else str(e)
        }
        
        return fail(
            message="Request failed",
            code="REQUEST_ERROR",
            details=error_info,
            status_code=500
        ), 500

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def generate_sales_report(branch_id: int, date_range: dict) -> dict:
    """Generate sales report data"""
    # Implement your sales report logic
    return {
        'total_sales': 1500,
        'total_revenue': 75000.00,
        'average_order_value': 50.00,
        'top_products': ['Burger', 'Fries', 'Soda'],
        'date_range': date_range
    }

def generate_inventory_report(branch_id: int, date_range: dict) -> dict:
    """Generate inventory report data"""
    # Implement your inventory report logic
    return {
        'total_products': 250,
        'total_value': 125000.00,
        'low_stock_items': 15,
        'out_of_stock_items': 3,
        'date_range': date_range
    }

def generate_employee_report(branch_id: int, date_range: dict) -> dict:
    """Generate employee report data"""
    # Implement your employee report logic
    return {
        'total_employees': 25,
        'active_employees': 23,
        'new_hires': 3,
        'departments': ['Kitchen', 'Service', 'Management'],
        'date_range': date_range
    }

def calculate_total_revenue(branch_id: int) -> float:
    """Calculate total revenue for branch"""
    # Implement your revenue calculation logic
    return 75000.00

def calculate_total_expenses(branch_id: int) -> float:
    """Calculate total expenses for branch"""
    # Implement your expense calculation logic
    return 45000.00

def calculate_net_profit(branch_id: int) -> float:
    """Calculate net profit for branch"""
    revenue = calculate_total_revenue(branch_id)
    expenses = calculate_total_expenses(branch_id)
    return revenue - expenses

def count_transactions(branch_id: int) -> int:
    """Count transactions for branch"""
    # Implement your transaction counting logic
    return 1500

def get_public_data_for_user(user) -> dict:
    """Get public data specific to authenticated user"""
    return {
        'featured_products': ['Burger', 'Fries', 'Soda'],
        'user_preferences': {
            'favorite_items': user.favorite_items if hasattr(user, 'favorite_items') else [],
            'dietary_restrictions': user.dietary_restrictions if hasattr(user, 'dietary_restrictions') else []
        }
    }

def get_public_data_for_guest() -> dict:
    """Get public data for unauthenticated users"""
    return {
        'featured_products': ['Burger', 'Fries', 'Soda'],
        'promotions': [
            {'name': 'Weekend Special', 'discount': '10%'},
            {'name': 'Happy Hour', 'discount': '15%'}
        ]
    }

# ============================================================================
# BEST PRACTICES EXAMPLES
# ============================================================================

@modern_auth_bp.route('/best-practice/auth', methods=['POST'])
@validate_json({
    'username': str,
    'password': str
})
@rate_limit(limit=5, window=300)
@log_requests
def best_practice_auth():
    """
    Example following authentication best practices
    """
    try:
        data = request.validated_json
        
        # 1. Input validation and sanitization
        username = sanitize_input(data['username'])
        password = data['password']
        
        # 2. Secure password checking
        user = User.query.filter_by(username=username).first()
        if not user or not verify_password_secure(password, user.password_hash):
            # Use constant-time comparison to prevent timing attacks
            return fail(
                message="Invalid credentials",
                code="INVALID_CREDENTIALS",
                status_code=401
            ), 401
        
        # 3. Account status check
        if not user.is_active:
            return fail(
                message="Account is disabled",
                code="ACCOUNT_DISABLED",
                status_code=403
            ), 403
        
        # 4. Create token with appropriate claims
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'role': user.role,
                'branch_id': user.employee.branch_id if user.employee else None,
                'last_login': datetime.utcnow().isoformat()
            }
        )
        
        # 5. Log successful authentication
        log_authentication_event(user, request.remote_addr)
        
        return success(
            data={
                'access_token': access_token,
                'token_type': 'Bearer',
                'expires_in': 3600
            },
            message="Authentication successful"
        )
        
    except Exception as e:
        # 6. Comprehensive error handling
        log_security_event('authentication_failure', str(e), request.remote_addr)
        
        return fail(
            message="Authentication failed",
            code="AUTH_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

@modern_auth_bp.route('/best-practice/authorization', methods=['GET'])
@role_required(['admin', 'manager'])
@branch_access_required
@cache_response(timeout=300)
@log_requests
def best_practice_authorization():
    """
    Example following authorization best practices
    """
    try:
        user = current_user
        branch_id = request.requested_branch_id
        
        # 1. Validate user context
        if not user or not branch_id:
            return fail(
                message="Invalid request context",
                code="INVALID_CONTEXT",
                status_code=400
            ), 400
        
        # 2. Check resource ownership if applicable
        resource_id = request.args.get('resource_id', type=int)
        if resource_id and not owns_resource(user, resource_id):
            return fail(
                message="Access denied - resource ownership required",
                code="RESOURCE_OWNERSHIP_REQUIRED",
                details={
                    "resource_id": resource_id,
                    "user_id": user.id
                },
                status_code=403
            ), 403
        
        # 3. Apply business logic
        if user.role == 'admin':
            # Admin can access everything
            access_level = 'full'
        elif user.role == 'manager':
            # Manager can access branch resources
            access_level = 'branch'
        else:
            # Other roles have limited access
            access_level = 'limited'
        
        # 4. Generate response with appropriate data
        response_data = {
            'access_level': access_level,
            'branch_id': branch_id,
            'user_role': user.role,
            'resource_id': resource_id,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # 5. Log access attempt
        log_authorization_event(user, branch_id, resource_id, access_level)
        
        return success(
            data=response_data,
            message="Access granted"
        )
        
    except Exception as e:
        # 6. Log authorization failure
        log_security_event('authorization_failure', str(e), request.remote_addr)
        
        return fail(
            message="Authorization failed",
            code="AUTHZ_ERROR",
            details={"error": str(e)},
            status_code=500
        ), 500

# ============================================================================
# HELPER FUNCTIONS FOR BEST PRACTICES
# ============================================================================

def sanitize_input(input_string: str) -> str:
    """Sanitize user input to prevent XSS and injection"""
    # Implement proper input sanitization
    import html
    return html.escape(input_string.strip())

def verify_password_secure(password: str, stored_hash: str) -> bool:
    """Verify password with constant-time comparison"""
    import secrets
    # Use secrets.compare_digest for constant-time comparison
    return secrets.compare_digest(
        hashlib.sha256(password.encode()).digest(),
        stored_hash.encode()
    )

def log_authentication_event(user, ip_address: str):
    """Log successful authentication event"""
    logger.info(f"Authentication success: {user.username} from {ip_address}")
    # Implement your audit logging

def log_authorization_event(user, branch_id: int, resource_id: int, access_level: str):
    """Log authorization event"""
    logger.info(f"Authorization: {user.username} accessed branch {branch_id}, resource {resource_id}, level {access_level}")
    # Implement your audit logging

def log_security_event(event_type: str, details: str, ip_address: str):
    """Log security-related events"""
    logger.warning(f"Security event ({event_type}): {details} from {ip_address}")
    # Implement your security logging

def owns_resource(user, resource_id: int) -> bool:
    """Check if user owns the resource"""
    # Implement your resource ownership logic
    return True  # Placeholder - implement actual logic

# Import required modules
from datetime import datetime, timedelta
import hashlib
import secrets
import html
import logging
import traceback

# Set up logging
logger = logging.getLogger(__name__)
