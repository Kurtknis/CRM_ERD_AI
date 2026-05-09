from app import db
from app.models import Product, InventoryMovement, AuditLog
from datetime import datetime

class InventoryService:
    """Inventory service layer"""
    
    @staticmethod
    def create_product(name, category, sku, price, cost, stock_quantity=0, 
                      low_stock_threshold=10, description=None, image_url=None):
        """Create new product"""
        # Check if SKU exists
        if Product.query.filter_by(sku=sku).first():
            return None, "SKU already exists"
        
        product = Product(
            name=name,
            description=description,
            category=category,
            sku=sku,
            price=price,
            cost=cost,
            stock_quantity=stock_quantity,
            low_stock_threshold=low_stock_threshold,
            image_url=image_url
        )
        
        db.session.add(product)
        db.session.commit()
        
        return product.to_dict(), None
    
    @staticmethod
    def update_product(product_id, **kwargs):
        """Update product"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(product, key) and value is not None:
                setattr(product, key, value)
        
        db.session.commit()
        return product.to_dict(), None
    
    @staticmethod
    def delete_product(product_id):
        """Soft delete product"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        
        product.is_active = False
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
    def reduce_stock(product_id, quantity, reference_type=None, reference_id=None, user_id=None):
        """Reduce product stock (called during sale)"""
        product = Product.query.get(product_id)
        if not product:
            raise ValueError("Product not found")
        
        if product.stock_quantity < quantity:
            raise ValueError(f"Insufficient stock for {product.name}")
        
        previous_quantity = product.stock_quantity
        product.stock_quantity -= quantity
        
        # Log inventory movement
        movement = InventoryMovement(
            product_id=product_id,
            movement_type='sale',
            quantity=-quantity,  # Negative for reduction
            previous_quantity=previous_quantity,
            new_quantity=product.stock_quantity,
            reference_type=reference_type,
            reference_id=reference_id,
            created_by=user_id
        )
        db.session.add(movement)
        
        return product.stock_quantity
    
    @staticmethod
    def add_stock(product_id, quantity, reference_type=None, reference_id=None, user_id=None, notes=None):
        """Add product stock (called during procurement)"""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        
        previous_quantity = product.stock_quantity
        product.stock_quantity += quantity
        
        # Log inventory movement
        movement = InventoryMovement(
            product_id=product_id,
            movement_type='purchase',
            quantity=quantity,  # Positive for addition
            previous_quantity=previous_quantity,
            new_quantity=product.stock_quantity,
            reference_type=reference_type,
            reference_id=reference_id,
            notes=notes,
            created_by=user_id
        )
        db.session.add(movement)
        db.session.commit()
        
        return product.to_dict(), None
    
    @staticmethod
    def get_low_stock_products():
        """Get products with low stock"""
        products = Product.query.filter(
            Product.stock_quantity <= Product.low_stock_threshold,
            Product.is_active == True
        ).all()
        
        return [product.to_dict() for product in products], None
    
    @staticmethod
    def get_inventory_movements(product_id=None, limit=50):
        """Get inventory movement history"""
        query = InventoryMovement.query
        
        if product_id:
            query = query.filter_by(product_id=product_id)
        
        movements = query.order_by(InventoryMovement.created_at.desc()).limit(limit).all()
        return [movement.to_dict() for movement in movements], None
