"""
SQLAlchemy Enterprise Model Architecture - Quick Reference
==========================================================

QUICK ANSWERS FOR DEVELOPERS
"""

# ============================================================================
# 1. IMPORTING MODELS - ALWAYS USE CENTRALIZED IMPORT
# ============================================================================

# ✓ CORRECT - Import from app.models (centralized registry)
from app.models import (
    User, Product, PurchaseRequest, 
    PurchaseOrder, Vendor, Branch
)

# ✗ WRONG - Scattered imports (risks duplication)
from app.models.user import User
from app.models.product import Product
from app.models.procurement_workflow import PurchaseRequest  # No!


# ============================================================================
# 2. PROCUREMENT WORKFLOW MODELS - IMPORT RELATIONSHIP CHAIN
# ============================================================================

"""
Use this import structure in services/routes:

from app.models import (
    # Base models
    User, Branch, Employee,
    
    # Procurement workflow (order matters!)
    Vendor,                    # Supplier master data
    PurchaseRequest,          # User creates request
    PurchaseRequestItem,      # Line items on request
    PurchaseOrder,            # Approved PR becomes PO
    PurchaseOrderItem,        # Items in order
    PurchaseDelivery,         # Delivery tracking
    PurchaseDeliveryItem,     # Items delivered
    PurchaseInvoice,          # Invoice from vendor
    PurchasePayment,          # Payment made
)
"""


# ============================================================================
# 3. MODEL RELATIONSHIPS - QUICK REFERENCE
# ============================================================================

"""
RELATIONSHIP GRAPH:

Branch
  ├─ employees (1:N)
  ├─ products (1:N)
  ├─ sales (1:N)
  └─ purchase_requests (1:N)
  
User
  ├─ requested_purchases (requested_by FK)
  ├─ approved_purchases (approved_by FK)
  └─ received_deliveries (received_by FK)

Vendor (1:N) → PurchaseOrder
  └─ purchase_orders = relationship('PurchaseOrder', back_populates='vendor')

PurchaseRequest (1:1) → PurchaseOrder
  ├─ purchase_order = relationship('PurchaseOrder', back_populates='purchase_request')
  └─ items = relationship('PurchaseRequestItem', back_populates='purchase_request')

PurchaseOrder (1:N) → Vendor, PurchaseDelivery, PurchaseInvoice
  ├─ vendor = relationship('Vendor', back_populates='purchase_orders')
  ├─ purchase_request = relationship('PurchaseRequest', back_populates='purchase_order')
  ├─ items = relationship('PurchaseOrderItem', back_populates='purchase_order')
  ├─ deliveries = relationship('PurchaseDelivery', back_populates='purchase_order')
  └─ invoices = relationship('PurchaseInvoice', back_populates='purchase_order')

PurchaseDelivery (1:N) → PurchaseDeliveryItem → InventoryMovement
  └─ items = relationship('PurchaseDeliveryItem', back_populates='delivery')

PurchaseInvoice (1:N) → PurchasePayment
  └─ payments = relationship('PurchasePayment', back_populates='invoice')
"""


# ============================================================================
# 4. COMMON QUERIES - PATTERNS
# ============================================================================

from app import db
from sqlalchemy.orm import selectinload, joinedload

# Pattern 1: Get all PRs for a branch with items (avoid N+1)
def get_branch_prs_with_items(branch_id):
    return db.session.query(PurchaseRequest).options(
        selectinload(PurchaseRequest.items)
    ).filter(
        PurchaseRequest.branch_id == branch_id
    ).all()

# Pattern 2: Get approved PRs ready for PO creation
def get_approved_prs_pending_po(branch_id):
    return db.session.query(PurchaseRequest).filter(
        PurchaseRequest.branch_id == branch_id,
        PurchaseRequest.status == 'approved',
        PurchaseRequest.purchase_order == None  # No PO created yet
    ).all()

# Pattern 3: Get vendor with all orders (active only)
def get_vendor_with_orders(vendor_id):
    return db.session.query(Vendor).options(
        selectinload(Vendor.purchase_orders)
    ).filter(
        Vendor.id == vendor_id,
        Vendor.is_active == True
    ).first()

# Pattern 4: Get PO with complete workflow data
def get_po_complete(po_id):
    return db.session.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.purchase_request),
        joinedload(PurchaseOrder.vendor),
        selectinload(PurchaseOrder.items),
        selectinload(PurchaseOrder.deliveries),
        selectinload(PurchaseOrder.invoices)
    ).filter(
        PurchaseOrder.id == po_id
    ).first()


# ============================================================================
# 5. SERVICE LAYER PATTERN - HOW TO STRUCTURE PROCUREMENT SERVICES
# ============================================================================

"""
# app/services/procurement_service.py

from app import db
from app.models import (
    PurchaseRequest, PurchaseOrder, Vendor, Branch
)

class ProcurementService:
    
    # Use staticmethod for stateless operations
    @staticmethod
    def create_purchase_request(branch_id, title, description, items_data):
        '''Create new PR with items'''
        try:
            branch = Branch.query.get(branch_id)
            if not branch:
                raise ValueError(f'Branch {branch_id} not found')
            
            # Create PR
            pr = PurchaseRequest(
                branch=branch,
                title=title,
                description=description,
                pr_number=PurchaseRequest.generate_pr_number()
            )
            
            # Add items
            for item_data in items_data:
                item = PurchaseRequestItem(
                    item_name=item_data['name'],
                    quantity_requested=item_data['quantity'],
                    unit_cost=item_data['cost']
                )
                pr.items.append(item)
            
            db.session.add(pr)
            db.session.commit()
            
            return pr
        except Exception as e:
            db.session.rollback()
            raise
    
    @staticmethod
    def approve_purchase_request(pr_id, user_id, notes=''):
        '''Approve PR for ordering'''
        try:
            pr = PurchaseRequest.query.get(pr_id)
            if not pr:
                raise ValueError(f'PR {pr_id} not found')
            
            if pr.status != 'submitted':
                raise ValueError(f'Cannot approve PR in status {pr.status}')
            
            pr.status = 'approved'
            pr.workflow_stage = 'approval'
            pr.approved_by = user_id
            pr.approved_at = datetime.utcnow()
            pr.approval_notes = notes
            
            db.session.commit()
            return pr
        except Exception as e:
            db.session.rollback()
            raise
    
    @staticmethod
    def create_purchase_order(pr_id, vendor_id, user_id):
        '''Create PO from approved PR'''
        try:
            pr = PurchaseRequest.query.get(pr_id)
            if not pr:
                raise ValueError(f'PR {pr_id} not found')
            
            if pr.status != 'approved':
                raise ValueError(f'Cannot create PO: PR not approved')
            
            vendor = Vendor.query.get(vendor_id)
            if not vendor:
                raise ValueError(f'Vendor {vendor_id} not found')
            
            # Check no duplicate PO
            if pr.purchase_order:
                raise ValueError(f'PO already exists for this PR')
            
            # Create PO
            po = PurchaseOrder(
                po_number=PurchaseOrder.generate_po_number(),
                purchase_request=pr,
                vendor=vendor,
                branch=pr.branch,
                created_by=user_id
            )
            
            # Copy items from PR
            subtotal = 0
            for pr_item in pr.items:
                po_item = PurchaseOrderItem(
                    item_name=pr_item.item_name,
                    quantity=pr_item.quantity_requested,
                    unit_price=pr_item.unit_cost,
                    total_price=pr_item.quantity_requested * pr_item.unit_cost
                )
                po.items.append(po_item)
                subtotal += float(po_item.total_price)
            
            po.subtotal = subtotal
            po.total_amount = subtotal  # Add tax/shipping as needed
            
            # Update PR status
            pr.status = 'ordered'
            pr.workflow_stage = 'ordering'
            
            db.session.add(po)
            db.session.commit()
            
            return po
        except Exception as e:
            db.session.rollback()
            raise
"""


# ============================================================================
# 6. ROUTE LAYER PATTERN - HOW TO STRUCTURE PROCUREMENT ROUTES
# ============================================================================

"""
# app/routes/procurement_routes.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.procurement_service import ProcurementService
from app.utils.api_response import success, fail

procurement_bp = Blueprint('procurement', __name__)

@procurement_bp.route('/purchase-requests', methods=['POST'])
@jwt_required()
def create_purchase_request():
    '''Create new purchase request'''
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # Validate
        if not data.get('branch_id'):
            return fail('branch_id required', status_code=400), 400
        if not data.get('title'):
            return fail('title required', status_code=400), 400
        
        # Create via service
        pr = ProcurementService.create_purchase_request(
            branch_id=data['branch_id'],
            title=data['title'],
            description=data.get('description'),
            items_data=data.get('items', [])
        )
        
        return success(pr.to_dict()), 201
    except Exception as e:
        return fail(str(e), status_code=500), 500

@procurement_bp.route('/purchase-requests/<int:pr_id>/approve', methods=['POST'])
@jwt_required()
def approve_purchase_request(pr_id):
    '''Approve purchase request'''
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        pr = ProcurementService.approve_purchase_request(
            pr_id=pr_id,
            user_id=user_id,
            notes=data.get('notes', '')
        )
        
        return success(pr.to_dict()), 200
    except Exception as e:
        return fail(str(e), status_code=500), 500

@procurement_bp.route('/purchase-orders', methods=['POST'])
@jwt_required()
def create_purchase_order():
    '''Create purchase order from approved PR'''
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data.get('purchase_request_id'):
            return fail('purchase_request_id required', status_code=400), 400
        if not data.get('vendor_id'):
            return fail('vendor_id required', status_code=400), 400
        
        po = ProcurementService.create_purchase_order(
            pr_id=data['purchase_request_id'],
            vendor_id=data['vendor_id'],
            user_id=user_id
        )
        
        return success(po.to_dict()), 201
    except Exception as e:
        return fail(str(e), status_code=500), 500
"""


# ============================================================================
# 7. MODEL VALIDATION - USE THESE UTILITIES
# ============================================================================

from app.utils.model_registry import ModelRegistry

# Check for duplicates (run on app startup)
validation = ModelRegistry.validate_no_duplicates()
assert validation['valid'], f"Model validation failed: {validation}"

# Get all registered tables
tables = ModelRegistry.get_registered_tables()
print(f"Registered {len(tables)} tables")

# Get model info
info = ModelRegistry.get_model_info(PurchaseRequest)
print(info)

# Export diagnostics
ModelRegistry.export_registry_report('model_report.json')


# ============================================================================
# 8. MIGRATION WORKFLOW - WHEN CHANGING MODELS
# ============================================================================

"""
Step 1: Modify model in app/models/procurement_workflow.py

Step 2: Generate migration
$ flask db migrate -m "Add new field to PurchaseRequest"

Step 3: Review generated migration in alembic/versions/

Step 4: Apply migration
$ flask db upgrade

Step 5: Test in development
$ python -c "
from app import create_app, db
from app.models import PurchaseRequest
app = create_app('development')
with app.app_context():
    db.create_all()  # Safe - idempotent
    pr = PurchaseRequest(...)
    db.session.add(pr)
    db.session.commit()
    print(pr.to_dict())
"

Step 6: Verify with diagnostics
$ python -c "
from app import create_app
from app.utils.model_registry import ModelRegistry
app = create_app('development')
with app.app_context():
    ModelRegistry.print_startup_diagnostics()
"
"""


# ============================================================================
# 9. DEBUGGING - IF SOMETHING BREAKS
# ============================================================================

"""
ERROR: Table 'X' is already defined

CAUSE: Duplicate model registrations
FIX:
  1. Check app/models/__init__.py for duplicate imports
  2. Ensure only ONE class defines __tablename__ = 'X'
  3. Search entire models/ folder for duplicate __tablename__
  4. Restart development server completely
  5. Run: python -c "
       from app import create_app
       from app.utils.model_registry import ModelRegistry
       app = create_app('development')
       with app.app_context():
           validation = ModelRegistry.validate_no_duplicates()
           if not validation['valid']:
               print(validation)
     "


ERROR: Circular import

CAUSE: Model imports service, service imports model
FIX:
  1. Move import INSIDE the function
  2. Don't import at module level
  
  Example:
    # BAD
    from app.services.my_service import do_something
    class Model(db.Model):
        def method(self):
            do_something(self)
    
    # GOOD
    class Model(db.Model):
        def method(self):
            from app.services.my_service import do_something
            do_something(self)


ERROR: N+1 queries / slow performance

CAUSE: Loading related objects one-by-one in loop
FIX:
  Use selectinload or joinedload in query
  
  # BAD
  for order in PurchaseOrder.query.all():
      vendor = order.vendor  # Queries DB again!
  
  # GOOD
  orders = db.session.query(PurchaseOrder).options(
      selectinload(PurchaseOrder.vendor)
  ).all()
  for order in orders:
      vendor = order.vendor  # Already loaded


ERROR: Stale relationships in hot-reload

CAUSE: Flask reloads models, old relationships persist
FIX:
  1. Restart development server (Ctrl+C, python run.py)
  2. Don't rely on hot-reload for model changes
  3. Use validate_app_models() to check consistency
"""


# ============================================================================
# 10. PERFORMANCE TIPS
# ============================================================================

"""
TIP 1: Use lazy='dynamic' for large collections
  # Instead of loading all at once:
  branch.purchase_requests = relationship(...)  # ✗ Loads all
  
  # Use dynamic loading:
  branch.purchase_requests = relationship(..., lazy='dynamic')  # ✓
  
  # Then query as needed:
  prs = branch.purchase_requests.filter_by(status='approved').all()


TIP 2: Use selectinload/joinedload in queries
  # For single-level relationships:
  selectinload(Parent.children)
  
  # For multiple levels:
  selectinload(Parent.children).selectinload(Child.grandchildren)
  
  # For efficient joins:
  joinedload(Parent.child)  # Single SQL JOIN


TIP 3: Avoid accessing relationships in serialization
  # BAD - Triggers N+1 queries
  def to_dict(self):
      return {
          'vendor': self.vendor.to_dict(),  # Extra queries!
          'items': [i.to_dict() for i in self.items]
      }
  
  # GOOD - Use eager loading
  po = PurchaseOrder.query.options(
      selectinload(PurchaseOrder.vendor),
      selectinload(PurchaseOrder.items)
  ).get(po_id)
  return po.to_dict()  # No extra queries


TIP 4: Use exists() for existence checks
  # BAD - Loads full object
  if PurchaseOrder.query.filter_by(pr_id=pr_id).first():
      ...
  
  # GOOD - Just checks existence
  from sqlalchemy import exists
  if db.session.query(
      exists().where(PurchaseOrder.purchase_request_id == pr_id)
  ).scalar():
      ...


TIP 5: Batch operations
  # BAD - Multiple commits
  for item in items:
      db.session.add(item)
      db.session.commit()
  
  # GOOD - Single commit
  for item in items:
      db.session.add(item)
  db.session.commit()
"""


# ============================================================================
# 11. TESTING MODELS
# ============================================================================

"""
# tests/test_procurement_models.py

import pytest
from app import create_app, db
from app.models import PurchaseRequest, PurchaseOrder, Vendor
from app.utils.model_registry import ModelRegistry

@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

def test_models_properly_registered(app):
    '''Ensure no duplicate model registrations'''
    validation = ModelRegistry.validate_no_duplicates()
    assert validation['valid'], f"Model validation failed: {validation}"

def test_purchase_request_model_fields(app):
    '''Verify PurchaseRequest has all required fields'''
    expected_fields = [
        'id', 'pr_number', 'branch_id', 'title', 'status',
        'workflow_stage', 'requested_by', 'approved_by', 'items'
    ]
    for field in expected_fields:
        assert hasattr(PurchaseRequest, field), f"Missing field: {field}"

def test_purchase_request_workflow(app):
    '''Test PR workflow transitions'''
    from app.models import Branch, User
    
    branch = Branch(name='Test', code='TST')
    user = User(username='test', email='test@test.com', password_hash='xxx')
    
    db.session.add_all([branch, user])
    db.session.commit()
    
    # Create PR
    pr = PurchaseRequest(
        branch=branch,
        title='Test PR',
        pr_number='PR-2026-0001',
        requested_by=user.id,
        status='draft'
    )
    
    db.session.add(pr)
    db.session.commit()
    
    # Approve
    pr.status = 'submitted'
    pr.approved_by = user.id
    db.session.commit()
    
    # Verify
    assert pr.status == 'submitted'
    assert pr.approved_by == user.id
"""

