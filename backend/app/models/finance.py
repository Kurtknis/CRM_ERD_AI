from app import db
from datetime import datetime

class FinanceTransaction(db.Model):
    __tablename__ = 'finance_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_type = db.Column(db.String(20), nullable=False)  # revenue, expense
    category = db.Column(db.String(50), nullable=False)  # sales, procurement, salary, utilities, etc.
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.Text)
    reference_type = db.Column(db.String(50))  # sale, purchase_request, manual
    reference_id = db.Column(db.Integer)  # ID of related record
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = db.relationship('User', backref='finance_transactions')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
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
