"""
Vendor Model for Procurement Management

NOTE: PurchaseRequest model has been consolidated into procurement_workflow.py
This module now contains only the Vendor model to manage supplier information.
The enhanced workflow-based PurchaseRequest model is in procurement_workflow.py.

This separation follows enterprise best practices:
- Vendor: Supplier reference data
- PurchaseRequest/PurchaseOrder/Invoice/Payment: Procurement workflow models
"""

from app import db
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime

class Vendor(db.Model):
    """Vendor model for supplier management"""
    __tablename__ = 'vendors'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    contact_person = Column(String(100))
    email = Column(String(120))
    phone = Column(String(20))
    address = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships - Updated to use SQLAlchemy 2.x patterns
    # Purchase orders are now linked through PurchaseOrder model instead
    purchase_orders = db.relationship('PurchaseOrder', back_populates='vendor', lazy='dynamic')
    
    def __repr__(self):
        return f'<Vendor {self.name}>'
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'contact_person': self.contact_person,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
