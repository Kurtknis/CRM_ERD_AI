"""
Stock Transfer Routes for Inter-Branch Inventory Management
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.stock_transfer import StockTransfer, StockTransferItem
from app.models.branch import Branch
from app.models.employee import Employee
from app.models.product import Product
from app.models.inventory_movement import InventoryMovement
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
from datetime import datetime
import traceback

stock_transfer_bp = Blueprint('stock_transfer', __name__)

@stock_transfer_bp.route('/', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_stock_transfers():
    """Get stock transfers with filtering"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get query parameters
        status = request.args.get('status')
        from_branch_id = request.args.get('from_branch_id', type=int)
        to_branch_id = request.args.get('to_branch_id', type=int)
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Build query
        query = StockTransfer.query
        
        # Filter by accessible branches
        accessible_branch_ids = [employee.branch_id]
        if employee.is_branch_manager and employee.managed_branch_ids:
            accessible_branch_ids.extend(employee.managed_branch_ids)
        
        query = query.filter(
            (StockTransfer.from_branch_id.in_(accessible_branch_ids)) |
            (StockTransfer.to_branch_id.in_(accessible_branch_ids))
        )
        
        # Apply filters
        if status:
            query = query.filter(StockTransfer.status == status)
        if from_branch_id:
            query = query.filter(StockTransfer.from_branch_id == from_branch_id)
        if to_branch_id:
            query = query.filter(StockTransfer.to_branch_id == to_branch_id)
        
        # Paginate
        transfers = query.order_by(StockTransfer.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return success({
            'transfers': [transfer.to_dict() for transfer in transfers.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': transfers.total,
                'pages': transfers.pages,
                'has_next': transfers.has_next,
                'has_prev': transfers.has_prev
            }
        })
        
    except Exception as e:
        return fail("Failed to fetch stock transfers", details=str(e))

@stock_transfer_bp.route('/<int:transfer_id>', methods=['GET'])
@jwt_required()
def get_stock_transfer(transfer_id):
    """Get specific stock transfer details"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        transfer = StockTransfer.query.get_or_404(transfer_id)
        
        # Check access permissions
        if not _can_access_transfer(employee, transfer):
            return fail("Access denied to this transfer", status_code=403)
        
        return success(transfer.to_dict())
        
    except Exception as e:
        return fail("Failed to fetch stock transfer", details=str(e))

@stock_transfer_bp.route('/', methods=['POST'])
@jwt_required()
@role_required(['admin', 'manager'])
def create_stock_transfer():
    """Create new stock transfer request"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['from_branch_id', 'to_branch_id', 'items']
        for field in required_fields:
            if not data.get(field):
                return fail(f"Field '{field}' is required")
        
        from_branch_id = data['from_branch_id']
        to_branch_id = data['to_branch_id']
        
        # Validate branches
        from_branch = Branch.query.get(from_branch_id)
        to_branch = Branch.query.get(to_branch_id)
        
        if not from_branch or not to_branch:
            return fail("Invalid branch specified", status_code=400)
        
        if from_branch_id == to_branch_id:
            return fail("Source and destination branches cannot be the same", status_code=400)
        
        # Check permissions
        if not _can_create_transfer_from_branch(employee, from_branch_id):
            return fail("Access denied to transfer from this branch", status_code=403)
        
        # Validate items
        items_data = data['items']
        if not items_data or not isinstance(items_data, list):
            return fail("Items must be a non-empty array", status_code=400)
        
        # Validate each item
        for item in items_data:
            if not all(key in item for key in ['product_id', 'quantity_requested', 'unit_cost']):
                return fail("Each item must have product_id, quantity_requested, and unit_cost", status_code=400)
        
        # Check product availability and stock
        for item in items_data:
            product = Product.query.filter_by(
                id=item['product_id'],
                branch_id=from_branch_id,
                is_active=True
            ).first()
            
            if not product:
                return fail(f"Product {item['product_id']} not found or inactive in source branch", status_code=400)
            
            if product.stock_quantity < item['quantity_requested']:
                return fail(f"Insufficient stock for product {product.name}. Available: {product.stock_quantity}, Requested: {item['quantity_requested']}", status_code=400)
        
        # Create stock transfer
        transfer = StockTransfer(
            transfer_number=StockTransfer.generate_transfer_number(),
            from_branch_id=from_branch_id,
            to_branch_id=to_branch_id,
            status='pending',
            transfer_type=data.get('transfer_type', 'transfer'),
            requested_by=user_id,
            notes=data.get('notes'),
            urgency=data.get('urgency', 'normal')
        )
        
        db.session.add(transfer)
        db.session.flush()  # Get the transfer ID
        
        # Create transfer items
        for item_data in items_data:
            product = Product.query.get(item_data['product_id'])
            
            transfer_item = StockTransferItem(
                transfer_id=transfer.id,
                product_id=item_data['product_id'],
                quantity_requested=item_data['quantity_requested'],
                unit_cost=item_data['unit_cost'],
                transfer_cost=item_data.get('transfer_cost', 0)
            )
            
            db.session.add(transfer_item)
        
        db.session.commit()
        
        # Emit real-time notification
        from app import socketio_service
        if socketio_service:
            socketio_service.emit_stock_transfer_update({
                'type': 'created',
                'transfer_id': transfer.id,
                'transfer_number': transfer.transfer_number,
                'from_branch_id': from_branch_id,
                'to_branch_id': to_branch_id,
                'status': 'pending'
            })
        
        return success(transfer.to_dict(), status_code=201)
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to create stock transfer", details=str(e))

@stock_transfer_bp.route('/<int:transfer_id>/approve', methods=['POST'])
@jwt_required()
@role_required(['admin', 'manager'])
def approve_stock_transfer(transfer_id):
    """Approve stock transfer"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        transfer = StockTransfer.query.get_or_404(transfer_id)
        
        # Check if can approve
        if not transfer.can_approve(user_id):
            return fail("Cannot approve this transfer", status_code=403)
        
        if transfer.status != 'pending':
            return fail("Transfer is not in pending status", status_code=400)
        
        data = request.get_json()
        approval_notes = data.get('approval_notes', '')
        
        # Update transfer
        transfer.status = 'approved'
        transfer.approved_by = user_id
        transfer.approved_at = datetime.utcnow()
        transfer.approval_notes = approval_notes
        
        db.session.commit()
        
        # Emit real-time notification
        from app import socketio_service
        if socketio_service:
            socketio_service.emit_stock_transfer_update({
                'type': 'approved',
                'transfer_id': transfer.id,
                'transfer_number': transfer.transfer_number,
                'from_branch_id': transfer.from_branch_id,
                'to_branch_id': transfer.to_branch_id,
                'status': 'approved',
                'approved_by': user_id
            })
        
        return success(transfer.to_dict())
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to approve stock transfer", details=str(e))

@stock_transfer_bp.route('/<int:transfer_id>/ship', methods=['POST'])
@jwt_required()
@role_required(['admin', 'manager'])
def ship_stock_transfer(transfer_id):
    """Mark transfer as shipped"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        transfer = StockTransfer.query.get_or_404(transfer_id)
        
        if not _can_access_transfer(employee, transfer):
            return fail("Access denied to this transfer", status_code=403)
        
        if transfer.status != 'approved':
            return fail("Transfer must be approved before shipping", status_code=400)
        
        data = request.get_json()
        tracking_number = data.get('tracking_number')
        carrier_name = data.get('carrier_name')
        
        # Update transfer
        transfer.status = 'in_transit'
        transfer.shipped_by = user_id
        transfer.shipped_at = datetime.utcnow()
        transfer.tracking_number = tracking_number
        transfer.carrier_name = carrier_name
        
        # Create inventory movements for source branch
        for item in transfer.items:
            product = Product.query.get(item.product_id)
            
            # Create inventory movement (stock out)
            movement = InventoryMovement(
                branch_id=transfer.from_branch_id,
                product_id=item.product_id,
                movement_type='transfer_out',
                quantity=-int(item.quantity_requested),
                previous_quantity=product.stock_quantity,
                new_quantity=product.stock_quantity - int(item.quantity_requested),
                unit_cost=float(product.cost),
                reference_type='stock_transfer',
                reference_id=transfer.id,
                transfer_id=transfer.id,
                notes=f'Stock transfer to {transfer.to_branch.code}',
                created_by=user_id
            )
            
            db.session.add(movement)
            
            # Update product stock
            product.stock_quantity -= int(item.quantity_requested)
        
        db.session.commit()
        
        # Emit real-time notifications
        from app import socketio_service
        if socketio_service:
            socketio_service.emit_stock_transfer_update({
                'type': 'shipped',
                'transfer_id': transfer.id,
                'transfer_number': transfer.transfer_number,
                'from_branch_id': transfer.from_branch_id,
                'to_branch_id': transfer.to_branch_id,
                'status': 'in_transit',
                'tracking_number': tracking_number
            })
            
            # Emit inventory update for source branch
            socketio_service.emit_inventory_update({
                'type': 'stock_transfer_out',
                'transfer_id': transfer.id,
                'items': [item.to_dict() for item in transfer.items]
            }, transfer.from_branch_id)
        
        return success(transfer.to_dict())
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to ship stock transfer", details=str(e))

@stock_transfer_bp.route('/<int:transfer_id>/receive', methods=['POST'])
@jwt_required()
@role_required(['admin', 'manager'])
def receive_stock_transfer(transfer_id):
    """Receive stock transfer"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        transfer = StockTransfer.query.get_or_404(transfer_id)
        
        if not _can_access_transfer(employee, transfer):
            return fail("Access denied to this transfer", status_code=403)
        
        if transfer.status != 'in_transit':
            return fail("Transfer must be in transit before receiving", status_code=400)
        
        data = request.get_json()
        receiving_notes = data.get('receiving_notes', '')
        condition_notes = data.get('condition_notes', '')
        
        # Update transfer
        transfer.status = 'completed'
        transfer.received_by = user_id
        transfer.received_at = datetime.utcnow()
        transfer.receiving_notes = receiving_notes
        transfer.condition_notes = condition_notes
        
        # Create inventory movements for destination branch
        for item in transfer.items:
            product = Product.query.filter_by(
                id=item.product_id,
                branch_id=transfer.to_branch_id
            ).first()
            
            if not product:
                # Create product if it doesn't exist in destination branch
                source_product = Product.query.get(item.product_id)
                product = Product(
                    name=source_product.name,
                    description=source_product.description,
                    category=source_product.category,
                    sku=source_product.sku,
                    price=source_product.price,
                    cost=item.unit_cost,  # Use transfer cost
                    stock_quantity=0,
                    min_stock_level=source_product.min_stock_level,
                    max_stock_level=source_product.max_stock_level,
                    reorder_point=source_product.reorder_point,
                    reorder_quantity=source_product.reorder_quantity,
                    branch_id=transfer.to_branch_id,
                    is_active=True
                )
                db.session.add(product)
                db.session.flush()
            
            # Update item quantities
            item.quantity_shipped = item.quantity_requested
            item.quantity_received = item.quantity_requested
            item.condition_status = 'good'
            item.quality_notes = condition_notes
            
            # Create inventory movement (stock in)
            movement = InventoryMovement(
                branch_id=transfer.to_branch_id,
                product_id=item.product_id,
                movement_type='transfer_in',
                quantity=int(item.quantity_requested),
                previous_quantity=product.stock_quantity,
                new_quantity=product.stock_quantity + int(item.quantity_requested),
                unit_cost=float(item.unit_cost),
                reference_type='stock_transfer',
                reference_id=transfer.id,
                transfer_id=transfer.id,
                notes=f'Stock transfer from {transfer.from_branch.code}',
                created_by=user_id
            )
            
            db.session.add(movement)
            
            # Update product stock
            product.stock_quantity += int(item.quantity_requested)
        
        db.session.commit()
        
        # Emit real-time notifications
        from app import socketio_service
        if socketio_service:
            socketio_service.emit_stock_transfer_update({
                'type': 'received',
                'transfer_id': transfer.id,
                'transfer_number': transfer.transfer_number,
                'from_branch_id': transfer.from_branch_id,
                'to_branch_id': transfer.to_branch_id,
                'status': 'completed'
            })
            
            # Emit inventory update for destination branch
            socketio_service.emit_inventory_update({
                'type': 'stock_transfer_in',
                'transfer_id': transfer.id,
                'items': [item.to_dict() for item in transfer.items]
            }, transfer.to_branch_id)
        
        return success(transfer.to_dict())
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to receive stock transfer", details=str(e))

@stock_transfer_bp.route('/<int:transfer_id>/cancel', methods=['POST'])
@jwt_required()
@role_required(['admin', 'manager'])
def cancel_stock_transfer(transfer_id):
    """Cancel stock transfer"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        transfer = StockTransfer.query.get_or_404(transfer_id)
        
        if not _can_access_transfer(employee, transfer):
            return fail("Access denied to this transfer", status_code=403)
        
        if transfer.status not in ['pending', 'approved']:
            return fail("Cannot cancel transfer in current status", status_code=400)
        
        data = request.get_json()
        cancel_reason = data.get('reason', 'Cancelled by user')
        
        # Update transfer
        transfer.status = 'cancelled'
        
        # If already shipped, return stock to source branch
        if transfer.status == 'in_transit':
            for item in transfer.items:
                product = Product.query.filter_by(
                    id=item.product_id,
                    branch_id=transfer.from_branch_id
                ).first()
                
                if product:
                    product.stock_quantity += int(item.quantity_requested)
        
        db.session.commit()
        
        # Emit real-time notification
        from app import socketio_service
        if socketio_service:
            socketio_service.emit_stock_transfer_update({
                'type': 'cancelled',
                'transfer_id': transfer.id,
                'transfer_number': transfer.transfer_number,
                'from_branch_id': transfer.from_branch_id,
                'to_branch_id': transfer.to_branch_id,
                'status': 'cancelled',
                'reason': cancel_reason
            })
        
        return success(transfer.to_dict())
        
    except Exception as e:
        db.session.rollback()
        return fail("Failed to cancel stock transfer", details=str(e))

# Helper functions
def _can_access_transfer(employee, transfer):
    """Check if employee can access a transfer"""
    # Admin can access all transfers
    if employee.user.role == 'admin':
        return True
    
    # Check if transfer involves employee's accessible branches
    accessible_branch_ids = [employee.branch_id]
    if employee.is_branch_manager and employee.managed_branch_ids:
        accessible_branch_ids.extend(employee.managed_branch_ids)
    
    return (transfer.from_branch_id in accessible_branch_ids or 
            transfer.to_branch_id in accessible_branch_ids)

def _can_create_transfer_from_branch(employee, branch_id):
    """Check if employee can create transfer from a branch"""
    # Admin can transfer from any branch
    if employee.user.role == 'admin':
        return True
    
    # Manager can transfer from their branch or managed branches
    if employee.user.role == 'manager':
        if employee.branch_id == branch_id:
            return True
        if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
            return True
    
    return False
