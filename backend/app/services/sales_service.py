from app import db
from app.models import Sale, SaleItem, Product, FinanceTransaction, AuditLog, Receipt, InventoryMovement, Branch, Employee
from app.services.inventory_service import InventoryService
from datetime import datetime
from decimal import Decimal
import traceback


def format_idr(value):
    """Format value as Indonesian Rupiah string"""
    if value is None:
        return 'Rp 0'
    try:
        num = float(value)
        return f"Rp {num:,.0f}".replace(',', '.')
    except (TypeError, ValueError):
        return 'Rp 0'

class SalesService:
    """Sales service layer - handles all business logic"""

    @staticmethod
    def _default_branch_id(cashier_id):
        employee = Employee.query.filter_by(user_id=cashier_id).first()
        if employee and employee.branch_id:
            return employee.branch_id
        branch = Branch.query.filter_by(is_main_branch=True).first() or Branch.query.first()
        if not branch:
            raise ValueError("No branch configured. Run migrations and seed data first.")
        return branch.id
    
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
    def checkout(cashier_id, items, payment_method='cash', cash_received=0,
                  customer_name=None, discount_amount=0, tax_rate=0.10):
        """
        Enterprise atomic checkout workflow.

        Flow:
        1. Validate stock availability
        2. Calculate subtotal, tax, grand total, change
        3. Create sale record
        4. Create sale items
        5. Deduct inventory with movement logs
        6. Create finance revenue entry
        7. Create finance profit entry
        8. Create audit log
        9. Generate receipt
        10. Commit transaction safely

        If ANY step fails, rollback entire transaction.
        """
        if not items or len(items) == 0:
            return None, "No items in cart"

        now = datetime.utcnow()

        try:
            # Step 1: Validate stock and calculate totals
            subtotal = Decimal('0.00')
            total_cost = Decimal('0.00')
            validated_items = []

            for item in items:
                if not isinstance(item, dict):
                    raise ValueError("Invalid item payload")

                product_id = item.get('product_id')
                if not product_id:
                    raise ValueError("Product ID is required")

                product = Product.query.filter_by(id=product_id).with_for_update().first()
                if not product:
                    raise ValueError(f"Product ID {product_id} not found")

                if not product.is_active:
                    raise ValueError(f"Product {product.name} is not available")

                quantity = int(item.get('quantity') or 0)
                if quantity <= 0:
                    raise ValueError(f"Invalid quantity for {product.name}")
                if product.stock_quantity < quantity:
                    raise ValueError(f"Insufficient stock for {product.name}. Available: {product.stock_quantity}")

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
            if discount < 0:
                raise ValueError("Discount cannot be negative")
            if discount > subtotal:
                raise ValueError("Discount cannot exceed subtotal")

            subtotal_after_discount = subtotal - discount
            tax_amount = subtotal_after_discount * Decimal(str(tax_rate))
            grand_total = subtotal_after_discount + tax_amount
            profit = subtotal_after_discount - total_cost
            cash_rec = Decimal(str(cash_received)) if cash_received is not None else grand_total

            normalized_payment_method = str(payment_method or 'cash').strip().lower()
            if normalized_payment_method == 'cash':
                if cash_rec < grand_total:
                    raise ValueError("Cash received is less than total amount")
                change = cash_rec - grand_total
            else:
                # Non-cash payments: treat as exact paid
                cash_rec = grand_total
                change = Decimal('0.00')

            # Step 3: Generate invoice number
            invoice_number = SalesService.generate_invoice_number()
            branch_id = SalesService._default_branch_id(cashier_id)

            # Step 4: Create sale record
            sale = Sale(
                invoice_number=invoice_number,
                branch_id=branch_id,
                cashier_id=cashier_id,
                customer_name=customer_name,
                subtotal=subtotal,
                tax_amount=tax_amount,
                discount_amount=discount,
                grand_total=grand_total,
                payment_method=normalized_payment_method,
                payment_status='completed',
                cash_received=cash_rec,
                change_amount=change,
                created_at=now,
                updated_at=now
            )
            db.session.add(sale)
            db.session.flush()

            # Step 5: Create sale items and reduce inventory
            for item_data in validated_items:
                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=item_data['product'].id,
                    product_name=item_data['product'].name,
                    quantity=item_data['quantity'],
                    unit_price=item_data['unit_price'],
                    unit_cost=item_data['unit_cost'],
                    subtotal=item_data['subtotal'],
                    created_at=now
                )
                db.session.add(sale_item)

                InventoryService.reduce_stock(
                    product_id=item_data['product'].id,
                    quantity=item_data['quantity'],
                    reference_type='sale',
                    reference_id=sale.id,
                    user_id=cashier_id,
                    movement_datetime=now,
                    reason=f"Sale checkout: {invoice_number}",
                    branch_id=branch_id,
                    product=item_data['product']
                )

            # Step 6: Create finance revenue entry
            revenue_transaction = FinanceTransaction(
                transaction_type='revenue',
                branch_id=branch_id,
                category='sales',
                amount=grand_total,
                description=f"Sale {invoice_number}",
                reference_type='sale',
                reference_id=sale.id,
                created_by=cashier_id,
                transaction_date=now,
                created_at=now,
                updated_at=now
            )
            db.session.add(revenue_transaction)

            # Step 7: Record profit
            profit_transaction = FinanceTransaction(
                transaction_type='revenue',
                branch_id=branch_id,
                category='profit',
                amount=profit,
                description=f"Profit from sale {invoice_number}",
                reference_type='sale',
                reference_id=sale.id,
                created_by=cashier_id,
                transaction_date=now,
                created_at=now,
                updated_at=now
            )
            db.session.add(profit_transaction)

            # Step 8: Audit log
            audit_log = AuditLog(
                user_id=cashier_id,
                action='create',
                module='pos',
                entity_type='sale',
                entity_id=sale.id,
                description=f"Checkout sale {invoice_number} - Total: {format_idr(grand_total)}",
                created_at=now
            )
            db.session.add(audit_log)

            # Step 9: Generate receipt
            receipt_number = f"RCT-{invoice_number.split('-', 1)[1]}"
            receipt_items = [{
                'product_name': item['product'].name,
                'quantity': item['quantity'],
                'unit_price': float(item['unit_price']),
                'subtotal': float(item['subtotal'])
            } for item in validated_items]

            receipt = Receipt(
                sale_id=sale.id,
                receipt_number=receipt_number,
                company_name='BurgerPOS Indonesia',
                company_address='Jl. Sudirman No. 123, Jakarta Pusat',
                company_phone='(021) 555-0123',
                cashier_name=sale.cashier.username if sale.cashier else 'Unknown',
                transaction_date=now,
                items_snapshot=receipt_items,
                subtotal=subtotal,
                tax_amount=tax_amount,
                discount_amount=discount,
                total=grand_total,
                payment_method=normalized_payment_method,
                cash_received=cash_rec,
                change=change,
                created_at=now
            )
            db.session.add(receipt)

            # Step 10: Commit transaction
            db.session.commit()

            result = sale.to_dict(include_items=True)
            result['receipt'] = receipt.to_dict()
            result['change'] = float(change)

            try:
                from app.services.analytics_service import AnalyticsService
                AnalyticsService.update_after_sale(sale.id)
                AnalyticsService.log_activity(
                    user_id=cashier_id,
                    action_type='sale_completed',
                    entity_type='sale',
                    entity_id=sale.id,
                    old_value=None,
                    new_value={
                        'invoice_number': invoice_number,
                        'total': float(grand_total),
                        'items_count': len(validated_items)
                    },
                    commit=True
                )
            except Exception:
                print("Analytics post-sale update failed")
                print(traceback.format_exc())

            return result, None

        except Exception as e:
            db.session.rollback()
            try:
                from app.services.analytics_service import AnalyticsService
                AnalyticsService.log_activity(
                    user_id=cashier_id,
                    action_type='checkout_failed',
                    entity_type='sale',
                    old_value=None,
                    new_value={'error': str(e), 'items_count': len(items or [])},
                    commit=True
                )
            except Exception:
                db.session.rollback()
            print(traceback.format_exc())
            return None, str(e)

    @staticmethod
    def create_sale(cashier_id, items, customer_name=None, payment_method='cash',
                    discount_amount=0, tax_rate=0.10, sale_datetime=None):
        """
        Legacy create sale (redirects to checkout without cash handling).
        Used for seeding and backward compatibility.
        """
        result, error = SalesService.checkout(
            cashier_id=cashier_id,
            items=items,
            payment_method=payment_method,
            cash_received=None,
            customer_name=customer_name,
            discount_amount=discount_amount,
            tax_rate=tax_rate
        )
        if error:
            return None, error

        # If seeding with backdate, update timestamps
        if sale_datetime and result:
            sale_id = result.get('id')
            if sale_id:
                sale = Sale.query.get(sale_id)
                if sale:
                    sale.created_at = sale_datetime
                    sale.updated_at = sale_datetime
                    for item in sale.items:
                        item.created_at = sale_datetime
                    for mv in InventoryMovement.query.filter_by(reference_type='sale', reference_id=sale_id).all():
                        mv.created_at = sale_datetime
                    for ft in FinanceTransaction.query.filter_by(reference_type='sale', reference_id=sale_id).all():
                        ft.transaction_date = sale_datetime
                        ft.created_at = sale_datetime
                        ft.updated_at = sale_datetime
                    for al in AuditLog.query.filter_by(entity_type='sale', entity_id=sale_id).all():
                        al.created_at = sale_datetime
                    if sale.receipt:
                        sale.receipt.transaction_date = sale_datetime
                        sale.receipt.created_at = sale_datetime
                    db.session.commit()
            result = sale.to_dict(include_items=True) if sale else result

        return result, None
    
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
