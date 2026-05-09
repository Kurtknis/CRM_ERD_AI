from app import db
from app.models import Sale, SaleItem, Product, FinanceTransaction, AuditLog
from app.services.inventory_service import InventoryService
from datetime import datetime
from decimal import Decimal

class SalesService:
    """Sales service layer - handles all business logic"""
    
    @staticmethod
    def generate_invoice_number():
        """Generate unique invoice number"""
        today = datetime.utcnow()
        prefix = f"INV-{today.strftime('%Y%m%d')}"
        
        # Get last invoice of the day
        last_sale = Sale.query.filter(
            Sale.invoice_number.like(f"{prefix}%")
        ).order_by(Sale.id.desc()).first()
        
        if last_sale:
            last_num = int(last_sale.invoice_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}-{new_num:04d}"
    
    @staticmethod
    def create_sale(cashier_id, items, customer_name=None, payment_method='cash', discount_amount=0, tax_rate=0.10):
        """
        Create a new sale with automatic calculations
        
        Flow:
        1. Validate stock availability
        2. Calculate subtotal, tax, grand total
        3. Reduce inventory
        4. Create sale record
        5. Create finance transaction (revenue)
        6. Create finance transaction (profit)
        7. Log audit trail
        """
        try:
            # Validate items
            if not items or len(items) == 0:
                return None, "No items in cart"
            
            # Step 1: Validate stock and calculate totals
            subtotal = Decimal('0.00')
            total_cost = Decimal('0.00')
            validated_items = []
            
            for item in items:
                product = Product.query.get(item['product_id'])
                if not product:
                    return None, f"Product ID {item['product_id']} not found"
                
                if not product.is_active:
                    return None, f"Product {product.name} is not available"
                
                quantity = int(item['quantity'])
                if product.stock_quantity < quantity:
                    return None, f"Insufficient stock for {product.name}. Available: {product.stock_quantity}"
                
                item_subtotal = product.price * quantity
                item_cost = product.cost * quantity
                
                subtotal += item_subtotal
                total_cost += item_cost
                
                validated_items.append({
                    'product': product,
                    'quantity': quantity,
                    'unit_price': product.price,
                    'unit_cost': product.cost,
                    'subtotal': item_subtotal
                })
            
            # Step 2: Calculate totals
            discount = Decimal(str(discount_amount))
            subtotal_after_discount = subtotal - discount
            tax_amount = subtotal_after_discount * Decimal(str(tax_rate))
            grand_total = subtotal_after_discount + tax_amount
            profit = subtotal_after_discount - total_cost
            
            # Step 3: Generate invoice number
            invoice_number = SalesService.generate_invoice_number()
            
            # Step 4: Create sale record
            sale = Sale(
                invoice_number=invoice_number,
                cashier_id=cashier_id,
                customer_name=customer_name,
                subtotal=subtotal,
                tax_amount=tax_amount,
                discount_amount=discount,
                grand_total=grand_total,
                payment_method=payment_method,
                payment_status='completed'
            )
            db.session.add(sale)
            db.session.flush()  # Get sale ID
            
            # Step 5: Create sale items and reduce inventory
            for item_data in validated_items:
                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=item_data['product'].id,
                    product_name=item_data['product'].name,
                    quantity=item_data['quantity'],
                    unit_price=item_data['unit_price'],
                    unit_cost=item_data['unit_cost'],
                    subtotal=item_data['subtotal']
                )
                db.session.add(sale_item)
                
                # Reduce inventory
                InventoryService.reduce_stock(
                    product_id=item_data['product'].id,
                    quantity=item_data['quantity'],
                    reference_type='sale',
                    reference_id=sale.id,
                    user_id=cashier_id
                )
            
            # Step 6: Create finance transaction for revenue
            revenue_transaction = FinanceTransaction(
                transaction_type='revenue',
                category='sales',
                amount=grand_total,
                description=f"Sale {invoice_number}",
                reference_type='sale',
                reference_id=sale.id,
                created_by=cashier_id
            )
            db.session.add(revenue_transaction)
            
            # Step 7: Record profit (as a separate metric)
            profit_transaction = FinanceTransaction(
                transaction_type='revenue',
                category='profit',
                amount=profit,
                description=f"Profit from sale {invoice_number}",
                reference_type='sale',
                reference_id=sale.id,
                created_by=cashier_id
            )
            db.session.add(profit_transaction)
            
            # Step 8: Audit log
            audit_log = AuditLog(
                user_id=cashier_id,
                action='create',
                entity_type='sale',
                entity_id=sale.id,
                description=f"Created sale {invoice_number} - Total: ${grand_total}"
            )
            db.session.add(audit_log)
            
            # Commit all changes
            db.session.commit()
            
            return sale.to_dict(include_items=True), None
            
        except Exception as e:
            db.session.rollback()
            return None, str(e)
    
    @staticmethod
    def get_sales(page=1, per_page=20, start_date=None, end_date=None):
        """Get paginated sales with filters"""
        query = Sale.query
        
        if start_date:
            query = query.filter(Sale.created_at >= start_date)
        if end_date:
            query = query.filter(Sale.created_at <= end_date)
        
        query = query.order_by(Sale.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'sales': [sale.to_dict(include_items=True) for sale in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }, None
    
    @staticmethod
    def get_sale_by_id(sale_id):
        """Get sale by ID"""
        sale = Sale.query.get(sale_id)
        if not sale:
            return None, "Sale not found"
        
        return sale.to_dict(include_items=True), None
    
    @staticmethod
    def get_daily_sales_summary(date=None):
        """Get daily sales summary"""
        if not date:
            date = datetime.utcnow().date()
        
        start_datetime = datetime.combine(date, datetime.min.time())
        end_datetime = datetime.combine(date, datetime.max.time())
        
        sales = Sale.query.filter(
            Sale.created_at >= start_datetime,
            Sale.created_at <= end_datetime
        ).all()
        
        total_sales = len(sales)
        total_revenue = sum(sale.grand_total for sale in sales)
        
        return {
            'date': date.isoformat(),
            'total_sales': total_sales,
            'total_revenue': float(total_revenue)
        }, None
