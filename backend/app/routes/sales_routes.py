from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.sales_service import SalesService
from datetime import datetime
import traceback

sales_bp = Blueprint('sales', __name__)


def _safe_parse_date(date_str):
    """Safely parse an ISO date string."""
    if not date_str:
        return None
    try:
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


@sales_bp.route('/checkout', methods=['POST'])
@jwt_required()
def checkout():
    """Enterprise POS checkout with atomic transaction"""
    try:
        cashier_id = _safe_get_user_id()
        if cashier_id is None:
            return jsonify({'error': 'Invalid authentication'}), 401

        data = request.get_json() or {}
        items = data.get('items', [])
        payment_method = data.get('payment_method', 'cash')
        cash_received = data.get('cash_received', 0)
        customer_name = data.get('customer_name')
        discount_amount = data.get('discount_amount', 0)

        if not items:
            return jsonify({'error': 'No items in cart'}), 400

        result, error = SalesService.checkout(
            cashier_id=cashier_id,
            items=items,
            payment_method=payment_method,
            cash_received=cash_received,
            customer_name=customer_name,
            discount_amount=discount_amount
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify({
            'success': True,
            'transaction_id': result['id'],
            'receipt_number': result['receipt']['receipt_number'],
            'invoice_number': result['invoice_number'],
            'total': result['grand_total'],
            'cash_received': result['cash_received'],
            'change': result['change'],
            'payment_method': result['payment_method'],
            'items_count': len(result.get('items', [])),
            'receipt': result['receipt']
        }), 201
    except Exception as e:
        current_app.logger.error(f"Checkout error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error', 'message': str(e)}), 500


@sales_bp.route('', methods=['POST'])
@sales_bp.route('/', methods=['POST'])
@jwt_required()
def create_sale():
    """Create new sale (legacy, redirects to checkout)"""
    try:
        cashier_id = _safe_get_user_id()
        if cashier_id is None:
            return jsonify({'success': False, 'message': 'Invalid authentication'}), 401

        data = request.get_json() or {}
        print("SALE PAYLOAD:", data)
        items = data.get('items', [])
        customer_name = data.get('customer_name')
        payment_method = data.get('payment_method', 'cash')
        discount_amount = data.get('discount_amount', 0)

        if not items:
            return jsonify({'success': False, 'message': 'No items in cart'}), 400

        result, error = SalesService.create_sale(
            cashier_id=cashier_id,
            items=items,
            customer_name=customer_name,
            payment_method=payment_method,
            discount_amount=discount_amount
        )

        if error:
            return jsonify({'success': False, 'message': error}), 400

        return jsonify({
            'success': True,
            'message': 'Sale completed successfully',
            'sale_id': result['id'],
            'total': result['grand_total']
        }), 201
    except Exception as e:
        current_app.logger.error(f"Create sale error: {e}")
        current_app.logger.error(traceback.format_exc())
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500


@sales_bp.route('', methods=['GET'])
@sales_bp.route('/', methods=['GET'])
@jwt_required()
def get_sales():
    """Get all sales with pagination"""
    try:
        page = request.args.get('page', 1, type=int) or 1
        per_page = request.args.get('per_page', 20, type=int) or 20
        per_page = min(per_page, 100)

        start_date = _safe_parse_date(request.args.get('start_date'))
        end_date = _safe_parse_date(request.args.get('end_date'))

        result, error = SalesService.get_sales(
            page=page,
            per_page=per_page,
            start_date=start_date,
            end_date=end_date
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get sales error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@sales_bp.route('/<int:sale_id>', methods=['GET'])
@jwt_required()
def get_sale(sale_id):
    """Get sale by ID"""
    try:
        result, error = SalesService.get_sale_by_id(sale_id)

        if error:
            return jsonify({'error': error}), 404

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get sale error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@sales_bp.route('/daily-summary', methods=['GET'])
@jwt_required()
def get_daily_summary():
    """Get daily sales summary"""
    try:
        date_str = request.args.get('date')
        date = None
        if date_str:
            parsed = _safe_parse_date(date_str)
            if parsed:
                date = parsed.date()

        result, error = SalesService.get_daily_sales_summary(date)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get daily summary error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@sales_bp.route('/receipt/<string:receipt_number>', methods=['GET'])
@jwt_required()
def get_receipt(receipt_number):
    """Get receipt by receipt number"""
    try:
        from app.models import Receipt
        receipt = Receipt.query.filter_by(receipt_number=receipt_number).first()
        if not receipt:
            return jsonify({'error': 'Receipt not found'}), 404
        return jsonify(receipt.to_dict()), 200
    except Exception as e:
        current_app.logger.error(f"Get receipt error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500
