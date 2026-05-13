from app import db
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship

class InventoryMovement(db.Model):
    __tablename__ = 'inventory_movements'
    __table_args__ = (
        Index('ix_inventory_movements_branch_product', 'branch_id', 'product_id'),
        Index('ix_inventory_movements_product_created_at', 'product_id', 'created_at'),
        Index('ix_inventory_movements_type_created_at', 'movement_type', 'created_at'),
    )
    
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False, index=True)
    movement_type = Column(String(20), nullable=False)  # sale, purchase, adjustment, return, transfer_in, transfer_out
    quantity = Column(Integer, nullable=False)  # Positive for additions, negative for reductions
    previous_quantity = Column(Integer, nullable=False)
    new_quantity = Column(Integer, nullable=False)
    unit_cost = Column(Integer)  # Cost per unit at time of movement
    
    # Reference tracking
    reference_type = Column(String(50))  # sale, purchase_request, stock_transfer, manual
    reference_id = Column(Integer)
    transfer_id = Column(Integer, ForeignKey('stock_transfers.id'))  # For stock transfers
    
    # Movement details
    reason = Column(String(100))
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    branch = relationship('Branch', back_populates='inventory_movements')
    creator = relationship('User', backref='inventory_movements')
    transfer = relationship('StockTransfer', backref='inventory_movements')

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'movement_type': self.movement_type,
            'quantity': self.quantity,
            'previous_quantity': self.previous_quantity,
            'new_quantity': self.new_quantity,
            'unit_cost': float(self.unit_cost) if self.unit_cost else None,
            'reference_type': self.reference_type,
            'reference_id': self.reference_id,
            'transfer_id': self.transfer_id,
            'reason': self.reason,
            'notes': self.notes,
            'created_by': self.created_by,
            'creator_name': self.creator.username if self.creator else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @classmethod
    def get_by_branch(cls, branch_id, start_date=None, end_date=None):
        """Get inventory movements by branch with optional date range"""
        query = cls.query.filter_by(branch_id=branch_id)
        if start_date:
            query = query.filter(cls.created_at >= start_date)
        if end_date:
            query = query.filter(cls.created_at <= end_date)
        return query.order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_product_movements(cls, branch_id, product_id, limit=50):
        """Get recent movements for a specific product at a branch"""
        return cls.query.filter_by(
            branch_id=branch_id,
            product_id=product_id
        ).order_by(cls.created_at.desc()).limit(limit).all()
