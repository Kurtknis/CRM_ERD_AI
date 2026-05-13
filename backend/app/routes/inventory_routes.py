from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.services.inventory_service import InventoryService
import traceback

inventory_bp = Blueprint('inventory', __name__)


@inventory_bp.route('/products', methods=['POST'])
@jwt_required()
def create_product():
    """Create new product"""
    try:
        data = request.get_json() or {}
        result, error = InventoryService.create_product(
            name=data.get('name'),
            category=data.get('category'),
            sku=data.get('sku'),
            price=data.get('price'),
            cost=data.get('cost'),
            stock_quantity=data.get('stock_quantity', 0),
            low_stock_threshold=data.get('low_stock_threshold'),
            min_stock_level=data.get('min_stock_level'),
            minimum_stock=data.get('minimum_stock', 10),
            branch_id=data.get('branch_id'),
            description=data.get('description'),
            image_url=data.get('image_url')
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 201
    except Exception as e:
        current_app.logger.error(f"Create product error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('/products', methods=['GET'])
@jwt_required()
def get_products():
    """Get all products"""
    try:
        category = request.args.get('category')
        is_active_raw = request.args.get('is_active', 'true')
        is_active = is_active_raw.lower() == 'true'

        result, error = InventoryService.get_products(category=category, is_active=is_active)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get products error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('', methods=['GET'])
@inventory_bp.route('/', methods=['GET'])
@jwt_required()
def get_inventory_overview():
    """Compatibility endpoint for /api/inventory."""
    return get_products()


@inventory_bp.route('/products/<int:product_id>', methods=['GET'])
@jwt_required()
def get_product(product_id):
    """Get product by ID"""
    try:
        result, error = InventoryService.get_product_by_id(product_id)

        if error:
            return jsonify({'error': error}), 404

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get product error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('/products/<int:product_id>', methods=['PUT'])
@jwt_required()
def update_product(product_id):
    """Update product"""
    try:
        data = request.get_json() or {}
        result, error = InventoryService.update_product(product_id, **data)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Update product error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('/products/<int:product_id>', methods=['DELETE'])
@jwt_required()
def delete_product(product_id):
    """Delete product (soft delete)"""
    try:
        result, error = InventoryService.delete_product(product_id)

        if error:
            return jsonify({'error': error}), 404

        return jsonify({'message': 'Product deleted successfully'}), 200
    except Exception as e:
        current_app.logger.error(f"Delete product error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('/low-stock', methods=['GET'])
@jwt_required()
def get_low_stock():
    """Get low stock products"""
    try:
        result, error = InventoryService.get_low_stock_products()

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get low stock error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('/stock-alerts', methods=['GET'])
@jwt_required()
def get_stock_alerts():
    """Get enterprise stock alerts with severity levels"""
    try:
        alerts, error = InventoryService.get_stock_alerts()
        if error:
            return jsonify({'error': error}), 400
        return jsonify({
            'alerts': alerts,
            'total': len(alerts),
            'critical_count': len([a for a in alerts if a['severity'] == 'critical']),
            'warning_count': len([a for a in alerts if a['severity'] == 'warning']),
            'out_of_stock_count': len([a for a in alerts if a['severity'] == 'out_of_stock'])
        }), 200
    except Exception as e:
        current_app.logger.error(f"Get stock alerts error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@inventory_bp.route('/movements', methods=['GET'])
@jwt_required()
def get_movements():
    """Get inventory movements"""
    try:
        product_id = request.args.get('product_id', type=int)
        limit = request.args.get('limit', 50, type=int) or 50
        limit = min(limit, 500)

        result, error = InventoryService.get_inventory_movements(product_id=product_id, limit=limit)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get movements error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500
