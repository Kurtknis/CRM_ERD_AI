"""
Enterprise Analytics Routes
Production-grade analytics endpoints with RBAC protection
"""

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.models import Sale, SaleItem, Product
from app.services.analytics_service import AnalyticsService, empty_kpi_summary
from app.middleware.rbac import role_required, permission_required
from app import db
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import traceback

analytics_bp = Blueprint('analytics', __name__)
VALID_RANGES = ['today', 'week', 'month', 'quarter', 'year']
RANGE_ALIASES = {
    '1d': 'today',
    '7d': 'week',
    '30d': 'month',
    '90d': 'quarter',
    '1y': 'year',
}


def _analytics_error(message, error, status_code=500):
    current_app.logger.exception(message)
    return jsonify({
        'success': False,
        'message': message,
        'error': str(error)
    }), status_code


def _get_range_type():
    range_type = request.args.get("range", request.args.get("date_range", "month"))
    range_type = RANGE_ALIASES.get(str(range_type).strip().lower(), str(range_type).strip().lower())
    return range_type if range_type in VALID_RANGES else "month"


def _safe_float(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _safe_int(value):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _parse_date_arg(name):
    value = request.args.get(name)
    if not value:
        return None
    return datetime.strptime(value, '%Y-%m-%d')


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
            func.coalesce(func.sum(SaleItem.quantity), 0).label('total_sold'),
            func.coalesce(func.sum(SaleItem.subtotal), 0).label('total_revenue')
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
                'total_sold': _safe_int(p.total_sold),
                'total_revenue': _safe_float(p.total_revenue)
            }
            for p in top_products
        ]), 200
    except Exception as e:
        return _analytics_error('Analytics calculation failed', e)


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
            func.coalesce(func.sum(Sale.grand_total), 0).label('revenue')
        ).filter(
            Sale.created_at >= start_date
        ).group_by(
            func.date(Sale.created_at)
        ).order_by(func.date(Sale.created_at)).all()

        return jsonify([
            {
                'date': str(s.date),
                'count': _safe_int(s.count),
                'revenue': _safe_float(s.revenue)
            }
            for s in daily_sales
        ]), 200
    except Exception as e:
        return _analytics_error('Analytics calculation failed', e)


@analytics_bp.route('/category-breakdown', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_category_breakdown():
    """Get sales breakdown by product category"""
    try:
        category_sales = db.session.query(
            Product.category,
            func.coalesce(func.sum(SaleItem.quantity), 0).label('quantity'),
            func.coalesce(func.sum(SaleItem.subtotal), 0).label('revenue')
        ).join(
            SaleItem, Product.id == SaleItem.product_id
        ).group_by(
            Product.category
        ).all()

        return jsonify([
            {
                'category': c.category,
                'quantity': _safe_int(c.quantity),
                'revenue': _safe_float(c.revenue)
            }
            for c in category_sales
        ]), 200
    except Exception as e:
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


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
        return _analytics_error('Analytics calculation failed', e)


@analytics_bp.route('/kpi-summary', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_kpi_summary():
    """Get comprehensive KPI summary for enterprise dashboard"""
    try:
        result, error = AnalyticsService.get_kpi_summary()
        if error:
            current_app.logger.warning("Analytics KPI degraded: %s", error)
            return jsonify({
                'success': True,
                'degraded': True,
                'message': str(error),
                'data': result
            }), 200
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        current_app.logger.exception("Analytics KPI Error")
        return jsonify({
            'success': True,
            'degraded': True,
            'message': str(e),
            'data': empty_kpi_summary()
        }), 200


@analytics_bp.route('/business-intelligence', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_business_intelligence():
    """AI-ready enterprise business intelligence payload."""
    try:
        date_range = _get_range_type()
        start = _parse_date_arg('start_date')
        end = _parse_date_arg('end_date')

        result, error = AnalyticsService.get_business_intelligence(date_range, start, end)
        if error:
            current_app.logger.warning("Business intelligence degraded: %s", error)
        return jsonify(result), 200
    except Exception as e:
        current_app.logger.exception("Business Intelligence Error")
        return jsonify({
            'success': True,
            'degraded': True,
            'message': str(e),
            'kpis': {},
            'insights': [],
            'forecast': {'daily_revenue_forecast': [], 'product_demand_prediction': []},
            'summaries': {'daily_sales': [], 'category_performance': [], 'product_velocity': [], 'sales_per_cashier': []}
        }), 200


@analytics_bp.route('/insights', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_operational_insights():
    """Structured operational anomaly and insight cards."""
    try:
        date_range = _get_range_type()
        result, error = AnalyticsService.get_operational_insights(date_range)
        if error:
            current_app.logger.warning("Operational insights degraded: %s", error)
            result = []
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        return _analytics_error('Operational insights calculation failed', e)


@analytics_bp.route('/forecast', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance', 'procurement'])
def get_forecast():
    """Explainable predictive analytics without external AI APIs."""
    try:
        date_range = _get_range_type()
        days = request.args.get('days', 7, type=int) or 7
        days = max(1, min(days, 30))
        result, error = AnalyticsService.get_forecast(date_range, days)
        if error:
            current_app.logger.warning("Forecast degraded: %s", error)
            result = {'daily_revenue_forecast': [], 'product_demand_prediction': []}
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        return _analytics_error('Forecast calculation failed', e)


@analytics_bp.route('/aggregations/refresh', methods=['POST'])
@jwt_required()
@role_required(['admin', 'manager'])
def refresh_aggregations():
    """Refresh analytics aggregation tables for scheduled jobs or admin use."""
    try:
        payload = request.get_json(silent=True) or {}
        start = datetime.strptime(payload['start_date'], '%Y-%m-%d') if payload.get('start_date') else None
        end = datetime.strptime(payload['end_date'], '%Y-%m-%d') if payload.get('end_date') else None
        result, error = AnalyticsService.refresh_aggregations(start, end, commit=True)
        if error:
            current_app.logger.warning("Aggregation refresh degraded: %s", error)
            return jsonify({'success': True, 'degraded': True, 'message': error, 'data': result or {}}), 200
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        return _analytics_error('Aggregation refresh failed', e)
