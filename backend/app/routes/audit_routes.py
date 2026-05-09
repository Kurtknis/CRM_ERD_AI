from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.models import AuditLog
import traceback

audit_bp = Blueprint('audit', __name__)


@audit_bp.route('/logs', methods=['GET'])
@jwt_required()
def get_audit_logs():
    """Get audit logs"""
    try:
        page = request.args.get('page', 1, type=int) or 1
        per_page = request.args.get('per_page', 50, type=int) or 50
        per_page = min(per_page, 500)
        action = request.args.get('action')
        entity_type = request.args.get('entity_type')
        user_id = request.args.get('user_id', type=int)

        query = AuditLog.query

        if action:
            query = query.filter_by(action=action)
        if entity_type:
            query = query.filter_by(entity_type=entity_type)
        if user_id:
            query = query.filter_by(user_id=user_id)

        query = query.order_by(AuditLog.created_at.desc())

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        return jsonify({
            'logs': [log.to_dict() for log in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }), 200
    except Exception as e:
        current_app.logger.error(f"Get audit logs error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500
