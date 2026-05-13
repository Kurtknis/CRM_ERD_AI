from flask import Blueprint, jsonify, current_app
from flask_jwt_extended import jwt_required
from app import db
from app.models import Sale, Product, Employee
from app.services.inventory_service import InventoryService
from app.services.finance_service import FinanceService
from datetime import datetime, timedelta
from sqlalchemy import func
import traceback

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        end_of_day = datetime.combine(today, datetime.max.time())

        today_revenue, today_transactions = db.session.query(
            func.coalesce(func.sum(Sale.grand_total), 0),
            func.count(Sale.id)
        ).filter(
            Sale.created_at >= start_of_day,
            Sale.created_at <= end_of_day
        ).one()

        # Total products
        total_products = Product.query.filter_by(is_active=True).count()

        # Low stock products
        low_stock_products, _ = InventoryService.get_low_stock_products()
        low_stock_count = len(low_stock_products) if low_stock_products else 0

        # Total employees
        total_employees = db.session.query(func.count(Employee.id)).filter(
            Employee.status == 'active'
        ).scalar() or 0

        # Monthly revenue
        start_of_month = datetime(today.year, today.month, 1)
        monthly_revenue, monthly_transactions = db.session.query(
            func.coalesce(func.sum(Sale.grand_total), 0),
            func.count(Sale.id)
        ).filter(Sale.created_at >= start_of_month).one()

        # Financial summary (this month)
        try:
            financial_summary, finance_error = FinanceService.get_financial_summary(
                start_date=start_of_month,
                end_date=datetime.utcnow()
            )
            if finance_error:
                financial_summary = {'status': 'degraded', 'error': finance_error}
        except Exception as finance_exc:
            current_app.logger.warning(f"Dashboard finance summary degraded: {finance_exc}")
            db.session.rollback()
            financial_summary = {'status': 'degraded', 'error': str(finance_exc)}

        return jsonify({
            'today': {
                'revenue': float(today_revenue),
                'transactions': today_transactions
            },
            'monthly': {
                'revenue': float(monthly_revenue),
                'transactions': int(monthly_transactions)
            },
            'inventory': {
                'total_products': total_products,
                'low_stock_count': low_stock_count
            },
            'employees': {
                'total_active': total_employees
            },
            'finance': financial_summary
        }), 200
    except Exception as e:
        current_app.logger.error(f"Dashboard stats error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@dashboard_bp.route('', methods=['GET'])
@dashboard_bp.route('/', methods=['GET'])
@jwt_required()
def get_dashboard_overview():
    """Compatibility endpoint for /api/dashboard."""
    return get_dashboard_stats()
