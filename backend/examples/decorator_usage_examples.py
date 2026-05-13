"""
Example Usage of Enterprise Decorators
Demonstrates role-based access control and middleware patterns
"""

from flask import Blueprint, request, jsonify
from app.utils.decorators import (
    role_required, 
    admin_required, 
    manager_or_admin_required,
    finance_or_admin_required,
    procurement_or_admin_required,
    optional_auth,
    branch_access_required,
    rate_limit,
    validate_json,
    log_requests,
    cache_response
)
from app.utils.api_response import success, fail

# Create example blueprint
example_bp = Blueprint('examples', __name__)

# Basic role-based access control
@example_bp.route('/admin-only', methods=['GET'])
@admin_required
@log_requests
def admin_only_route():
    """Only admin users can access this route"""
    return success(
        data={'message': 'Admin access granted'},
        message='Welcome to admin dashboard'
    )

@example_bp.route('/manager-or-admin', methods=['GET'])
@manager_or_admin_required
@rate_limit(limit=30, window=60)  # 30 requests per minute
def manager_or_admin_route():
    """Manager or admin users can access this route"""
    return success(
        data={'message': 'Management access granted'},
        message='Welcome to management dashboard'
    )

@example_bp.route('/finance-or-admin', methods=['GET'])
@finance_or_admin_required
@cache_response(timeout=300)  # Cache for 5 minutes
def finance_or_admin_route():
    """Finance or admin users can access this route"""
    return success(
        data={'message': 'Finance access granted'},
        message='Welcome to finance dashboard'
    )

@example_bp.route('/procurement-or-admin', methods=['GET'])
@procurement_or_admin_required
def procurement_or_admin_route():
    """Procurement or admin users can access this route"""
    return success(
        data={'message': 'Procurement access granted'},
        message='Welcome to procurement dashboard'
    )

# Multiple roles with ANY logic (default)
@example_bp.route('/multi-role-any', methods=['GET'])
@role_required(['admin', 'manager', 'finance'])
def multi_role_any_route():
    """Users with ANY of the specified roles can access"""
    return success(
        data={'message': 'Multi-role access granted (ANY)'},
        message='Access granted for admin, manager, or finance'
    )

# Multiple roles with ALL logic
@example_bp.route('/multi-role-all', methods=['GET'])
@role_required(['admin', 'manager'], require_all=True)
def multi_role_all_route():
    """Users must have ALL specified roles (rare case)"""
    return success(
        data={'message': 'Multi-role access granted (ALL)'},
        message='Access granted for users with both admin AND manager roles'
    )

# Branch-based access control
@example_bp.route('/branch/<int:branch_id>/data', methods=['GET'])
@manager_or_admin_required
@branch_access_required
@log_requests
def branch_data_route(branch_id):
    """Users can only access branches they're authorized for"""
    user = request.current_user
    employee = request.current_employee
    
    return success(
        data={
            'branch_id': branch_id,
            'user_role': user.role,
            'user_name': user.username,
            'employee_branch': employee.branch_id if employee else None
        },
        message=f'Branch {branch_id} data access granted'
    )

# Optional authentication (guest access)
@example_bp.route('/public-info', methods=['GET'])
@optional_auth
@cache_response(timeout=600)  # Cache for 10 minutes
def public_info_route():
    """Public endpoint with optional authentication"""
    if hasattr(request, 'current_user'):
        user = request.current_user
        return success(
            data={
                'message': f'Hello {user.username}',
                'authenticated': True,
                'role': user.role
            },
            message='Authenticated user info'
        )
    else:
        return success(
            data={
                'message': 'Hello guest',
                'authenticated': False
            },
            message='Public information'
        )

# JSON validation
@example_bp.route('/create-user', methods=['POST'])
@role_required(['admin', 'manager'])
@validate_json({
    'username': str,
    'email': str,
    'password': str,
    'role': str
})
@log_requests
def create_user_route():
    """Create user with JSON validation"""
    data = request.get_json()
    
    # Business logic here (user creation)
    # ...
    
    return success(
        data={'user_id': 123, 'username': data['username']},
        message='User created successfully'
    )

# Rate limiting example
@example_bp.route('/api-limited', methods=['GET'])
@optional_auth
@rate_limit(limit=10, window=60)  # 10 requests per minute
def rate_limited_route():
    """Rate-limited public endpoint"""
    return success(
        data={'message': 'Rate-limited endpoint'},
        message='This endpoint has rate limiting'
    )

# Complex decorator combination
@example_bp.route('/complex-route', methods=['POST'])
@admin_required
@validate_json({
    'branch_id': int,
    'action': str,
    'data': dict
})
@branch_access_required
@rate_limit(limit=5, window=60)
@log_requests
def complex_route(branch_id):
    """Complex route with multiple decorators"""
    data = request.get_json()
    user = request.current_user
    employee = request.current_employee
    
    return success(
        data={
            'action': data['action'],
            'branch_id': branch_id,
            'performed_by': user.username,
            'employee_info': {
                'name': f"{employee.first_name} {employee.last_name}" if employee else None,
                'position': employee.position if employee else None
            }
        },
        message='Complex operation completed successfully'
    )

# Error handling examples
@example_bp.route('/test-error', methods=['GET'])
@optional_auth
def test_error_route():
    """Test error handling with decorators"""
    try:
        # Simulate an error
        raise ValueError("This is a test error")
    except ValueError as e:
        return fail(
            message="Test error occurred",
            code="TEST_ERROR",
            details={"error": str(e)},
            status_code=400
        )

# Performance monitoring example
@example_bp.route('/performance-test', methods=['GET'])
@admin_required
@log_requests
@cache_response(timeout=60)
def performance_test_route():
    """Route with performance monitoring and caching"""
    import time
    import random
    
    # Simulate some work
    time.sleep(random.uniform(0.1, 0.5))
    
    return success(
        data={
            'message': 'Performance test completed',
            'timestamp': time.time(),
            'random_data': [random.randint(1, 100) for _ in range(10)]
        },
        message='Performance test successful'
    )

# Branch management example
@example_bp.route('/branches/<int:branch_id>/employees', methods=['GET'])
@manager_or_admin_required
@branch_access_required
@cache_response(timeout=180)  # Cache for 3 minutes
def branch_employees_route(branch_id):
    """Get employees for a specific branch"""
    # This would typically query the database
    # employees = Employee.query.filter_by(branch_id=branch_id).all()
    
    # Mock data for example
    employees = [
        {'id': 1, 'name': 'John Doe', 'position': 'Cashier'},
        {'id': 2, 'name': 'Jane Smith', 'position': 'Manager'}
    ]
    
    return success(
        data={
            'branch_id': branch_id,
            'employees': employees,
            'total_count': len(employees)
        },
        message=f'Branch {branch_id} employees retrieved'
    )

# Financial data with role and branch access
@example_bp.route('/branches/<int:branch_id>/financial-summary', methods=['GET'])
@finance_or_admin_required
@branch_access_required
@cache_response(timeout=300)  # Cache for 5 minutes
def branch_financial_summary_route(branch_id):
    """Get financial summary for a branch"""
    # This would typically query financial data
    # summary = FinancialService.get_branch_summary(branch_id)
    
    # Mock data for example
    summary = {
        'total_revenue': 150000.00,
        'total_expenses': 85000.00,
        'net_profit': 65000.00,
        'transaction_count': 1250,
        'period': 'Last 30 days'
    }
    
    return success(
        data={
            'branch_id': branch_id,
            'financial_summary': summary
        },
        message=f'Branch {branch_id} financial summary retrieved'
    )

# Procurement workflow example
@example_bp.route('/purchase-orders', methods=['POST'])
@procurement_or_admin_required
@validate_json({
    'branch_id': int,
    'supplier_id': int,
    'items': list,
    'total_amount': float
})
@branch_access_required
@log_requests
def create_purchase_order_route():
    """Create a new purchase order"""
    data = request.get_json()
    user = request.current_user
    
    # Business logic for creating purchase order
    # po = PurchaseOrderService.create(data, user.id)
    
    return success(
        data={
            'po_number': f'PO-{data["branch_id"]}-{1001}',
            'supplier_id': data['supplier_id'],
            'total_amount': data['total_amount'],
            'created_by': user.username,
            'status': 'pending_approval'
        },
        message='Purchase order created successfully'
    )

# Export functionality with role and rate limiting
@example_bp.route('/export/inventory', methods=['POST'])
@manager_or_admin_required
@validate_json({
    'branch_id': int,
    'format': str,  # 'excel' or 'pdf'
    'date_range': dict
})
@branch_access_required
@rate_limit(limit=3, window=300)  # 3 exports per 5 minutes
@log_requests
def export_inventory_route():
    """Export inventory data with rate limiting"""
    data = request.get_json()
    user = request.current_user
    
    # Business logic for export
    # export_file = ExportService.export_inventory(data, user.id)
    
    return success(
        data={
            'export_id': 'exp_123456',
            'format': data['format'],
            'branch_id': data['branch_id'],
            'status': 'processing',
            'estimated_completion': '2024-01-15T10:30:00Z'
        },
        message='Inventory export started'
    )

# Real-time notifications (SocketIO integration example)
@example_bp.route('/send-notification', methods=['POST'])
@admin_required
@validate_json({
    'message': str,
    'target_role': str,
    'target_branch': int
})
@log_requests
def send_notification_route():
    """Send real-time notification to users"""
    data = request.get_json()
    user = request.current_user
    
    # This would typically use SocketIO service
    # socketio_service.broadcast_to_role(data['target_role'], data['message'])
    
    return success(
        data={
            'notification_sent': True,
            'target_role': data['target_role'],
            'target_branch': data['target_branch'],
            'sent_by': user.username
        },
        message='Notification sent successfully'
    )
