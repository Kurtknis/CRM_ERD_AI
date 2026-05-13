from app import db
from datetime import datetime


class Receipt(db.Model):
    __tablename__ = 'receipts'

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), unique=True, nullable=False)
    receipt_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    company_name = db.Column(db.String(100), default='BurgerPOS Indonesia')
    company_address = db.Column(db.Text)
    company_phone = db.Column(db.String(20))
    cashier_name = db.Column(db.String(100))
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    items_snapshot = db.Column(db.JSON)
    subtotal = db.Column(db.Numeric(15, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(15, 2), nullable=False)
    discount_amount = db.Column(db.Numeric(15, 2), default=0)
    total = db.Column(db.Numeric(15, 2), nullable=False)
    payment_method = db.Column(db.String(20), nullable=False)
    cash_received = db.Column(db.Numeric(15, 2), default=0)
    change = db.Column(db.Numeric(15, 2), default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'sale_id': self.sale_id,
            'receipt_number': self.receipt_number,
            'company_name': self.company_name,
            'company_address': self.company_address,
            'company_phone': self.company_phone,
            'cashier_name': self.cashier_name,
            'transaction_date': self.transaction_date.isoformat() if self.transaction_date else None,
            'items': self.items_snapshot or [],
            'subtotal': float(self.subtotal),
            'tax_amount': float(self.tax_amount),
            'discount_amount': float(self.discount_amount) if self.discount_amount else 0,
            'total': float(self.total),
            'payment_method': self.payment_method,
            'cash_received': float(self.cash_received) if self.cash_received else 0,
            'change': float(self.change) if self.change else 0,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
