from flask import Blueprint, jsonify, current_app
from flask_jwt_extended import jwt_required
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

        # Today's sales
        today_sales = Sale.query.filter(
            Sale.created_at >= start_of_day,
            Sale.created_at <= end_of_day
        ).all()

        today_revenue = sum(float(sale.grand_total) for sale in today_sales)
        today_transactions = len(today_sales)

        # Total products
        total_products = Product.query.filter_by(is_active=True).count()

        # Low stock products
        low_stock_products, _ = InventoryService.get_low_stock_products()
        low_stock_count = len(low_stock_products) if low_stock_products else 0

        # Total employees
        total_employees = Employee.query.filter_by(status='active').count()

        # Monthly revenue
        start_of_month = datetime(today.year, today.month, 1)
        monthly_sales = Sale.query.filter(Sale.created_at >= start_of_month).all()
        monthly_revenue = sum(float(sale.grand_total) for sale in monthly_sales)

        # Financial summary (this month)
        financial_summary, _ = FinanceService.get_financial_summary(
            start_date=start_of_month,
            end_date=datetime.utcnow()
        )

        return jsonify({
            'today': {
                'revenue': float(today_revenue),
                'transactions': today_transactions
            },
            'monthly': {
                'revenue': float(monthly_revenue),
                'transactions': len(monthly_sales)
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
