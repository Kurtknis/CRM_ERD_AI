"""
Alert and Notification Routes
System-generated alerts and notifications management
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models.employee import Employee
from app.services.alert_engine import AlertEngine
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import traceback

alert_bp = Blueprint('alerts', __name__)

@alert_bp.route('/', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_alerts():
    """Get active alerts with filtering"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        severity = request.args.get('severity')
        limit = request.args.get('limit', 50, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        alerts = AlertEngine.get_active_alerts(branch_id, severity, limit)
        
        return success(alerts)
        
    except Exception as e:
        return fail("Failed to get alerts", details=str(e))

@alert_bp.route('/summary', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_alert_summary():
    """Get alert summary by type and severity"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        summary = AlertEngine.get_alert_summary(branch_id)
        
        return success(summary)
        
    except Exception as e:
        return fail("Failed to get alert summary", details=str(e))

@alert_bp.route('/generate', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def generate_alerts():
    """Generate and process alerts (admin only)"""
    try:
        data = request.get_json()
        branch_id = data.get('branch_id')  # Optional, if not provided generates for all branches
        
        alerts = AlertEngine.process_and_send_alerts(branch_id)
        
        return success({
            'message': f'Generated and processed {len(alerts)} alerts',
            'alerts_count': len(alerts),
            'critical_alerts': len([a for a in alerts if a['severity'] == 'critical']),
            'warning_alerts': len([a for a in alerts if a['severity'] == 'warning']),
            'info_alerts': len([a for a in alerts if a['severity'] == 'info'])
        })
        
    except Exception as e:
        return fail("Failed to generate alerts", details=str(e))

@alert_bp.route('/inventory', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_inventory_alerts():
    """Get inventory-specific alerts"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        alerts = AlertEngine.generate_inventory_alerts(branch_id)
        
        return success(alerts)
        
    except Exception as e:
        return fail("Failed to get inventory alerts", details=str(e))

@alert_bp.route('/financial', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_financial_alerts():
    """Get financial-specific alerts"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        alerts = AlertEngine.generate_financial_alerts(branch_id)
        
        return success(alerts)
        
    except Exception as e:
        return fail("Failed to get financial alerts", details=str(e))

@alert_bp.route('/procurement', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_procurement_alerts():
    """Get procurement-specific alerts"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        alerts = AlertEngine.generate_procurement_alerts(branch_id)
        
        return success(alerts)
        
    except Exception as e:
        return fail("Failed to get procurement alerts", details=str(e))

@alert_bp.route('/sales', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_sales_alerts():
    """Get sales-specific alerts"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        alerts = AlertEngine.generate_sales_alerts(branch_id)
        
        return success(alerts)
        
    except Exception as e:
        return fail("Failed to get sales alerts", details=str(e))

@alert_bp.route('/test-notification', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def test_notification():
    """Send test notification (admin only)"""
    try:
        data = request.get_json()
        branch_id = data.get('branch_id')
        user_ids = data.get('user_ids')
        
        test_alert = {
            'type': 'test',
            'severity': 'info',
            'title': 'Test Notification',
            'message': 'This is a test notification from the alert system',
            'branch_id': branch_id,
            'data': {'test': True},
            'action_required': False,
            'action_url': None,
            'created_at': datetime.utcnow()
        }
        
        AlertEngine.send_alert_notification(test_alert, user_ids=user_ids, branch_ids=[branch_id] if branch_id else None)
        
        return success({
            'message': 'Test notification sent successfully',
            'test_alert': test_alert
        })
        
    except Exception as e:
        return fail("Failed to send test notification", details=str(e))

@alert_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def get_dashboard_alerts():
    """Get alerts for dashboard display"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        limit = request.args.get('limit', 10, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get alerts for dashboard (critical and warning only)
        alerts = AlertEngine.get_active_alerts(branch_id, limit=limit)
        dashboard_alerts = [alert for alert in alerts if alert['severity'] in ['critical', 'warning']]
        
        # Get summary
        summary = AlertEngine.get_alert_summary(branch_id)
        
        return success({
            'alerts': dashboard_alerts[:limit],
            'summary': summary,
            'unread_count': len(dashboard_alerts)
        })
        
    except Exception as e:
        return fail("Failed to get dashboard alerts", details=str(e))

# Helper functions
def _can_access_branch(employee, branch_id):
    """Check if employee can access a branch"""
    # Admin can access all branches
    if employee.user.role == 'admin':
        return True
    
    # Manager can access their branch and managed branches
    if employee.user.role == 'manager':
        if employee.branch_id == branch_id:
            return True
        if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
            return True
    
    # Finance can access all branches for analysis
    if employee.user.role == 'finance':
        return True
    
    # Regular employees can only access their own branch
    return employee.branch_id == branch_id
