"""
Export History Routes
Track and validate export system usage
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.employee import Employee
from app.models.export_history import ExportHistory
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import logging

logger = logging.getLogger(__name__)

export_history_bp = Blueprint('export_history', __name__)

@export_history_bp.route('/', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_export_history():
    """Get export history with filtering"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get query parameters
        limit = request.args.get('limit', 50, type=int)
        branch_id = request.args.get('branch_id', type=int)
        export_type = request.args.get('export_type')
        status = request.args.get('status')
        
        # Check permissions for branch filtering
        if branch_id and not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Build query
        query = ExportHistory.query
        
        # Apply filters
        if branch_id:
            query = query.filter_by(branch_id=branch_id)
        
        if export_type:
            query = query.filter_by(export_type=export_type)
        
        if status:
            query = query.filter_by(status=status)
        
        # Non-admin users can only see their own exports
        if employee.user.role != 'admin':
            query = query.filter_by(user_id=user_id)
        
        # Order and limit
        exports = query.order_by(ExportHistory.created_at.desc()).limit(limit).all()
        
        return success([export.to_dict() for export in exports])
        
    except Exception as e:
        return fail("Failed to get export history", details=str(e))

@export_history_bp.route('/statistics', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_export_statistics():
    """Get export statistics"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get query parameters
        days = request.args.get('days', 30, type=int)
        branch_id = request.args.get('branch_id', type=int)
        
        # Check permissions for branch filtering
        if branch_id and not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get statistics
        filter_user_id = None if employee.user.role == 'admin' else user_id
        
        stats = ExportHistory.get_export_statistics(
            days=days,
            user_id=filter_user_id,
            branch_id=branch_id
        )
        
        return success(stats)
        
    except Exception as e:
        return fail("Failed to get export statistics", details=str(e))

@export_history_bp.route('/failed', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_failed_exports():
    """Get failed exports for troubleshooting"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get query parameters
        days = request.args.get('days', 7, type=int)
        branch_id = request.args.get('branch_id', type=int)
        
        # Check permissions for branch filtering
        if branch_id and not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get failed exports
        filter_user_id = None if employee.user.role == 'admin' else user_id
        
        failed_exports = ExportHistory.get_failed_exports(
            days=days,
            user_id=filter_user_id,
            branch_id=branch_id
        )
        
        return success([export.to_dict() for export in failed_exports])
        
    except Exception as e:
        return fail("Failed to get failed exports", details=str(e))

@export_history_bp.route('/<int:export_id>/validate', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def validate_export(export_id):
    """Validate export integrity"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Validate export
        validation_result = ExportHistory.validate_export_integrity(export_id)
        
        if not validation_result:
            return fail("Export not found", status_code=404)
        
        return success(validation_result)
        
    except Exception as e:
        return fail("Failed to validate export", details=str(e))

@export_history_bp.route('/cleanup', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def cleanup_old_exports():
    """Clean up old export records"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        data = request.get_json()
        days = data.get('days', 90)
        
        if days < 30:
            return fail("Days must be at least 30", status_code=400)
        
        # Clean up old exports
        deleted_count = ExportHistory.cleanup_old_exports(days)
        
        return success({
            'message': f'Cleaned up {deleted_count} old export records',
            'deleted_count': deleted_count,
            'days_threshold': days
        })
        
    except Exception as e:
        return fail("Failed to cleanup exports", details=str(e))

@export_history_bp.route('/<int:export_id>', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_export_details(export_id):
    """Get detailed export information"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get export
        export = ExportHistory.query.get_or_404(export_id)
        
        # Check permissions
        if employee.user.role != 'admin' and export.user_id != user_id:
            return fail("Access denied to this export", status_code=403)
        
        # Check branch access
        if export.branch_id and not _can_access_branch(employee, export.branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        return success(export.to_dict())
        
    except Exception as e:
        return fail("Failed to get export details", details=str(e))

@export_history_bp.route('/dashboard', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_export_dashboard():
    """Get export dashboard data"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', type=int)
        
        # Check permissions for branch filtering
        if branch_id and not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get recent exports
        filter_user_id = None if employee.user.role == 'admin' else user_id
        
        recent_exports = ExportHistory.get_recent_exports(
            limit=10,
            user_id=filter_user_id,
            branch_id=branch_id
        )
        
        # Get statistics
        stats = ExportHistory.get_export_statistics(
            days=7,
            user_id=filter_user_id,
            branch_id=branch_id
        )
        
        # Get failed exports count
        failed_count = len(ExportHistory.get_failed_exports(
            days=7,
            user_id=filter_user_id,
            branch_id=branch_id
        ))
        
        return success({
            'recent_exports': [export.to_dict() for export in recent_exports],
            'statistics': stats,
            'failed_count': failed_count,
            'success_rate': ((stats['total_exports'] - failed_count) / stats['total_exports'] * 100) if stats['total_exports'] > 0 else 100
        })
        
    except Exception as e:
        return fail("Failed to get export dashboard", details=str(e))

@export_history_bp.route('/performance', methods=['GET'])
@jwt_required()
@role_required(['admin'])
def get_export_performance():
    """Get export performance metrics"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get performance metrics
        from sqlalchemy import func
        
        # Average processing time by export type
        avg_processing_times = db.session.query(
            ExportHistory.export_type,
            func.avg(ExportHistory.processing_time_ms).label('avg_time_ms'),
            func.count(ExportHistory.id).label('count')
        ).filter(
            and_(
                ExportHistory.processing_time_ms.isnot(None),
                ExportHistory.status == 'completed'
            )
        ).group_by(ExportHistory.export_type).all()
        
        # File size distribution
        file_size_stats = db.session.query(
            func.avg(ExportHistory.file_size).label('avg_size'),
            func.max(ExportHistory.file_size).label('max_size'),
            func.min(ExportHistory.file_size).label('min_size'),
            func.count(ExportHistory.id).label('count')
        ).filter(
            and_(
                ExportHistory.file_size.isnot(None),
                ExportHistory.status == 'completed'
            )
        ).first()
        
        # Error rates by export type
        error_rates = db.session.query(
            ExportHistory.export_type,
            func.count(ExportHistory.id).label('total'),
            func.sum(func.case([(ExportHistory.status == 'failed', 1)], else_=0)).label('failed')
        ).group_by(ExportHistory.export_type).all()
        
        # Compile results
        performance_data = {
            'avg_processing_times': [
                {
                    'export_type': export_type,
                    'avg_time_ms': round(avg_time_ms, 2),
                    'avg_time_seconds': round(avg_time_ms / 1000, 2),
                    'count': count
                }
                for export_type, avg_time_ms, count in avg_processing_times
            ],
            'file_size_stats': {
                'avg_size_bytes': int(file_size_stats.avg_size) if file_size_stats else 0,
                'avg_size_mb': round((file_size_stats.avg_size or 0) / (1024 * 1024), 2),
                'max_size_bytes': int(file_size_stats.max_size) if file_size_stats else 0,
                'max_size_mb': round((file_size_stats.max_size or 0) / (1024 * 1024), 2),
                'min_size_bytes': int(file_size_stats.min_size) if file_size_stats else 0,
                'min_size_mb': round((file_size_stats.min_size or 0) / (1024 * 1024), 2),
                'total_exports': file_size_stats.count if file_size_stats else 0
            },
            'error_rates': [
                {
                    'export_type': export_type,
                    'total': total,
                    'failed': failed or 0,
                    'success_rate': round(((total - (failed or 0)) / total * 100), 2) if total > 0 else 0
                }
                for export_type, total, failed in error_rates
            ]
        }
        
        return success(performance_data)
        
    except Exception as e:
        return fail("Failed to get export performance", details=str(e))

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
