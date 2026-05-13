"""
Branch Model for Multi-Branch Restaurant Operations
"""

from datetime import datetime
from app import db
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric
from sqlalchemy.orm import relationship

class Branch(db.Model):
    """Branch model for multi-restaurant operations"""
    
    __tablename__ = 'branches'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(20), unique=True, nullable=False, index=True)  # Unique branch code
    address = Column(Text)
    phone = Column(String(20))
    email = Column(String(100))
    manager_name = Column(String(100))
    manager_contact = Column(String(20))
    
    # Business details
    tax_id = Column(String(50))
    business_license = Column(String(100))
    
    # Operational settings
    timezone = Column(String(50), default='Asia/Jakarta')
    currency = Column(String(3), default='IDR')
    opening_time = Column(String(5), default='08:00')  # HH:MM format
    closing_time = Column(String(5), default='22:00')  # HH:MM format
    
    # Status and metadata
    is_active = Column(Boolean, default=True, index=True)
    is_main_branch = Column(Boolean, default=False)  # Main/head office branch
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    employees = relationship('Employee', back_populates='branch', lazy='dynamic')
    sales = relationship('Sale', back_populates='branch', lazy='dynamic')
    inventory_movements = relationship('InventoryMovement', back_populates='branch', lazy='dynamic')
    purchase_requests = relationship('PurchaseRequest', back_populates='branch', lazy='dynamic')
    finance_transactions = relationship('FinanceTransaction', back_populates='branch', lazy='dynamic')
    stock_transfers_from = relationship('StockTransfer', foreign_keys='StockTransfer.from_branch_id', back_populates='from_branch', lazy='dynamic')
    stock_transfers_to = relationship('StockTransfer', foreign_keys='StockTransfer.to_branch_id', back_populates='to_branch', lazy='dynamic')
    
    def __repr__(self):
        return f'<Branch {self.code}: {self.name}>'
    
    def to_dict(self):
        """Convert branch to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'address': self.address,
            'phone': self.phone,
            'email': self.email,
            'manager_name': self.manager_name,
            'manager_contact': self.manager_contact,
            'tax_id': self.tax_id,
            'business_license': self.business_license,
            'timezone': self.timezone,
            'currency': self.currency,
            'opening_time': self.opening_time,
            'closing_time': self.closing_time,
            'is_active': self.is_active,
            'is_main_branch': self.is_main_branch,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def get_active_branches(cls):
        """Get all active branches"""
        return cls.query.filter_by(is_active=True).all()
    
    @classmethod
    def get_by_code(cls, code):
        """Get branch by code"""
        return cls.query.filter_by(code=code).first()
    
    @classmethod
    def get_main_branch(cls):
        """Get main/head office branch"""
        return cls.query.filter_by(is_main_branch=True).first()
