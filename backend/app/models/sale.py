from app import db
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric, ForeignKey, Index
from sqlalchemy.orm import relationship

class Sale(db.Model):
    __tablename__ = 'sales'
    __table_args__ = (
        Index('ix_sales_branch_created_at', 'branch_id', 'created_at'),
        Index('ix_sales_cashier_created_at', 'cashier_id', 'created_at'),
    )
    
    id = Column(Integer, primary_key=True)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False, index=True)
    cashier_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    customer_name = Column(String(100))
    
    # Financial details
    subtotal = Column(Numeric(15, 2), nullable=False)
    tax_amount = Column(Numeric(15, 2), nullable=False)
    discount_amount = Column(Numeric(15, 2), default=0)
    grand_total = Column(Numeric(15, 2), nullable=False)
    
    # Payment details
    payment_method = Column(String(20), nullable=False)
    payment_status = Column(String(20), default='completed')
    cash_received = Column(Numeric(15, 2), default=0)
    change_amount = Column(Numeric(15, 2), default=0)
    
    # Order details
    order_type = Column(String(20), default='dine_in')  # dine_in, takeaway, delivery
    table_number = Column(String(10))
    service_charge = Column(Numeric(15, 2), default=0)
    
    # Status and metadata
    status = Column(String(20), default='completed')  # pending, completed, cancelled, refunded
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    branch = relationship('Branch', back_populates='sales')
    cashier = relationship('User', backref='sales')
    items = relationship('SaleItem', backref='sale', lazy='selectin', cascade='all, delete-orphan')
    receipt = relationship('Receipt', backref='sale', uselist=False, cascade='all, delete-orphan')
    
    def to_dict(self, include_items=False):
        """Convert to dictionary"""
        data = {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'cashier_id': self.cashier_id,
            'cashier_name': self.cashier.username if self.cashier else None,
            'customer_name': self.customer_name,
            'subtotal': float(self.subtotal),
            'tax_amount': float(self.tax_amount),
            'discount_amount': float(self.discount_amount),
            'grand_total': float(self.grand_total),
            'payment_method': self.payment_method,
            'payment_status': self.payment_status,
            'cash_received': float(self.cash_received) if self.cash_received else 0,
            'change_amount': float(self.change_amount) if self.change_amount else 0,
            'order_type': self.order_type,
            'table_number': self.table_number,
            'service_charge': float(self.service_charge) if self.service_charge else 0,
            'status': self.status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_items:
            data['items'] = [item.to_dict() for item in self.items]
        
        return data
    
    @classmethod
    def get_by_branch(cls, branch_id, start_date=None, end_date=None):
        """Get sales by branch with optional date range"""
        query = cls.query.filter_by(branch_id=branch_id)
        if start_date:
            query = query.filter(cls.created_at >= start_date)
        if end_date:
            query = query.filter(cls.created_at <= end_date)
        return query.all()
    
    @classmethod
    def get_daily_sales(cls, branch_id, date):
        """Get daily sales summary for a branch"""
        from datetime import datetime
        start_of_day = datetime.combine(date, datetime.min.time())
        end_of_day = datetime.combine(date, datetime.max.time())
        
        return cls.query.filter(
            cls.branch_id == branch_id,
            cls.created_at >= start_of_day,
            cls.created_at <= end_of_day,
            cls.status == 'completed'
        ).all()
    
    @property
    def profit(self):
        """Calculate profit for this sale"""
        return float(self.grand_total - sum(item.unit_cost * item.quantity for item in self.items))


class SaleItem(db.Model):
    __tablename__ = 'sale_items'
    __table_args__ = (
        Index('ix_sale_items_sale_id', 'sale_id'),
        Index('ix_sale_items_product_id', 'product_id'),
    )
    
    id = Column(Integer, primary_key=True)
    sale_id = Column(Integer, ForeignKey('sales.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    product_name = Column(String(100), nullable=False)  # Snapshot of product name
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    unit_cost = Column(Numeric(15, 2), nullable=False)
    subtotal = Column(Numeric(15, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'sale_id': self.sale_id,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'unit_cost': float(self.unit_cost),
            'subtotal': float(self.subtotal),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
