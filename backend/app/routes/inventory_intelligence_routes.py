"""
Inventory Intelligence Routes for Smart Inventory Management
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.employee import Employee
from app.services.inventory_intelligence import InventoryIntelligenceService
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import traceback

inventory_intelligence_bp = Blueprint('inventory_intelligence', __name__)

@inventory_intelligence_bp.route('/demand-analysis/<int:product_id>', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_demand_analysis(product_id):
    """Get demand analysis for a specific product"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        days_back = request.args.get('days_back', 90, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        analysis = InventoryIntelligenceService.analyze_product_demand(
            product_id, branch_id, days_back
        )
        
        if not analysis:
            return fail("Failed to analyze demand", status_code=500)
        
        return success(analysis)
        
    except Exception as e:
        return fail("Failed to get demand analysis", details=str(e))

@inventory_intelligence_bp.route('/reorder-recommendation/<int:product_id>', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_reorder_recommendation(product_id):
    """Get reorder recommendation for a specific product"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        recommendation = InventoryIntelligenceService.calculate_reorder_recommendation(
            product_id, branch_id
        )
        
        if not recommendation:
            return fail("Failed to calculate reorder recommendation", status_code=500)
        
        return success(recommendation)
        
    except Exception as e:
        return fail("Failed to get reorder recommendation", details=str(e))

@inventory_intelligence_bp.route('/dead-stock', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_dead_stock():
    """Get dead stock analysis"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        days_threshold = request.args.get('days_threshold', 30, type=int)
        min_stock = request.args.get('min_stock', 1, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        dead_stock = InventoryIntelligenceService.detect_dead_stock(
            branch_id, days_threshold, min_stock
        )
        
        return success(dead_stock)
        
    except Exception as e:
        return fail("Failed to get dead stock analysis", details=str(e))

@inventory_intelligence_bp.route('/fast-moving', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_fast_moving_products():
    """Get fast moving products analysis"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        days_back = request.args.get('days_back', 30, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        fast_moving = InventoryIntelligenceService.identify_fast_moving_products(
            branch_id, days_back
        )
        
        return success(fast_moving)
        
    except Exception as e:
        return fail("Failed to get fast moving products", details=str(e))

@inventory_intelligence_bp.route('/report', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_inventory_report():
    """Get comprehensive inventory intelligence report"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        report = InventoryIntelligenceService.generate_inventory_report(branch_id)
        
        if not report:
            return fail("Failed to generate inventory report", status_code=500)
        
        return success(report)
        
    except Exception as e:
        return fail("Failed to get inventory report", details=str(e))

@inventory_intelligence_bp.route('/update-intelligence', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def update_product_intelligence():
    """Update intelligence fields for products (admin only)"""
    try:
        data = request.get_json()
        branch_id = data.get('branch_id')  # Optional, if not provided updates all branches
        
        updated_count = InventoryIntelligenceService.update_product_intelligence(branch_id)
        
        return success({
            'message': f'Updated intelligence for {updated_count} products',
            'updated_count': updated_count
        })
        
    except Exception as e:
        return fail("Failed to update product intelligence", details=str(e))

@inventory_intelligence_bp.route('/bulk-recommendations', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_bulk_reorder_recommendations():
    """Get reorder recommendations for multiple products"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        product_ids = request.args.getlist('product_ids', type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        if not product_ids:
            return fail("Product IDs are required", status_code=400)
        
        recommendations = []
        for product_id in product_ids:
            rec = InventoryIntelligenceService.calculate_reorder_recommendation(
                product_id, branch_id
            )
            if rec:
                rec['product_id'] = product_id
                recommendations.append(rec)
        
        return success(recommendations)
        
    except Exception as e:
        return fail("Failed to get bulk reorder recommendations", details=str(e))

@inventory_intelligence_bp.route('/inventory-optimization', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_inventory_optimization():
    """Get inventory optimization suggestions"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get comprehensive report
        report = InventoryIntelligenceService.generate_inventory_report(branch_id)
        
        if not report:
            return fail("Failed to generate optimization data", status_code=500)
        
        # Extract optimization suggestions
        suggestions = []
        
        # Urgent reorders
        for rec in report['reorder_recommendations']:
            if rec['reorder_recommendation']['urgency'] in ['critical', 'high']:
                suggestions.append({
                    'type': 'urgent_reorder',
                    'priority': 'high',
                    'product_id': rec['product_id'],
                    'product_name': rec['product_name'],
                    'message': f"Urgent reorder needed for {rec['product_name']}",
                    'details': rec['reorder_recommendation'],
                    'potential_impact': 'stockout_risk'
                })
        
        # Dead stock actions
        for dead_stock in report['dead_stock_products']:
            if dead_stock['severity'] in ['critical', 'high']:
                suggestions.append({
                    'type': 'dead_stock_action',
                    'priority': 'medium',
                    'product_id': dead_stock['product_id'],
                    'product_name': dead_stock['product_name'],
                    'message': f"Consider discounting {dead_stock['product_name']} - {dead_stock['days_since_last_sale']} days since last sale",
                    'details': dead_stock,
                    'potential_impact': 'inventory_cost_reduction'
                })
        
        # Fast moving stock optimization
        for fast_moving in report['fast_moving_products']:
            if fast_moving['days_of_stock'] < 7:
                suggestions.append({
                    'type': 'fast_moving_optimization',
                    'priority': 'medium',
                    'product_id': fast_moving['product_id'],
                    'product_name': fast_moving['product_name'],
                    'message': f"Increase stock for fast-moving {fast_moving['product_name']} - only {fast_moving['days_of_stock']:.1f} days left",
                    'details': fast_moving,
                    'potential_impact': 'sales_optimization'
                })
        
        # Sort suggestions by priority
        priority_order = {'high': 1, 'medium': 2, 'low': 3}
        suggestions.sort(key=lambda x: priority_order.get(x['priority'], 3))
        
        return success({
            'suggestions': suggestions,
            'summary': report['summary'],
            'generated_at': report['generated_at']
        })
        
    except Exception as e:
        return fail("Failed to get inventory optimization", details=str(e))

# Helper functions
def _can_access_branch(employee, branch_id):
    """Check if employee can access a branch"""
    # Admin can access all branches
    if employee.user.role == 'admin':
        return True
    
    # Manager can access their branch and managed branches
    if employee.user.role == 'manager':
        if employee.branch_id == branch_id:
            return True
        if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
            return True
    
    # Regular employees can only access their own branch
    return employee.branch_id == branch_id
