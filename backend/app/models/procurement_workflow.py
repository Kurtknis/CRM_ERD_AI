"""
Enhanced Procurement Workflow Models
Complete PR → Approval → PO → Delivery → Invoice → Payment flow
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric, Date, ForeignKey, Index
from sqlalchemy.orm import relationship
from app import db

class PurchaseRequest(db.Model):
    """Enhanced Purchase Request with workflow tracking"""
    __tablename__ = 'purchase_requests'
    
    id = Column(Integer, primary_key=True)
    pr_number = Column(String(50), unique=True, nullable=False, index=True)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False, index=True)
    
    # Request details
    title = Column(String(200), nullable=False)
    description = Column(Text)
    priority = Column(String(20), default='normal')  # low, normal, high, urgent
    category = Column(String(50))  # raw_materials, consumables, equipment, services
    
    # Workflow status
    status = Column(String(20), default='draft', index=True)  # draft, submitted, approved, rejected, ordered, delivered, completed, cancelled
    workflow_stage = Column(String(20), default='request')  # request, approval, ordering, delivery, invoicing, payment, completed
    
    # Requester information
    requested_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    request_date = Column(DateTime, default=datetime.utcnow)
    needed_by_date = Column(Date)  # When items are needed
    
    # Approval information
    approved_by = Column(Integer, ForeignKey('users.id'))
    approved_at = Column(DateTime)
    approval_notes = Column(Text)
    
    # Purchase Order information
    po_number = Column(String(50))  # Links to PurchaseOrder
    ordered_at = Column(DateTime)
    expected_delivery_date = Column(Date)
    
    # Delivery information
    delivered_at = Column(DateTime)
    delivery_notes = Column(Text)
    received_by = Column(Integer, ForeignKey('users.id'))
    
    # Invoice information
    invoice_number = Column(String(50))
    invoice_date = Column(Date)
    invoice_amount = Column(Numeric(15, 2))
    invoice_received_at = Column(DateTime)
    
    # Payment information
    paid_at = Column(DateTime)
    payment_method = Column(String(20))
    payment_reference = Column(String(100))
    
    # Financial summary
    estimated_total = Column(Numeric(15, 2))
    actual_total = Column(Numeric(15, 2))
    
    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    branch = relationship('Branch', back_populates='purchase_requests')
    requester = relationship('User', foreign_keys=[requested_by])
    approver = relationship('User', foreign_keys=[approved_by])
    receiver = relationship('User', foreign_keys=[received_by])
    items = relationship('PurchaseRequestItem', back_populates='purchase_request', cascade='all, delete-orphan')
    purchase_order = relationship('PurchaseOrder', back_populates='purchase_request', uselist=False)
    
    def __repr__(self):
        return f'<PurchaseRequest {self.pr_number}: {self.status}>'
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'pr_number': self.pr_number,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'title': self.title,
            'description': self.description,
            'priority': self.priority,
            'category': self.category,
            'status': self.status,
            'workflow_stage': self.workflow_stage,
            'requested_by': self.requested_by,
            'requester_name': self.requester.username if self.requester else None,
            'request_date': self.request_date.isoformat() if self.request_date else None,
            'needed_by_date': self.needed_by_date.isoformat() if self.needed_by_date else None,
            'approved_by': self.approved_by,
            'approver_name': self.approver.username if self.approver else None,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'approval_notes': self.approval_notes,
            'po_number': self.po_number,
            'ordered_at': self.ordered_at.isoformat() if self.ordered_at else None,
            'expected_delivery_date': self.expected_delivery_date.isoformat() if self.expected_delivery_date else None,
            'delivered_at': self.delivered_at.isoformat() if self.delivered_at else None,
            'delivery_notes': self.delivery_notes,
            'received_by': self.received_by,
            'receiver_name': self.receiver.username if self.receiver else None,
            'invoice_number': self.invoice_number,
            'invoice_date': self.invoice_date.isoformat() if self.invoice_date else None,
            'invoice_amount': float(self.invoice_amount) if self.invoice_amount else None,
            'invoice_received_at': self.invoice_received_at.isoformat() if self.invoice_received_at else None,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'payment_method': self.payment_method,
            'payment_reference': self.payment_reference,
            'estimated_total': float(self.estimated_total) if self.estimated_total else None,
            'actual_total': float(self.actual_total) if self.actual_total else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'items': [item.to_dict() for item in self.items]
        }
    
    @classmethod
    def generate_pr_number(cls):
        """Generate unique PR number"""
        year = datetime.now().year
        last_pr = cls.query.filter(
            cls.pr_number.like(f'PR-{year}-%')
        ).order_by(cls.pr_number.desc()).first()
        
        if last_pr:
            last_number = int(last_pr.pr_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f'PR-{year}-{new_number:04d}'
    
    def can_approve(self, user_id):
        """Check if user can approve this PR"""
        return self.status == 'submitted'
    
    def can_create_po(self, user_id):
        """Check if user can create PO for this PR"""
        return self.status == 'approved'
    
    def can_receive_delivery(self, user_id):
        """Check if user can receive delivery"""
        return self.status == 'ordered'
    
    def can_process_invoice(self, user_id):
        """Check if user can process invoice"""
        return self.status == 'delivered'
    
    def can_make_payment(self, user_id):
        """Check if user can make payment"""
        return self.status == 'invoiced'


class PurchaseRequestItem(db.Model):
    """Individual items in a purchase request"""
    __tablename__ = 'purchase_request_items'
    
    id = Column(Integer, primary_key=True)
    purchase_request_id = Column(Integer, ForeignKey('purchase_requests.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'))
    item_name = Column(String(200), nullable=False)  # Item description
    sku = Column(String(50))
    
    # Quantity and pricing
    quantity_requested = Column(Numeric(10, 2), nullable=False)
    quantity_ordered = Column(Numeric(10, 2), default=0)
    quantity_delivered = Column(Numeric(10, 2), default=0)
    
    unit_cost = Column(Numeric(15, 2), nullable=False)
    total_cost = Column(Numeric(15, 2), nullable=False)
    
    # Specifications
    specifications = Column(Text)  # Technical specs, requirements
    brand_preference = Column(String(100))
    quality_requirements = Column(Text)
    
    # Delivery requirements
    delivery_location = Column(String(200))
    special_instructions = Column(Text)
    
    # Status tracking
    status = Column(String(20), default='pending')  # pending, ordered, delivered, cancelled
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    purchase_request = relationship('PurchaseRequest', back_populates='items')
    product = relationship('Product')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'purchase_request_id': self.purchase_request_id,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'item_name': self.item_name,
            'sku': self.sku,
            'quantity_requested': float(self.quantity_requested),
            'quantity_ordered': float(self.quantity_ordered),
            'quantity_delivered': float(self.quantity_delivered),
            'unit_cost': float(self.unit_cost),
            'total_cost': float(self.total_cost),
            'specifications': self.specifications,
            'brand_preference': self.brand_preference,
            'quality_requirements': self.quality_requirements,
            'delivery_location': self.delivery_location,
            'special_instructions': self.special_instructions,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class PurchaseOrder(db.Model):
    """Purchase Order for approved purchase requests"""
    __tablename__ = 'purchase_orders'
    
    id = Column(Integer, primary_key=True)
    po_number = Column(String(50), unique=True, nullable=False, index=True)
    purchase_request_id = Column(Integer, ForeignKey('purchase_requests.id'), nullable=False)
    vendor_id = Column(Integer, ForeignKey('vendors.id'), nullable=False)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False, index=True)
    
    # Order details
    order_date = Column(DateTime, default=datetime.utcnow)
    expected_delivery_date = Column(Date)
    actual_delivery_date = Column(Date)
    
    # Financial details
    subtotal = Column(Numeric(15, 2), nullable=False)
    tax_amount = Column(Numeric(15, 2), default=0)
    shipping_cost = Column(Numeric(15, 2), default=0)
    total_amount = Column(Numeric(15, 2), nullable=False)
    
    # Status tracking
    status = Column(String(20), default='draft')  # draft, sent, confirmed, shipped, delivered, completed, cancelled
    payment_terms = Column(String(50))  # NET 30, NET 60, etc.
    delivery_terms = Column(String(100))
    
    # Contact information
    vendor_contact = Column(String(100))
    vendor_phone = Column(String(20))
    vendor_email = Column(String(120))
    
    # Internal tracking
    created_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    approved_by = Column(Integer, ForeignKey('users.id'))
    approved_at = Column(DateTime)
    
    # Notes and attachments
    notes = Column(Text)
    terms_conditions = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    purchase_request = relationship('PurchaseRequest', back_populates='purchase_order')
    vendor = relationship('Vendor', back_populates='purchase_orders')
    branch = relationship('Branch')
    creator = relationship('User', foreign_keys=[created_by])
    approver = relationship('User', foreign_keys=[approved_by])
    items = relationship('PurchaseOrderItem', back_populates='purchase_order', cascade='all, delete-orphan')
    deliveries = relationship('PurchaseDelivery', back_populates='purchase_order', cascade='all, delete-orphan')
    invoices = relationship('PurchaseInvoice', back_populates='purchase_order', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<PurchaseOrder {self.po_number}: {self.status}>'
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'po_number': self.po_number,
            'purchase_request_id': self.purchase_request_id,
            'pr_number': self.purchase_request.pr_number if self.purchase_request else None,
            'vendor_id': self.vendor_id,
            'vendor_name': self.vendor.name if self.vendor else None,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'order_date': self.order_date.isoformat() if self.order_date else None,
            'expected_delivery_date': self.expected_delivery_date.isoformat() if self.expected_delivery_date else None,
            'actual_delivery_date': self.actual_delivery_date.isoformat() if self.actual_delivery_date else None,
            'subtotal': float(self.subtotal),
            'tax_amount': float(self.tax_amount),
            'shipping_cost': float(self.shipping_cost),
            'total_amount': float(self.total_amount),
            'status': self.status,
            'payment_terms': self.payment_terms,
            'delivery_terms': self.delivery_terms,
            'vendor_contact': self.vendor_contact,
            'vendor_phone': self.vendor_phone,
            'vendor_email': self.vendor_email,
            'created_by': self.created_by,
            'creator_name': self.creator.username if self.creator else None,
            'approved_by': self.approved_by,
            'approver_name': self.approver.username if self.approver else None,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'notes': self.notes,
            'terms_conditions': self.terms_conditions,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'items': [item.to_dict() for item in self.items],
            'deliveries': [delivery.to_dict() for delivery in self.deliveries],
            'invoices': [invoice.to_dict() for invoice in self.invoices]
        }
    
    @classmethod
    def generate_po_number(cls):
        """Generate unique PO number"""
        year = datetime.now().year
        last_po = cls.query.filter(
            cls.po_number.like(f'PO-{year}-%')
        ).order_by(cls.po_number.desc()).first()
        
        if last_po:
            last_number = int(last_po.po_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f'PO-{year}-{new_number:04d}'


class PurchaseOrderItem(db.Model):
    """Items in a purchase order"""
    __tablename__ = 'purchase_order_items'
    
    id = Column(Integer, primary_key=True)
    purchase_order_id = Column(Integer, ForeignKey('purchase_orders.id'), nullable=False)
    pr_item_id = Column(Integer, ForeignKey('purchase_request_items.id'))  # Link to PR item
    
    item_name = Column(String(200), nullable=False)
    sku = Column(String(50))
    quantity = Column(Numeric(10, 2), nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    total_price = Column(Numeric(15, 2), nullable=False)
    
    # Specifications
    specifications = Column(Text)
    
    # Delivery tracking
    quantity_delivered = Column(Numeric(10, 2), default=0)
    delivery_status = Column(String(20), default='pending')  # pending, partial, complete
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    purchase_order = relationship('PurchaseOrder', back_populates='items')
    pr_item = relationship('PurchaseRequestItem')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'purchase_order_id': self.purchase_order_id,
            'pr_item_id': self.pr_item_id,
            'item_name': self.item_name,
            'sku': self.sku,
            'quantity': float(self.quantity),
            'unit_price': float(self.unit_price),
            'total_price': float(self.total_price),
            'specifications': self.specifications,
            'quantity_delivered': float(self.quantity_delivered),
            'delivery_status': self.delivery_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class PurchaseDelivery(db.Model):
    """Purchase order delivery tracking"""
    __tablename__ = 'purchase_deliveries'
    
    id = Column(Integer, primary_key=True)
    purchase_order_id = Column(Integer, ForeignKey('purchase_orders.id'), nullable=False)
    delivery_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # Delivery details
    delivery_date = Column(DateTime, default=datetime.utcnow)
    carrier_name = Column(String(100))
    tracking_number = Column(String(100))
    received_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # Delivery status
    status = Column(String(20), default='pending')  # pending, in_transit, delivered, partial
    delivery_notes = Column(Text)
    condition_notes = Column(Text)  # Any damage or issues
    
    # Financial
    delivery_cost = Column(Numeric(15, 2), default=0)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    purchase_order = relationship('PurchaseOrder', back_populates='deliveries')
    receiver = relationship('User')
    items = relationship('PurchaseDeliveryItem', back_populates='delivery', cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'purchase_order_id': self.purchase_order_id,
            'po_number': self.purchase_order.po_number if self.purchase_order else None,
            'delivery_number': self.delivery_number,
            'delivery_date': self.delivery_date.isoformat() if self.delivery_date else None,
            'carrier_name': self.carrier_name,
            'tracking_number': self.tracking_number,
            'received_by': self.received_by,
            'receiver_name': self.receiver.username if self.receiver else None,
            'status': self.status,
            'delivery_notes': self.delivery_notes,
            'condition_notes': self.condition_notes,
            'delivery_cost': float(self.delivery_cost),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'items': [item.to_dict() for item in self.items]
        }
    
    @classmethod
    def generate_delivery_number(cls):
        """Generate unique delivery number"""
        year = datetime.now().year
        last_delivery = cls.query.filter(
            cls.delivery_number.like(f'DEL-{year}-%')
        ).order_by(cls.delivery_number.desc()).first()
        
        if last_delivery:
            last_number = int(last_delivery.delivery_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f'DEL-{year}-{new_number:04d}'


class PurchaseDeliveryItem(db.Model):
    """Items in a purchase delivery"""
    __tablename__ = 'purchase_delivery_items'
    
    id = Column(Integer, primary_key=True)
    delivery_id = Column(Integer, ForeignKey('purchase_deliveries.id'), nullable=False)
    po_item_id = Column(Integer, ForeignKey('purchase_order_items.id'), nullable=False)
    
    quantity_delivered = Column(Numeric(10, 2), nullable=False)
    quantity_accepted = Column(Numeric(10, 2), nullable=False)
    quantity_rejected = Column(Numeric(10, 2), default=0)
    
    # Quality control
    condition_status = Column(String(20), default='good')  # good, damaged, expired, wrong_item
    quality_notes = Column(Text)
    rejection_reason = Column(Text)
    
    # Inventory update
    inventory_updated = Column(Boolean, default=False)
    inventory_movement_id = Column(Integer, ForeignKey('inventory_movements.id'))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    delivery = relationship('PurchaseDelivery', back_populates='items')
    po_item = relationship('PurchaseOrderItem')
    inventory_movement = relationship('InventoryMovement')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'delivery_id': self.delivery_id,
            'po_item_id': self.po_item_id,
            'quantity_delivered': float(self.quantity_delivered),
            'quantity_accepted': float(self.quantity_accepted),
            'quantity_rejected': float(self.quantity_rejected),
            'condition_status': self.condition_status,
            'quality_notes': self.quality_notes,
            'rejection_reason': self.rejection_reason,
            'inventory_updated': self.inventory_updated,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class PurchaseInvoice(db.Model):
    """Purchase invoice tracking"""
    __tablename__ = 'purchase_invoices'
    
    id = Column(Integer, primary_key=True)
    purchase_order_id = Column(Integer, ForeignKey('purchase_orders.id'), nullable=False)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # Invoice details
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date)
    received_date = Column(DateTime, default=datetime.utcnow)
    
    # Financial details
    subtotal = Column(Numeric(15, 2), nullable=False)
    tax_amount = Column(Numeric(15, 2), default=0)
    shipping_cost = Column(Numeric(15, 2), default=0)
    total_amount = Column(Numeric(15, 2), nullable=False)
    
    # Status tracking
    status = Column(String(20), default='pending')  # pending, approved, paid, disputed, cancelled
    payment_status = Column(String(20), default='unpaid')  # unpaid, partially_paid, paid, overdue
    
    # Payment details
    paid_amount = Column(Numeric(15, 2), default=0)
    paid_date = Column(DateTime)
    payment_method = Column(String(20))
    payment_reference = Column(String(100))
    
    # Approval workflow
    approved_by = Column(Integer, ForeignKey('users.id'))
    approved_at = Column(DateTime)
    approval_notes = Column(Text)
    
    # Notes and attachments
    notes = Column(Text)
    attachment_url = Column(String(500))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    purchase_order = relationship('PurchaseOrder', back_populates='invoices')
    approver = relationship('User')
    payments = relationship('PurchasePayment', back_populates='invoice', cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'purchase_order_id': self.purchase_order_id,
            'po_number': self.purchase_order.po_number if self.purchase_order else None,
            'invoice_number': self.invoice_number,
            'invoice_date': self.invoice_date.isoformat() if self.invoice_date else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'received_date': self.received_date.isoformat() if self.received_date else None,
            'subtotal': float(self.subtotal),
            'tax_amount': float(self.tax_amount),
            'shipping_cost': float(self.shipping_cost),
            'total_amount': float(self.total_amount),
            'status': self.status,
            'payment_status': self.payment_status,
            'paid_amount': float(self.paid_amount),
            'paid_date': self.paid_date.isoformat() if self.paid_date else None,
            'payment_method': self.payment_method,
            'payment_reference': self.payment_reference,
            'approved_by': self.approved_by,
            'approver_name': self.approver.username if self.approver else None,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'approval_notes': self.approval_notes,
            'notes': self.notes,
            'attachment_url': self.attachment_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'payments': [payment.to_dict() for payment in self.payments]
        }
    
    @property
    def outstanding_amount(self):
        """Calculate outstanding amount"""
        return float(self.total_amount - self.paid_amount)
    
    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        if self.payment_status == 'paid':
            return False
        return datetime.utcnow().date() > self.due_date if self.due_date else False


class PurchasePayment(db.Model):
    """Purchase payment tracking"""
    __tablename__ = 'purchase_payments'
    
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey('purchase_invoices.id'), nullable=False)
    payment_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # Payment details
    payment_date = Column(DateTime, default=datetime.utcnow)
    amount = Column(Numeric(15, 2), nullable=False)
    payment_method = Column(String(20), nullable=False)  # cash, transfer, check, credit_card
    reference_number = Column(String(100))
    
    # Bank details (for transfers)
    bank_name = Column(String(100))
    account_number = Column(String(50))
    transaction_id = Column(String(100))
    
    # Approval workflow
    approved_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    approved_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text)
    
    # Status
    status = Column(String(20), default='completed')  # pending, completed, failed, cancelled
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    invoice = relationship('PurchaseInvoice', back_populates='payments')
    approver = relationship('User')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'invoice_number': self.invoice.invoice_number if self.invoice else None,
            'payment_number': self.payment_number,
            'payment_date': self.payment_date.isoformat() if self.payment_date else None,
            'amount': float(self.amount),
            'payment_method': self.payment_method,
            'reference_number': self.reference_number,
            'bank_name': self.bank_name,
            'account_number': self.account_number,
            'transaction_id': self.transaction_id,
            'approved_by': self.approved_by,
            'approver_name': self.approver.username if self.approver else None,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'notes': self.notes,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def generate_payment_number(cls):
        """Generate unique payment number"""
        year = datetime.now().year
        last_payment = cls.query.filter(
            cls.payment_number.like(f'PAY-{year}-%')
        ).order_by(cls.payment_number.desc()).first()
        
        if last_payment:
            last_number = int(last_payment.payment_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f'PAY-{year}-{new_number:04d}'
