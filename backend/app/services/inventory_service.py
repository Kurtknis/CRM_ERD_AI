from app import db
from app.models import Product, InventoryMovement, AuditLog, Branch, Employee
from datetime import datetime

class InventoryService:
    """Inventory service layer"""
    
    @staticmethod
    def create_product(name, category, sku, price, cost, stock_quantity=0,
                      minimum_stock=10, low_stock_threshold=None,
                      min_stock_level=None, branch_id=None,
                      description=None, image_url=None):
        """Create new product"""
        if Product.query.filter_by(sku=sku).first():
            return None, "SKU already exists"

        resolved_min_stock = (
            min_stock_level
            if min_stock_level is not None
            else low_stock_threshold
            if low_stock_threshold is not None
            else minimum_stock
        )

        product = Product(
            name=name,
            description=description,
            category=category,
            sku=sku,
            price=price,
            cost=cost,
            stock_quantity=stock_quantity,
            min_stock_level=resolved_min_stock,
            branch_id=branch_id,
            image_url=image_url
        )
        
        db.session.add(product)
        try:
            from app.services.analytics_service import AnalyticsService
            AnalyticsService.log_activity(
                user_id=None,
                action_type='stock_product_created',
                entity_type='product',
                old_value=None,
                new_value={'sku': sku, 'stock_quantity': stock_quantity}
            )
        except Exception:
            pass
        db.session.commit()
        
        return product.to_dict(), None
    
    @staticmethod
    def update_product(product_id, **kwargs):
        """Update product"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        
        # Update fields
        if 'minimum_stock' in kwargs:
            kwargs['min_stock_level'] = kwargs.pop('minimum_stock')
        if 'low_stock_threshold' in kwargs:
            kwargs['min_stock_level'] = kwargs.pop('low_stock_threshold')

        old_value = product.to_dict()

        for key, value in kwargs.items():
            if hasattr(product, key) and value is not None:
                setattr(product, key, value)
        
        try:
            from app.services.analytics_service import AnalyticsService
            AnalyticsService.log_activity(
                user_id=None,
                action_type='stock_product_updated',
                entity_type='product',
                entity_id=product.id,
                old_value=old_value,
                new_value=product.to_dict()
            )
        except Exception:
            pass
        db.session.commit()
        return product.to_dict(), None
    
    @staticmethod
    def delete_product(product_id):
        """Soft delete product"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        
        product.is_active = False
        try:
            from app.services.analytics_service import AnalyticsService
            AnalyticsService.log_activity(
                user_id=None,
                action_type='stock_product_deleted',
                entity_type='product',
                entity_id=product.id,
                old_value=product.to_dict(),
                new_value={'is_active': False}
            )
        except Exception:
            pass
        db.session.commit()
        
        return True, None
    
    @staticmethod
    def get_products(category=None, is_active=True):
        """Get all products with optional filters"""
        query = Product.query
        
        if category:
            query = query.filter_by(category=category)
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        
        products = query.order_by(Product.name).all()
        return [product.to_dict() for product in products], None
    
    @staticmethod
    def get_product_by_id(product_id):
        """Get product by ID"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        
        return product.to_dict(), None
    
    @staticmethod
    def reduce_stock(product_id, quantity, reference_type=None, reference_id=None,
                     user_id=None, movement_datetime=None, reason=None, branch_id=None,
                     product=None):
        """Reduce product stock (called during sale)"""
        product = product or Product.query.get(product_id)
        if not product:
            raise ValueError("Product not found")

        quantity = int(quantity or 0)
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")

        if product.stock_quantity < quantity:
            raise ValueError(f"Insufficient stock for {product.name}")

        previous_quantity = product.stock_quantity
        product.stock_quantity -= quantity

        now = movement_datetime or datetime.utcnow()
        resolved_branch_id = branch_id or InventoryService._default_branch_id(user_id)

        movement = InventoryMovement(
            branch_id=resolved_branch_id,
            product_id=product_id,
            movement_type='sale',
            quantity=-quantity,
            previous_quantity=previous_quantity,
            new_quantity=product.stock_quantity,
            reference_type=reference_type,
            reference_id=reference_id,
            reason=reason or f"Sale transaction {reference_id}",
            created_by=user_id,
            created_at=now
        )
        db.session.add(movement)

        return product.stock_quantity
    
    @staticmethod
    def add_stock(product_id, quantity, reference_type=None, reference_id=None, user_id=None, notes=None, reason=None, branch_id=None):
        """Add product stock (called during procurement)"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"

        previous_quantity = product.stock_quantity
        product.stock_quantity += quantity
        resolved_branch_id = branch_id or InventoryService._default_branch_id(user_id)

        movement = InventoryMovement(
            branch_id=resolved_branch_id,
            product_id=product_id,
            movement_type='procurement',
            quantity=quantity,
            previous_quantity=previous_quantity,
            new_quantity=product.stock_quantity,
            reference_type=reference_type,
            reference_id=reference_id,
            reason=reason or f"Procurement transaction {reference_id}",
            notes=notes,
            created_by=user_id
        )
        db.session.add(movement)
        try:
            from app.services.analytics_service import AnalyticsService
            AnalyticsService.log_activity(
                user_id=user_id,
                action_type='inventory_adjusted',
                entity_type='product',
                entity_id=product_id,
                old_value={'stock_quantity': previous_quantity},
                new_value={'stock_quantity': product.stock_quantity, 'quantity_added': quantity}
            )
        except Exception:
            pass
        db.session.commit()

        return product.to_dict(), None
    
    @staticmethod
    def get_low_stock_products():
        """Get products with low stock including severity classification"""
        products = Product.query.filter(
            Product.stock_quantity <= Product.min_stock_level,
            Product.is_active.is_(True)
        ).all()

        return [product.to_dict() for product in products], None

    @staticmethod
    def get_stock_alerts():
        """Get enterprise stock alerts with severity levels"""
        products = Product.query.filter(
            Product.is_active == True
        ).all()

        alerts = []
        for product in products:
            severity = product.stock_severity
            if severity != 'ok':
                alerts.append({
                    'product_id': product.id,
                    'product_name': product.name,
                    'sku': product.sku,
                    'category': product.category,
                    'current_stock': product.stock_quantity,
                    'minimum_stock': product.minimum_stock,
                    'severity': severity,
                    'message': InventoryService._alert_message(product, severity)
                })

        return sorted(alerts, key=lambda x: (
            0 if x['severity'] == 'out_of_stock' else
            1 if x['severity'] == 'critical' else 2
        )), None

    @staticmethod
    def _alert_message(product, severity):
        """Generate human-readable alert message"""
        if severity == 'out_of_stock':
            return f"{product.name} is OUT OF STOCK"
        if severity == 'critical':
            return f"{product.name} stock critically low ({product.stock_quantity} remaining)"
        return f"{product.name} stock below minimum threshold ({product.stock_quantity} / {product.minimum_stock})"
    
    @staticmethod
    def get_inventory_movements(product_id=None, limit=50):
        """Get inventory movement history"""
        query = InventoryMovement.query
        
        if product_id:
            query = query.filter_by(product_id=product_id)
        
        movements = query.order_by(InventoryMovement.created_at.desc()).limit(limit).all()
        return [movement.to_dict() for movement in movements], None
    @staticmethod
    def _default_branch_id(user_id=None):
        if user_id:
            employee = Employee.query.filter_by(user_id=user_id).first()
            if employee and employee.branch_id:
                return employee.branch_id
        branch = Branch.query.filter_by(is_main_branch=True).first() or Branch.query.first()
        return branch.id if branch else None
