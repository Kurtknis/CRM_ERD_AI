from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.models import Sale, SaleItem, Product
from app import db
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import traceback

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/top-products', methods=['GET'])
@jwt_required()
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
def get_category_breakdown():
    """Get sales breakdown by product category"""
    try:
        # Query sales by category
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
