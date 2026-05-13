from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.finance_service import FinanceService
from datetime import datetime
import traceback

finance_bp = Blueprint('finance', __name__)


def _safe_parse_date(date_str):
    """Safely parse an ISO date string."""
    if not date_str:
        return None
    try:
        # Handle both '2024-01-01' and '2024-01-01T00:00:00' formats
        if 'T' in date_str:
            return datetime.fromisoformat(date_str)
        return datetime.strptime(date_str, '%Y-%m-%d')
    except (ValueError, TypeError) as e:
        current_app.logger.warning(f"Date parse error for '{date_str}': {e}")
        return None


def _safe_get_user_id():
    """Safely get integer user_id from JWT identity."""
    identity = get_jwt_identity()
    try:
        return int(identity) if identity else None
    except (ValueError, TypeError):
        current_app.logger.error(f"Invalid JWT identity: {identity}")
        return None


@finance_bp.route('', methods=['GET'])
@finance_bp.route('/', methods=['GET'])
@jwt_required()
def get_finance_overview():
    """Compatibility endpoint for /api/finance."""
    return get_summary()


@finance_bp.route('/expenses', methods=['POST'])
@jwt_required()
def create_expense():
    """Create expense transaction"""
    try:
        user_id = _safe_get_user_id()
        if user_id is None:
            return jsonify({'error': 'Invalid authentication'}), 401

        data = request.get_json() or {}
        amount = data.get('amount')
        if amount is not None:
            try:
                amount = float(amount)
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid amount'}), 400

        result, error = FinanceService.create_expense(
            category=data.get('category'),
            amount=amount,
            description=data.get('description'),
            user_id=user_id,
            reference_type=data.get('reference_type'),
            reference_id=data.get('reference_id')
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 201
    except Exception as e:
        current_app.logger.error(f"Create expense error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@finance_bp.route('/transactions', methods=['GET'])
@jwt_required()
def get_transactions():
    """Get finance transactions"""
    try:
        transaction_type = request.args.get('type')
        page = request.args.get('page', 1, type=int) or 1
        per_page = request.args.get('per_page', 20, type=int) or 20
        per_page = min(per_page, 100)  # Cap max page size

        start_date = _safe_parse_date(request.args.get('start_date'))
        end_date = _safe_parse_date(request.args.get('end_date'))

        result, error = FinanceService.get_transactions(
            transaction_type=transaction_type,
            start_date=start_date,
            end_date=end_date,
            page=page,
            per_page=per_page
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get transactions error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@finance_bp.route('/summary', methods=['GET'])
@jwt_required()
def get_summary():
    """Get financial summary"""
    try:
        start_date = _safe_parse_date(request.args.get('start_date'))
        end_date = _safe_parse_date(request.args.get('end_date'))

        result, error = FinanceService.get_financial_summary(
            start_date=start_date,
            end_date=end_date
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get summary error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@finance_bp.route('/monthly-analytics', methods=['GET'])
@jwt_required()
def get_monthly_analytics():
    """Get monthly analytics"""
    try:
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)

        result, error = FinanceService.get_monthly_analytics(year=year, month=month)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get monthly analytics error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@finance_bp.route('/expenses-by-category', methods=['GET'])
@jwt_required()
def get_expenses_by_category():
    """Get expenses grouped by category"""
    try:
        start_date = _safe_parse_date(request.args.get('start_date'))
        end_date = _safe_parse_date(request.args.get('end_date'))

        result, error = FinanceService.get_expense_by_category(
            start_date=start_date,
            end_date=end_date
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get expenses by category error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500
