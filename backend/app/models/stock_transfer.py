"""
Stock Transfer Model for Inter-Branch Inventory Management
"""

from datetime import datetime
from app import db
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric, ForeignKey
from sqlalchemy.orm import relationship

class StockTransfer(db.Model):
    """Stock transfer model for inter-branch inventory movements"""
    
    __tablename__ = 'stock_transfers'
    
    id = Column(Integer, primary_key=True)
    transfer_number = Column(String(50), unique=True, nullable=False, index=True)  # ST-2024-001
    
    # Branch relationships
    from_branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False)
    to_branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False)
    
    # Transfer details
    status = Column(String(20), default='pending', index=True)  # pending, approved, in_transit, completed, cancelled
    transfer_type = Column(String(20), default='transfer')  # transfer, return, emergency
    
    # Request details
    requested_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    requested_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text)
    urgency = Column(String(10), default='normal')  # low, normal, high, emergency
    
    # Approval details
    approved_by = Column(Integer, ForeignKey('users.id'))
    approved_at = Column(DateTime)
    approval_notes = Column(Text)
    
    # Shipment details
    shipped_by = Column(Integer, ForeignKey('users.id'))
    shipped_at = Column(DateTime)
    tracking_number = Column(String(100))
    carrier_name = Column(String(100))
    
    # Receiving details
    received_by = Column(Integer, ForeignKey('users.id'))
    received_at = Column(DateTime)
    receiving_notes = Column(Text)
    condition_notes = Column(Text)  # Any damage or issues during transit
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    from_branch = relationship('Branch', foreign_keys=[from_branch_id], back_populates='stock_transfers_from')
    to_branch = relationship('Branch', foreign_keys=[to_branch_id], back_populates='stock_transfers_to')
    requester = relationship('User', foreign_keys=[requested_by])
    approver = relationship('User', foreign_keys=[approved_by])
    shipper = relationship('User', foreign_keys=[shipped_by])
    receiver = relationship('User', foreign_keys=[received_by])
    items = relationship('StockTransferItem', back_populates='transfer', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<StockTransfer {self.transfer_number}: {self.from_branch.code} → {self.to_branch.code}>'
    
    def to_dict(self):
        """Convert stock transfer to dictionary"""
        return {
            'id': self.id,
            'transfer_number': self.transfer_number,
            'from_branch_id': self.from_branch_id,
            'to_branch_id': self.to_branch_id,
            'from_branch': self.from_branch.to_dict() if self.from_branch else None,
            'to_branch': self.to_branch.to_dict() if self.to_branch else None,
            'status': self.status,
            'transfer_type': self.transfer_type,
            'requested_by': self.requested_by,
            'requested_at': self.requested_at.isoformat() if self.requested_at else None,
            'notes': self.notes,
            'urgency': self.urgency,
            'approved_by': self.approved_by,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'approval_notes': self.approval_notes,
            'shipped_by': self.shipped_by,
            'shipped_at': self.shipped_at.isoformat() if self.shipped_at else None,
            'tracking_number': self.tracking_number,
            'carrier_name': self.carrier_name,
            'received_by': self.received_by,
            'received_at': self.received_at.isoformat() if self.received_at else None,
            'receiving_notes': self.receiving_notes,
            'condition_notes': self.condition_notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'items': [item.to_dict() for item in self.items]
        }
    
    @classmethod
    def generate_transfer_number(cls):
        """Generate unique transfer number"""
        from datetime import datetime
        year = datetime.now().year
        
        # Get the last transfer number for this year
        last_transfer = cls.query.filter(
            cls.transfer_number.like(f'ST-{year}-%')
        ).order_by(cls.transfer_number.desc()).first()
        
        if last_transfer:
            last_number = int(last_transfer.transfer_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f'ST-{year}-{new_number:03d}'
    
    @classmethod
    def get_pending_transfers(cls, branch_id=None):
        """Get pending transfers for a branch"""
        query = cls.query.filter_by(status='pending')
        if branch_id:
            query = query.filter(
                (cls.from_branch_id == branch_id) | (cls.to_branch_id == branch_id)
            )
        return query.all()
    
    def can_approve(self, user_id):
        """Check if user can approve this transfer"""
        return (self.status == 'pending' and 
                self.from_branch_id in [user_branch.id for user_branch in user.managed_branches])
    
    def can_ship(self, user_id):
        """Check if user can ship this transfer"""
        return self.status == 'approved'
    
    def can_receive(self, user_id):
        """Check if user can receive this transfer"""
        return self.status == 'in_transit'


class StockTransferItem(db.Model):
    """Individual items in a stock transfer"""
    
    __tablename__ = 'stock_transfer_items'
    
    id = Column(Integer, primary_key=True)
    transfer_id = Column(Integer, ForeignKey('stock_transfers.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    
    # Quantities
    quantity_requested = Column(Numeric(10, 2), nullable=False)
    quantity_shipped = Column(Numeric(10, 2), default=0)
    quantity_received = Column(Numeric(10, 2), default=0)
    
    # Cost and pricing
    unit_cost = Column(Numeric(10, 2), nullable=False)  # Cost at source branch
    transfer_cost = Column(Numeric(10, 2), default=0)    # Additional transfer cost
    
    # Quality control
    condition_status = Column(String(20), default='good')  # good, damaged, expired
    quality_notes = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    transfer = relationship('StockTransfer', back_populates='items')
    product = relationship('Product', overlaps='transfer_items_from')
    
    def __repr__(self):
        return f'<StockTransferItem {self.transfer.transfer_number}: {self.product.name}>'
    
    def to_dict(self):
        """Convert stock transfer item to dictionary"""
        return {
            'id': self.id,
            'transfer_id': self.transfer_id,
            'product_id': self.product_id,
            'product': self.product.to_dict() if self.product else None,
            'quantity_requested': float(self.quantity_requested),
            'quantity_shipped': float(self.quantity_shipped),
            'quantity_received': float(self.quantity_received),
            'unit_cost': float(self.unit_cost),
            'transfer_cost': float(self.transfer_cost),
            'condition_status': self.condition_status,
            'quality_notes': self.quality_notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @property
    def total_cost(self):
        """Calculate total cost for this item"""
        return float(self.quantity_requested * self.unit_cost + self.transfer_cost)
    
    @property
    def is_fully_shipped(self):
        """Check if item is fully shipped"""
        return float(self.quantity_shipped) >= float(self.quantity_requested)
    
    @property
    def is_fully_received(self):
        """Check if item is fully received"""
        return float(self.quantity_received) >= float(self.quantity_requested)
