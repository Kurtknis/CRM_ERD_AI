"""
Branch Management Routes for Multi-Branch Operations
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.branch import Branch
from app.models.employee import Employee
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import traceback

branch_bp = Blueprint('branch', __name__)

@branch_bp.route('/', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_branches():
    """Get all branches (admin/manager only)"""
    try:
        branches = Branch.get_active_branches()
        return success([branch.to_dict() for branch in branches])
    except Exception as e:
        return fail("Failed to fetch branches", details=str(e))

@branch_bp.route('/<int:branch_id>', methods=['GET'])
@jwt_required()
def get_branch(branch_id):
    """Get specific branch details"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        # Check access permissions
        if not employee or not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        branch = Branch.query.get_or_404(branch_id)
        return success(branch.to_dict())
    except Exception as e:
        return fail("Failed to fetch branch", details=str(e))

@branch_bp.route('/', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def create_branch():
    """Create new branch (admin only)"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'code']
        for field in required_fields:
            if not data.get(field):
                return fail(f"Field '{field}' is required")
        
        # Check if branch code already exists
        if Branch.get_by_code(data['code']):
            return fail("Branch code already exists", status_code=400)
        
        # Create branch
        branch = Branch(
            name=data['name'],
            code=data['code'],
            address=data.get('address'),
            phone=data.get('phone'),
            email=data.get('email'),
            manager_name=data.get('manager_name'),
            manager_contact=data.get('manager_contact'),
            tax_id=data.get('tax_id'),
            business_license=data.get('business_license'),
            timezone=data.get('timezone', 'Asia/Jakarta'),
            currency=data.get('currency', 'IDR'),
            opening_time=data.get('opening_time', '08:00'),
            closing_time=data.get('closing_time', '22:00'),
            is_main_branch=data.get('is_main_branch', False)
        )
        
        db.session.add(branch)
        db.session.commit()
        
        return success(branch.to_dict(), status_code=201)
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to create branch", details=str(e))

@branch_bp.route('/<int:branch_id>', methods=['PUT'])
@jwt_required()
@role_required(['admin', 'manager'])
def update_branch(branch_id):
    """Update branch details"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        # Check access permissions
        if not employee or not _can_manage_branch(employee, branch_id):
            return fail("Access denied to manage this branch", status_code=403)
        
        branch = Branch.query.get_or_404(branch_id)
        data = request.get_json()
        
        # Update fields
        updatable_fields = [
            'name', 'address', 'phone', 'email', 'manager_name', 'manager_contact',
            'tax_id', 'business_license', 'timezone', 'currency', 'opening_time',
            'closing_time', 'is_active'
        ]
        
        for field in updatable_fields:
            if field in data:
                setattr(branch, field, data[field])
        
        # Only admin can change is_main_branch
        if employee.user.role == 'admin' and 'is_main_branch' in data:
            branch.is_main_branch = data['is_main_branch']
        
        db.session.commit()
        return success(branch.to_dict())
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to update branch", details=str(e))

@branch_bp.route('/<int:branch_id>', methods=['DELETE'])
@jwt_required()
@role_required(['admin'])
def delete_branch(branch_id):
    """Delete branch (admin only)"""
    try:
        branch = Branch.query.get_or_404(branch_id)
        
        # Don't allow deletion of main branch
        if branch.is_main_branch:
            return fail("Cannot delete main branch", status_code=400)
        
        # Check if branch has active employees or inventory
        from app.models.product import Product
        from app.models.employee import Employee
        
        employee_count = Employee.query.filter_by(branch_id=branch_id, status='active').count()
        product_count = Product.query.filter_by(branch_id=branch_id, is_active=True).count()
        
        if employee_count > 0 or product_count > 0:
            return fail("Cannot delete branch with active employees or inventory", status_code=400)
        
        db.session.delete(branch)
        db.session.commit()
        
        return success({"message": "Branch deleted successfully"})
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to delete branch", details=str(e))

@branch_bp.route('/user/accessible', methods=['GET'])
@jwt_required()
def get_user_branches():
    """Get branches accessible to current user"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        accessible_branches = []
        
        # Add user's primary branch
        if employee.branch:
            accessible_branches.append(employee.branch.to_dict())
        
        # Add managed branches if user is a branch manager
        if employee.is_branch_manager and employee.managed_branch_ids:
            managed_branches = Branch.query.filter(
                Branch.id.in_(employee.managed_branch_ids),
                Branch.is_active == True
            ).all()
            accessible_branches.extend([branch.to_dict() for branch in managed_branches])
        
        # Remove duplicates
        seen_ids = set()
        unique_branches = []
        for branch in accessible_branches:
            if branch['id'] not in seen_ids:
                seen_ids.add(branch['id'])
                unique_branches.append(branch)
        
        return success(unique_branches)
        
    except Exception as e:
        return fail("Failed to fetch accessible branches", details=str(e))

@branch_bp.route('/<int:branch_id>/employees', methods=['GET'])
@jwt_required()
def get_branch_employees(branch_id):
    """Get employees for a specific branch"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        # Check access permissions
        if not employee or not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        employees = Employee.get_by_branch(branch_id)
        return success([emp.to_dict() for emp in employees])
        
    except Exception as e:
        return fail("Failed to fetch branch employees", details=str(e))

@branch_bp.route('/<int:branch_id>/inventory-summary', methods=['GET'])
@jwt_required()
def get_branch_inventory_summary(branch_id):
    """Get inventory summary for a branch"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        # Check access permissions
        if not employee or not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        from app.models.product import Product
        from sqlalchemy import func, and_
        
        # Get inventory statistics
        total_products = Product.query.filter_by(branch_id=branch_id, is_active=True).count()
        low_stock_products = Product.query.filter(
            and_(
                Product.branch_id == branch_id,
                Product.is_active == True,
                Product.stock_quantity <= Product.min_stock_level
            )
        ).count()
        out_of_stock = Product.query.filter(
            and_(
                Product.branch_id == branch_id,
                Product.is_active == True,
                Product.stock_quantity == 0
            )
        ).count()
        dead_stock = Product.query.filter(
            and_(
                Product.branch_id == branch_id,
                Product.is_active == True,
                Product.days_since_last_sale >= 30
            )
        ).count()
        
        # Calculate total inventory value
        inventory_value = db.session.query(
            func.sum(Product.stock_quantity * Product.cost)
        ).filter(
            and_(
                Product.branch_id == branch_id,
                Product.is_active == True
            )
        ).scalar() or 0
        
        summary = {
            'total_products': total_products,
            'low_stock_products': low_stock_products,
            'out_of_stock': out_of_stock,
            'dead_stock': dead_stock,
            'inventory_value': float(inventory_value)
        }
        
        return success(summary)
        
    except Exception as e:
        return fail("Failed to fetch inventory summary", details=str(e))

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

def _can_manage_branch(employee, branch_id):
    """Check if employee can manage a branch"""
    # Admin can manage all branches
    if employee.user.role == 'admin':
        return True
    
    # Manager can manage their branch and managed branches
    if employee.user.role == 'manager':
        if employee.branch_id == branch_id:
            return True
        if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
            return True
    
    return False
