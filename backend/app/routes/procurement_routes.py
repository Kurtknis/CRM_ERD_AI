from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.procurement_service import ProcurementService
import traceback

procurement_bp = Blueprint('procurement', __name__)


def _safe_get_user_id():
    """Safely get integer user_id from JWT identity."""
    identity = get_jwt_identity()
    try:
        return int(identity) if identity else None
    except (ValueError, TypeError):
        current_app.logger.error(f"Invalid JWT identity: {identity}")
        return None


@procurement_bp.route('/vendors', methods=['POST'])
@jwt_required()
def create_vendor():
    """Create new vendor"""
    try:
        data = request.get_json() or {}
        result, error = ProcurementService.create_vendor(
            name=data.get('name'),
            contact_person=data.get('contact_person'),
            email=data.get('email'),
            phone=data.get('phone'),
            address=data.get('address')
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 201
    except Exception as e:
        current_app.logger.error(f"Create vendor error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@procurement_bp.route('/vendors', methods=['GET'])
@jwt_required()
def get_vendors():
    """Get all vendors"""
    try:
        is_active_raw = request.args.get('is_active', 'true')
        is_active = is_active_raw.lower() == 'true'

        result, error = ProcurementService.get_vendors(is_active=is_active)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get vendors error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@procurement_bp.route('/purchase-requests', methods=['POST'])
@jwt_required()
def create_purchase_request():
    """Create new purchase request"""
    try:
        user_id = _safe_get_user_id()
        if user_id is None:
            return jsonify({'error': 'Invalid authentication'}), 401

        data = request.get_json() or {}
        result, error = ProcurementService.create_purchase_request(
            vendor_id=data.get('vendor_id'),
            product_id=data.get('product_id'),
            quantity=data.get('quantity'),
            unit_cost=data.get('unit_cost'),
            user_id=user_id,
            notes=data.get('notes')
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 201
    except Exception as e:
        current_app.logger.error(f"Create purchase request error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@procurement_bp.route('/purchase-requests', methods=['GET'])
@jwt_required()
def get_purchase_requests():
    """Get purchase requests"""
    try:
        status = request.args.get('status')
        page = request.args.get('page', 1, type=int) or 1
        per_page = request.args.get('per_page', 20, type=int) or 20
        per_page = min(per_page, 100)

        result, error = ProcurementService.get_purchase_requests(
            status=status,
            page=page,
            per_page=per_page
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get purchase requests error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@procurement_bp.route('/purchase-requests/<int:pr_id>/approve', methods=['POST'])
@jwt_required()
def approve_purchase_request(pr_id):
    """Approve purchase request"""
    try:
        approver_id = _safe_get_user_id()
        if approver_id is None:
            return jsonify({'error': 'Invalid authentication'}), 401

        result, error = ProcurementService.approve_purchase_request(pr_id, approver_id)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Approve purchase request error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@procurement_bp.route('/purchase-requests/<int:pr_id>/reject', methods=['POST'])
@jwt_required()
def reject_purchase_request(pr_id):
    """Reject purchase request"""
    try:
        approver_id = _safe_get_user_id()
        if approver_id is None:
            return jsonify({'error': 'Invalid authentication'}), 401

        data = request.get_json() or {}
        notes = data.get('notes')

        result, error = ProcurementService.reject_purchase_request(pr_id, approver_id, notes)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Reject purchase request error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500
