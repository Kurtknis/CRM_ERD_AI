"""
Financial Intelligence Routes for Advanced Financial Analytics
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models.employee import Employee
from app.services.financial_intelligence import FinancialIntelligenceService
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import traceback

financial_intelligence_bp = Blueprint('financial_intelligence', __name__)

@financial_intelligence_bp.route('/sku-profitability', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_sku_profitability():
    """Get SKU-level profitability analysis"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        profitability = FinancialIntelligenceService.calculate_sku_profitability(
            branch_id, start_date, end_date
        )
        
        return success(profitability)
        
    except Exception as e:
        return fail("Failed to get SKU profitability", details=str(e))

@financial_intelligence_bp.route('/cogs-analysis', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_cogs_analysis():
    """Get comprehensive COGS analysis"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        cogs_analysis = FinancialIntelligenceService.calculate_cogs_analysis(
            branch_id, start_date, end_date
        )
        
        if not cogs_analysis:
            return fail("Failed to analyze COGS", status_code=500)
        
        return success(cogs_analysis)
        
    except Exception as e:
        return fail("Failed to get COGS analysis", details=str(e))

@financial_intelligence_bp.route('/cashflow-projection', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_cashflow_projection():
    """Get cashflow projection for upcoming months"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        months_ahead = request.args.get('months_ahead', 6, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        projection = FinancialIntelligenceService.generate_cashflow_projection(
            branch_id, months_ahead
        )
        
        if not projection:
            return fail("Failed to generate cashflow projection", status_code=500)
        
        return success(projection)
        
    except Exception as e:
        return fail("Failed to get cashflow projection", details=str(e))

@financial_intelligence_bp.route('/expense-ratios', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_expense_ratios():
    """Get expense ratios and cost structure analysis"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        expense_ratios = FinancialIntelligenceService.analyze_expense_ratios(
            branch_id, start_date, end_date
        )
        
        if not expense_ratios:
            return fail("Failed to analyze expense ratios", status_code=500)
        
        return success(expense_ratios)
        
    except Exception as e:
        return fail("Failed to get expense ratios", details=str(e))

@financial_intelligence_bp.route('/operating-costs', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_operating_costs():
    """Get detailed operating costs analysis"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        operating_costs = FinancialIntelligenceService.calculate_operating_costs(
            branch_id, start_date, end_date
        )
        
        if not operating_costs:
            return fail("Failed to analyze operating costs", status_code=500)
        
        return success(operating_costs)
        
    except Exception as e:
        return fail("Failed to get operating costs", details=str(e))

@financial_intelligence_bp.route('/financial-report', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_financial_report():
    """Get comprehensive financial intelligence report"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        report = FinancialIntelligenceService.generate_financial_report(
            branch_id, start_date, end_date
        )
        
        if not report:
            return fail("Failed to generate financial report", status_code=500)
        
        return success(report)
        
    except Exception as e:
        return fail("Failed to get financial report", details=str(e))

@financial_intelligence_bp.route('/profit-margins/<int:product_id>', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_product_profit_margins(product_id):
    """Get detailed profit margin analysis for a specific product"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get SKU profitability for specific product
        sku_profitability = FinancialIntelligenceService.calculate_sku_profitability(
            branch_id, start_date, end_date
        )
        
        # Find the specific product
        product_data = None
        for sku in sku_profitability:
            if sku['product_id'] == product_id:
                product_data = sku
                break
        
        if not product_data:
            return fail("Product not found or no sales data", status_code=404)
        
        # Get additional analysis
        from app.services.inventory_intelligence import InventoryIntelligenceService
        demand_analysis = InventoryIntelligenceService.analyze_product_demand(
            product_id, branch_id, 90
        )
        
        # Combine analyses
        enhanced_analysis = {
            **product_data,
            'demand_analysis': demand_analysis,
            'recommendations': _generate_product_recommendations(product_data, demand_analysis)
        }
        
        return success(enhanced_analysis)
        
    except Exception as e:
        return fail("Failed to get product profit margins", details=str(e))

@financial_intelligence_bp.route('/category-performance', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_category_performance():
    """Get performance analysis by product category"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Parse dates if provided
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get financial report for category performance
        report = FinancialIntelligenceService.generate_financial_report(
            branch_id, start_date, end_date
        )
        
        if not report or 'category_performance' not in report:
            return fail("Failed to get category performance", status_code=500)
        
        # Enhance category data with additional insights
        category_performance = []
        for category, data in report['category_performance'].items():
            category_performance.append({
                'category': category,
                'total_revenue': data['total_revenue'],
                'total_profit': data['total_profit'],
                'product_count': data['product_count'],
                'avg_margin': data['avg_margin'],
                'revenue_per_product': data['total_revenue'] / data['product_count'] if data['product_count'] > 0 else 0,
                'performance_tier': _get_performance_tier(data['avg_margin'])
            })
        
        # Sort by total revenue
        category_performance.sort(key=lambda x: x['total_revenue'], reverse=True)
        
        return success({
            'category_performance': category_performance,
            'summary': {
                'total_categories': len(category_performance),
                'profitable_categories': len([c for c in category_performance if c['avg_margin'] > 0]),
                'top_category': category_performance[0]['category'] if category_performance else None
            }
        })
        
    except Exception as e:
        return fail("Failed to get category performance", details=str(e))

@financial_intelligence_bp.route('/budget-variance', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def get_budget_variance():
    """Get budget variance analysis (placeholder for future implementation)"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # This would require budget data - placeholder implementation
        return success({
            'message': 'Budget variance analysis not yet implemented',
            'status': 'placeholder',
            'branch_id': branch_id
        })
        
    except Exception as e:
        return fail("Failed to get budget variance", details=str(e))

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
    
    # Finance can access all branches for analysis
    if employee.user.role == 'finance':
        return True
    
    # Regular employees can only access their own branch
    return employee.branch_id == branch_id

def _generate_product_recommendations(product_data, demand_analysis):
    """Generate recommendations for a specific product"""
    recommendations = []
    
    if not product_data or not demand_analysis:
        return recommendations
    
    # Profit margin recommendations
    if product_data['profit_margin'] < 10:
        recommendations.append({
            'type': 'pricing',
            'priority': 'high',
            'message': f'Low profit margin ({product_data["profit_margin"]:.1f}%)',
            'action': 'Consider price increase or cost reduction'
        })
    elif product_data['profit_margin'] > 50:
        recommendations.append({
            'type': 'opportunity',
            'priority': 'medium',
            'message': f'High profit margin ({product_data["profit_margin"]:.1f}%)',
            'action': 'Consider increasing marketing or inventory'
        })
    
    # Inventory recommendations
    if product_data['days_of_inventory'] > 90:
        recommendations.append({
            'type': 'inventory',
            'priority': 'medium',
            'message': f'High inventory levels ({product_data["days_of_inventory"]:.1f} days)',
            'action': 'Reduce ordering to improve cash flow'
        })
    elif product_data['days_of_inventory'] < 7:
        recommendations.append({
            'type': 'inventory',
            'priority': 'high',
            'message': f'Low inventory levels ({product_data["days_of_inventory"]:.1f} days)',
            'action': 'Increase safety stock to prevent stockouts'
        })
    
    # Demand trend recommendations
    if demand_analysis.get('trend') == 'decreasing':
        recommendations.append({
            'type': 'demand',
            'priority': 'medium',
            'message': 'Decreasing demand trend detected',
            'action': 'Investigate causes and consider promotional activities'
        })
    elif demand_analysis.get('trend') == 'increasing':
        recommendations.append({
            'type': 'opportunity',
            'priority': 'low',
            'message': 'Increasing demand trend detected',
            'action': 'Ensure adequate inventory to meet demand'
        })
    
    return recommendations

def _get_performance_tier(avg_margin):
    """Get performance tier based on average margin"""
    if avg_margin >= 30:
        return 'excellent'
    elif avg_margin >= 20:
        return 'good'
    elif avg_margin >= 10:
        return 'average'
    elif avg_margin >= 0:
        return 'below_average'
    else:
        return 'poor'
