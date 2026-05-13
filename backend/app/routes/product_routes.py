from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.services.inventory_service import InventoryService


products_bp = Blueprint("products", __name__)


@products_bp.route("", methods=["GET"])
@products_bp.route("/", methods=["GET"])
@jwt_required()
def list_products():
    category = request.args.get("category")
    is_active_raw = request.args.get("is_active", "true")
    is_active = is_active_raw.lower() == "true" if is_active_raw is not None else True
    result, error = InventoryService.get_products(category=category, is_active=is_active)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(result or []), 200


@products_bp.route("/low-stock", methods=["GET"])
@jwt_required()
def low_stock_products():
    result, error = InventoryService.get_low_stock_products()
    if error:
        return jsonify({"error": error}), 400
    return jsonify(result or []), 200
