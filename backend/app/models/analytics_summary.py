from app import db
from datetime import datetime
from sqlalchemy import Column, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint


class DailySalesSummary(db.Model):
    __tablename__ = 'daily_sales_summary'
    __table_args__ = (
        UniqueConstraint('summary_date', 'branch_id', name='uq_daily_sales_summary_date_branch'),
        Index('ix_daily_sales_summary_date_branch', 'summary_date', 'branch_id'),
    )

    id = Column(Integer, primary_key=True)
    summary_date = Column(Date, nullable=False)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=True, index=True)
    revenue = Column(Numeric(15, 2), default=0)
    gross_profit = Column(Numeric(15, 2), default=0)
    cogs = Column(Numeric(15, 2), default=0)
    tax_amount = Column(Numeric(15, 2), default=0)
    discount_amount = Column(Numeric(15, 2), default=0)
    order_count = Column(Integer, default=0)
    item_count = Column(Integer, default=0)
    average_order_value = Column(Numeric(15, 2), default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'date': self.summary_date.isoformat() if self.summary_date else None,
            'branch_id': self.branch_id,
            'revenue': float(self.revenue or 0),
            'gross_profit': float(self.gross_profit or 0),
            'cogs': float(self.cogs or 0),
            'tax_amount': float(self.tax_amount or 0),
            'discount_amount': float(self.discount_amount or 0),
            'order_count': int(self.order_count or 0),
            'item_count': int(self.item_count or 0),
            'average_order_value': float(self.average_order_value or 0),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class MonthlyFinanceSummary(db.Model):
    __tablename__ = 'monthly_finance_summary'
    __table_args__ = (
        UniqueConstraint('year', 'month', 'branch_id', name='uq_monthly_finance_summary_period_branch'),
        Index('ix_monthly_finance_summary_period_branch', 'year', 'month', 'branch_id'),
    )

    id = Column(Integer, primary_key=True)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=True, index=True)
    revenue = Column(Numeric(15, 2), default=0)
    expenses = Column(Numeric(15, 2), default=0)
    gross_profit = Column(Numeric(15, 2), default=0)
    net_profit = Column(Numeric(15, 2), default=0)
    transaction_count = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'year': self.year,
            'month': self.month,
            'month_key': f'{self.year}-{self.month:02d}',
            'branch_id': self.branch_id,
            'revenue': float(self.revenue or 0),
            'expenses': float(self.expenses or 0),
            'gross_profit': float(self.gross_profit or 0),
            'net_profit': float(self.net_profit or 0),
            'transaction_count': int(self.transaction_count or 0),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class ProductPerformanceSummary(db.Model):
    __tablename__ = 'product_performance_summary'
    __table_args__ = (
        UniqueConstraint('product_id', 'period_start', 'period_type', name='uq_product_performance_period'),
        Index('ix_product_performance_product_period', 'product_id', 'period_start'),
        Index('ix_product_performance_velocity', 'velocity_class'),
    )

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False, index=True)
    period_start = Column(Date, nullable=False)
    period_type = Column(String(20), nullable=False, default='rolling_30d')
    quantity_sold = Column(Integer, default=0)
    revenue = Column(Numeric(15, 2), default=0)
    cogs = Column(Numeric(15, 2), default=0)
    gross_profit = Column(Numeric(15, 2), default=0)
    current_stock = Column(Integer, default=0)
    inventory_value = Column(Numeric(15, 2), default=0)
    days_since_last_sale = Column(Integer, default=999)
    daily_burn_rate = Column(Numeric(12, 4), default=0)
    velocity_class = Column(String(20), default='slow')
    suggested_reorder_days = Column(Integer)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    product = db.relationship('Product', backref='performance_summaries')

    def to_dict(self):
        return {
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'category': self.product.category if self.product else None,
            'period_start': self.period_start.isoformat() if self.period_start else None,
            'period_type': self.period_type,
            'quantity_sold': int(self.quantity_sold or 0),
            'revenue': float(self.revenue or 0),
            'cogs': float(self.cogs or 0),
            'gross_profit': float(self.gross_profit or 0),
            'current_stock': int(self.current_stock or 0),
            'inventory_value': float(self.inventory_value or 0),
            'days_since_last_sale': int(self.days_since_last_sale or 999),
            'daily_burn_rate': float(self.daily_burn_rate or 0),
            'velocity_class': self.velocity_class,
            'suggested_reorder_days': self.suggested_reorder_days,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class CategoryPerformanceSummary(db.Model):
    __tablename__ = 'category_performance_summary'
    __table_args__ = (
        UniqueConstraint('category', 'period_start', 'period_type', name='uq_category_performance_period'),
        Index('ix_category_performance_category_period', 'category', 'period_start'),
    )

    id = Column(Integer, primary_key=True)
    category = Column(String(50), nullable=False)
    period_start = Column(Date, nullable=False)
    period_type = Column(String(20), nullable=False, default='rolling_30d')
    revenue = Column(Numeric(15, 2), default=0)
    cogs = Column(Numeric(15, 2), default=0)
    gross_profit = Column(Numeric(15, 2), default=0)
    quantity_sold = Column(Integer, default=0)
    contribution_percentage = Column(Numeric(8, 2), default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'category': self.category,
            'period_start': self.period_start.isoformat() if self.period_start else None,
            'period_type': self.period_type,
            'revenue': float(self.revenue or 0),
            'cogs': float(self.cogs or 0),
            'gross_profit': float(self.gross_profit or 0),
            'quantity_sold': int(self.quantity_sold or 0),
            'contribution_percentage': float(self.contribution_percentage or 0),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    __table_args__ = (
        Index('ix_activity_logs_user_timestamp', 'user_id', 'timestamp'),
        Index('ix_activity_logs_entity_timestamp', 'entity_type', 'entity_id', 'timestamp'),
        Index('ix_activity_logs_action_timestamp', 'action_type', 'timestamp'),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    action_type = Column(String(80), nullable=False)
    entity_type = Column(String(80), nullable=False)
    entity_id = Column(Integer)
    old_value = Column(db.JSON)
    new_value = Column(db.JSON)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    user = db.relationship('User', backref='activity_logs')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else 'System',
            'action_type': self.action_type,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'old_value': self.old_value,
            'new_value': self.new_value,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
        }
