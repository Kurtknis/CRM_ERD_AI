from app import db
from datetime import datetime
from sqlalchemy import Index

class FinanceTransaction(db.Model):
    __tablename__ = 'finance_transactions'
    __table_args__ = (
        Index('ix_finance_transactions_reference', 'reference_type', 'reference_id'),
        Index('ix_finance_transactions_type_date', 'transaction_type', 'transaction_date'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'), nullable=True)
    transaction_type = db.Column(db.String(20), nullable=False)  # revenue, expense
    category = db.Column(db.String(50), nullable=False)  # sales, procurement, salary, utilities, etc.
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    description = db.Column(db.Text)
    reference_type = db.Column(db.String(50))  # sale, purchase_request, manual
    reference_id = db.Column(db.Integer)  # ID of related record
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    branch = db.relationship('Branch', back_populates='finance_transactions')
    creator = db.relationship('User', backref='finance_transactions')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'branch_id': self.branch_id,
            'transaction_type': self.transaction_type,
            'category': self.category,
            'amount': float(self.amount),
            'description': self.description,
            'reference_type': self.reference_type,
            'reference_id': self.reference_id,
            'created_by': self.created_by,
            'creator_name': self.creator.username if self.creator else None,
            'transaction_date': self.transaction_date.isoformat() if self.transaction_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
