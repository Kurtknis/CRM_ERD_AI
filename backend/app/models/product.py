from app import db
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric, literal
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import relationship

class Product(db.Model):
    __tablename__ = 'products'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    category = Column(String(50), nullable=False, index=True)
    sku = Column(String(50), nullable=False, index=True)
    price = Column(Numeric(15, 2), nullable=False)
    cost = Column(Numeric(15, 2), nullable=False)
    stock_quantity = Column(Integer, default=0)
    low_stock_threshold = Column(Integer, default=10)
    
    # Status and metadata
    is_active = Column(Boolean, default=True, index=True)
    image_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    sale_items = relationship('SaleItem', backref='product', lazy='dynamic')
    inventory_movements = relationship('InventoryMovement', backref='product', lazy='dynamic', cascade='all, delete-orphan')
    transfer_items_from = relationship(
        'StockTransferItem',
        foreign_keys='StockTransferItem.product_id',
        lazy='dynamic',
        overlaps='product'
    )
    
    @hybrid_property
    def min_stock_level(self):
        """Compatibility alias for the existing low_stock_threshold column."""
        return self.low_stock_threshold or 0

    @min_stock_level.setter
    def min_stock_level(self, value):
        self.low_stock_threshold = value

    @min_stock_level.expression
    def min_stock_level(cls):
        return cls.low_stock_threshold

    @hybrid_property
    def minimum_stock(self):
        """Legacy compatibility alias."""
        return self.low_stock_threshold or 0

    @minimum_stock.setter
    def minimum_stock(self, value):
        self.low_stock_threshold = value

    @minimum_stock.expression
    def minimum_stock(cls):
        return cls.low_stock_threshold

    @hybrid_property
    def branch_id(self):
        return getattr(self, '_branch_id', None)

    @branch_id.setter
    def branch_id(self, value):
        self._branch_id = value

    @branch_id.expression
    def branch_id(cls):
        return literal(None)

    @property
    def branch(self):
        return None

    @property
    def max_stock_level(self):
        return getattr(self, '_max_stock_level', 1000)

    @max_stock_level.setter
    def max_stock_level(self, value):
        self._max_stock_level = value

    @property
    def reorder_point(self):
        return getattr(self, '_reorder_point', 5)

    @reorder_point.setter
    def reorder_point(self, value):
        self._reorder_point = value

    @property
    def reorder_quantity(self):
        return getattr(self, '_reorder_quantity', 50)

    @reorder_quantity.setter
    def reorder_quantity(self, value):
        self._reorder_quantity = value

    @hybrid_property
    def days_since_last_sale(self):
        return getattr(self, '_days_since_last_sale', 0)

    @days_since_last_sale.setter
    def days_since_last_sale(self, value):
        self._days_since_last_sale = value

    @days_since_last_sale.expression
    def days_since_last_sale(cls):
        return literal(0)

    @hybrid_property
    def turnover_rate(self):
        return getattr(self, '_turnover_rate', 0)

    @turnover_rate.setter
    def turnover_rate(self, value):
        self._turnover_rate = value

    @turnover_rate.expression
    def turnover_rate(cls):
        return literal(0)

    @property
    def demand_forecast(self):
        return getattr(self, '_demand_forecast', 0)

    @demand_forecast.setter
    def demand_forecast(self, value):
        self._demand_forecast = value

    @property
    def seasonality_factor(self):
        return getattr(self, '_seasonality_factor', 1.0)

    @seasonality_factor.setter
    def seasonality_factor(self, value):
        self._seasonality_factor = value

    @property
    def last_sale_date(self):
        return getattr(self, '_last_sale_date', None)

    @last_sale_date.setter
    def last_sale_date(self, value):
        self._last_sale_date = value

    @property
    def is_low_stock(self):
        """Check if product is low on stock"""
        return self.stock_quantity <= self.min_stock_level

    @property
    def stock_severity(self):
        """Compute stock severity level for enterprise alerts"""
        if self.stock_quantity == 0:
            return 'out_of_stock'
        if self.stock_quantity <= self.min_stock_level * 0.5:
            return 'critical'
        if self.stock_quantity <= self.min_stock_level:
            return 'warning'
        return 'ok'
    
    @property
    def should_reorder(self):
        """Check if product should be reordered"""
        return self.stock_quantity <= self.reorder_point
    
    @property
    def is_dead_stock(self):
        """Check if product is dead stock (no sales for 30+ days)"""
        return self.days_since_last_sale >= 30
    
    @property
    def is_fast_moving(self):
        """Check if product is fast moving (high turnover)"""
        return float(self.turnover_rate or 0) > 4
    
    @property
    def is_slow_moving(self):
        """Check if product is slow moving (low turnover)"""
        return float(self.turnover_rate or 0) < 2
    
    @property
    def profit_margin(self):
        """Calculate profit margin percentage"""
        if self.price == 0:
            return 0
        return float(((self.price - self.cost) / self.price) * 100)
    
    def update_inventory_intelligence(self):
        """Update inventory intelligence fields"""
        from app.models.sale import SaleItem
        from datetime import datetime, timedelta
        from sqlalchemy import func, and_
        
        # Calculate days since last sale
        last_sale = self.sale_items.join(Sale).order_by(Sale.created_at.desc()).first()
        if last_sale and last_sale.sale:
            self.last_sale_date = last_sale.sale.created_at
            self.days_since_last_sale = (datetime.utcnow() - self.last_sale_date).days
        else:
            self.days_since_last_sale = 999  # Never sold
        
        # Calculate turnover rate (simplified)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        total_sold = db.session.query(func.sum(SaleItem.quantity)).join(Sale).filter(
            and_(
                SaleItem.product_id == self.id,
                Sale.created_at >= thirty_days_ago
            )
        ).scalar() or 0
        
        avg_stock = (self.stock_quantity + self.min_stock_level) / 2
        if avg_stock > 0:
            self.turnover_rate = round(total_sold / avg_stock, 2)
        
        # Simple demand forecast (linear extrapolation)
        if total_sold > 0:
            self.demand_forecast = round(total_sold * 1.1, 2)  # 10% growth assumption

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'sku': self.sku,
            'price': float(self.price),
            'cost': float(self.cost),
            'stock_quantity': self.stock_quantity,
            'min_stock_level': self.min_stock_level,
            'max_stock_level': self.max_stock_level,
            'reorder_point': self.reorder_point,
            'reorder_quantity': self.reorder_quantity,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'last_sale_date': self.last_sale_date.isoformat() if self.last_sale_date else None,
            'days_since_last_sale': self.days_since_last_sale,
            'turnover_rate': float(self.turnover_rate or 0),
            'demand_forecast': float(self.demand_forecast or 0),
            'seasonality_factor': float(self.seasonality_factor or 1.0),
            'profit_margin': self.profit_margin,
            'is_low_stock': self.is_low_stock,
            'stock_severity': self.stock_severity,
            'should_reorder': self.should_reorder,
            'is_dead_stock': self.is_dead_stock,
            'is_fast_moving': self.is_fast_moving,
            'is_slow_moving': self.is_slow_moving,
            'is_active': self.is_active,
            'image_url': self.image_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            # Legacy compatibility
            'minimum_stock': self.min_stock_level,
            'low_stock_threshold': self.min_stock_level
        }
    
    @classmethod
    def get_by_branch(cls, branch_id, active_only=True):
        """Get products by branch"""
        query = cls.query.filter_by(branch_id=branch_id)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.all()
    
    @classmethod
    def get_low_stock_products(cls, branch_id):
        """Get low stock products for a branch"""
        return cls.query.filter(
            cls.branch_id == branch_id,
            cls.stock_quantity <= cls.min_stock_level,
            cls.is_active == True
        ).all()
    
    @classmethod
    def get_dead_stock_products(cls, branch_id, days_threshold=30):
        """Get dead stock products for a branch"""
        return cls.query.filter(
            cls.branch_id == branch_id,
            cls.days_since_last_sale >= days_threshold,
            cls.stock_quantity > 0,
            cls.is_active == True
        ).all()
    
    @classmethod
    def get_fast_moving_products(cls, branch_id):
        """Get fast moving products for a branch"""
        return cls.query.filter(
            cls.branch_id == branch_id,
            cls.turnover_rate > 4,
            cls.is_active == True
        ).all()
