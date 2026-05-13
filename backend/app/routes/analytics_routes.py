"""
Enterprise Analytics Routes
Production-grade analytics endpoints with RBAC protection
"""

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.models import Sale, SaleItem, Product
from app.services.analytics_service import AnalyticsService
from app.middleware.rbac import role_required, permission_required
from app import db
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import traceback

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/top-products', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_top_products():
    """Get top selling products"""
    try:
        limit = request.args.get('limit', 10, type=int) or 10
        limit = min(limit, 100)

        # Query top products by quantity sold
        top_products = db.session.query(
            Product.id,
            Product.name,
            Product.category,
            func.sum(SaleItem.quantity).label('total_sold'),
            func.sum(SaleItem.subtotal).label('total_revenue')
        ).join(
            SaleItem, Product.id == SaleItem.product_id
        ).group_by(
            Product.id, Product.name, Product.category
        ).order_by(
            desc('total_sold')
        ).limit(limit).all()

        return jsonify([
            {
                'id': p.id,
                'name': p.name,
                'category': p.category,
                'total_sold': int(p.total_sold) if p.total_sold else 0,
                'total_revenue': float(p.total_revenue) if p.total_revenue else 0.0
            }
            for p in top_products
        ]), 200
    except Exception as e:
        current_app.logger.error(f"Top products error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@analytics_bp.route('/sales-chart', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_sales_chart():
    """Get sales data for chart (last 7 days)"""
    try:
        days = request.args.get('days', 7, type=int) or 7
        days = max(1, min(days, 365))

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Query daily sales
        daily_sales = db.session.query(
            func.date(Sale.created_at).label('date'),
            func.count(Sale.id).label('count'),
            func.sum(Sale.grand_total).label('revenue')
        ).filter(
            Sale.created_at >= start_date
        ).group_by(
            func.date(Sale.created_at)
        ).order_by(func.date(Sale.created_at)).all()

        return jsonify([
            {
                'date': str(s.date),
                'count': s.count,
                'revenue': float(s.revenue) if s.revenue else 0.0
            }
            for s in daily_sales
        ]), 200
    except Exception as e:
        current_app.logger.error(f"Sales chart error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@analytics_bp.route('/category-breakdown', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_category_breakdown():
    """Get sales breakdown by product category"""
    try:
        category_sales = db.session.query(
            Product.category,
            func.sum(SaleItem.quantity).label('quantity'),
            func.sum(SaleItem.subtotal).label('revenue')
        ).join(
            SaleItem, Product.id == SaleItem.product_id
        ).group_by(
            Product.category
        ).all()

        return jsonify([
            {
                'category': c.category,
                'quantity': int(c.quantity) if c.quantity else 0,
                'revenue': float(c.revenue) if c.revenue else 0.0
            }
            for c in category_sales
        ]), 200
    except Exception as e:
        current_app.logger.error(f"Category breakdown error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@analytics_bp.route('/hourly-sales', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_hourly_sales():
    """Get hourly sales breakdown"""
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        start_date = None
        end_date = None
        
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            except ValueError:
                return jsonify({'error': 'Invalid start_date format. Use YYYY-MM-DD'}), 400
        
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
            except ValueError:
                return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400

        result, error = AnalyticsService.get_hourly_sales(start_date, end_date)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Hourly sales error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/top-cashiers', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_top_cashiers():
    """Get top performing cashiers"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = request.args.get('limit', 10, type=int) or 10
        limit = min(limit, 100)

        start = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
        end = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

        result, error = AnalyticsService.get_top_cashiers(start, end, limit)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Top cashiers error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/profit-margin', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_profit_margin():
    """Get profit margin analytics by category"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        start = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
        end = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

        result, error = AnalyticsService.get_profit_margin_by_category(start, end)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Profit margin error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/dead-stock', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'procurement'])
def get_dead_stock():
    """Get dead stock products"""
    try:
        days = request.args.get('days', 30, type=int) or 30
        days = max(1, min(days, 365))
        min_stock = request.args.get('min_stock', 5, type=int) or 5

        result, error = AnalyticsService.get_dead_stock(days, min_stock)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Dead stock error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/monthly-growth', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_monthly_growth():
    """Get month-over-month revenue growth"""
    try:
        months = request.args.get('months', 12, type=int) or 12
        months = max(1, min(months, 24))
        
        result, error = AnalyticsService.get_monthly_growth(months)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Monthly growth error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/revenue-vs-expenses', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_revenue_vs_expenses():
    """Get revenue vs expenses time-series comparison"""
    try:
        period = request.args.get('period', '30d')
        
        if period not in ['7d', '30d', '90d', '1y']:
            return jsonify({'success': False, 'error': 'Invalid period. Use 7d, 30d, 90d, or 1y'}), 400
        
        result, error = AnalyticsService.get_revenue_vs_expenses(period)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Revenue vs expenses error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/inventory-turnover', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'procurement'])
def get_inventory_turnover():
    """Get inventory turnover ratio by category"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        start = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
        end = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

        result, error = AnalyticsService.get_inventory_turnover(start, end)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Inventory turnover error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/procurement-costs', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'procurement'])
def get_procurement_costs():
    """Get procurement cost analytics by supplier"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        start = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
        end = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

        result, error = AnalyticsService.get_procurement_costs(start, end)
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"Procurement costs error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500


@analytics_bp.route('/kpi-summary', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_kpi_summary():
    """Get comprehensive KPI summary for enterprise dashboard"""
    try:
        result, error = AnalyticsService.get_kpi_summary()
        if error:
            return jsonify({'success': False, 'error': error}), 400
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.error(f"KPI summary error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': 'Internal server error'}), 500
