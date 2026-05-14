"""
Enterprise 
Analytics Service
Provides business intelligence and analytics for BurgerPOS CRM
"""

from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_, extract, desc
from flask import current_app
from app import db
from app.models.sale import Sale, SaleItem
from app.models.product import Product
from app.models.inventory_movement import InventoryMovement
from app.models import PurchaseRequest, PurchaseOrder, Vendor
from app.models.finance import FinanceTransaction
from app.models.user import User
from app.utils.api_errors import ApiError
import logging
import traceback

# Safe optional imports
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

logger = logging.getLogger(__name__)


def safe_number(value):
    """Return a finite dashboard-safe float for nullable aggregate values."""
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return 0.0
    return number if number == number and number not in (float("inf"), float("-inf")) else 0.0


def safe_int(value):
    """Return a dashboard-safe integer for nullable aggregate values."""
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _log_analytics_exception(context, error, query=None):
    """Log analytics failures with traceback and SQL context where available."""
    current_app.logger.error(f"{context}: {str(error)}")
    if query is not None:
        try:
            current_app.logger.error(f"{context} SQL: {query.statement}")
        except Exception:
            current_app.logger.error(f"{context} SQL: unavailable")
    current_app.logger.error(traceback.format_exc())


class AnalyticsService:
    """Enterprise analytics and business intelligence service"""
    
    @staticmethod
    def get_hourly_sales(start_date=None, end_date=None):
        """
        Hourly sales analytics with revenue, transactions, and average order value
        
        Returns:
            List of hourly metrics
        """
        try:
            query = db.session.query(
                extract('hour', Sale.created_at).label('hour'),
                func.count(Sale.id).label('transaction_count'),
                func.coalesce(func.sum(Sale.grand_total), 0).label('total_revenue'),
                func.coalesce(func.avg(Sale.grand_total), 0).label('avg_order_value')
            )
            
            if start_date:
                query = query.filter(Sale.created_at >= start_date)
            if end_date:
                query = query.filter(Sale.created_at <= end_date)
            
            results = query.group_by(extract('hour', Sale.created_at)).order_by('hour').all()
            
            return [{
                'hour': safe_int(r.hour),
                'transaction_count': safe_int(r.transaction_count),
                'total_revenue': safe_number(r.total_revenue),
                'avg_order_value': safe_number(r.avg_order_value)
            } for r in results], None
            
        except Exception as e:
            _log_analytics_exception("Hourly sales analytics error", e, query if 'query' in locals() else None)
            return None, str(e)
    
    @staticmethod
    def get_top_cashiers(start_date=None, end_date=None, limit=10):
        """
        Top performing cashiers ranked by revenue
        
        Returns:
            List of cashier performance metrics
        """
        try:
            query = db.session.query(
                User.id,
                User.username,
                func.count(Sale.id).label('transaction_count'),
                func.coalesce(func.sum(Sale.grand_total), 0).label('total_revenue'),
                func.coalesce(func.avg(Sale.grand_total), 0).label('avg_basket_size')
            ).join(
                Sale, Sale.cashier_id == User.id
            )
            
            if start_date:
                query = query.filter(Sale.created_at >= start_date)
            if end_date:
                query = query.filter(Sale.created_at <= end_date)
            
            results = query.group_by(
                User.id, User.username
            ).order_by(
                desc('total_revenue')
            ).limit(limit).all()
            
            return [{
                'cashier_id': r.id,
                'cashier_name': r.username,
                'transaction_count': safe_int(r.transaction_count),
                'total_revenue': safe_number(r.total_revenue),
                'avg_basket_size': safe_number(r.avg_basket_size)
            } for r in results], None
            
        except Exception as e:
            _log_analytics_exception("Top cashiers analytics error", e, query if 'query' in locals() else None)
            return None, str(e)
    
    @staticmethod
    def get_profit_margin_by_category(start_date=None, end_date=None):
        """
        Profit margin analysis by product category
        
        Calculates:
            - Revenue
            - COGS (Cost of Goods Sold)
            - Gross Profit
            - Margin %
        """
        try:
            query = db.session.query(
                Product.category,
                func.coalesce(func.sum(SaleItem.subtotal), 0).label('revenue'),
                func.coalesce(func.sum(SaleItem.unit_cost * SaleItem.quantity), 0).label('cogs'),
                func.coalesce(func.sum(SaleItem.subtotal - (SaleItem.unit_cost * SaleItem.quantity)), 0).label('gross_profit')
            ).join(
                SaleItem, SaleItem.product_id == Product.id
            ).join(
                Sale, Sale.id == SaleItem.sale_id
            )
            
            if start_date:
                query = query.filter(Sale.created_at >= start_date)
            if end_date:
                query = query.filter(Sale.created_at <= end_date)
            
            results = query.group_by(Product.category).all()
            
            analytics = []
            for r in results:
                revenue = safe_number(r.revenue)
                cogs = safe_number(r.cogs)
                gross_profit = safe_number(r.gross_profit)
                margin_pct = ((revenue - cogs) / revenue * 100) if revenue > 0 else 0
                
                analytics.append({
                    'category': r.category,
                    'revenue': revenue,
                    'cogs': cogs,
                    'gross_profit': gross_profit,
                    'margin_percentage': round(margin_pct, 2)
                })
            
            return analytics, None
            
        except Exception as e:
            _log_analytics_exception("Profit margin analytics error", e, query if 'query' in locals() else None)
            return None, str(e)
    
    @staticmethod
    def get_dead_stock(days_threshold=30, min_stock=5):
        """
        Identify dead stock (products with no recent sales)
        
        Args:
            days_threshold: Days since last sale to consider dead
            min_stock: Minimum stock quantity to flag
        
        Returns:
            List of dead stock items
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_threshold)
            
            # Subquery for last sale date
            last_sale_subquery = db.session.query(
                SaleItem.product_id,
                func.max(Sale.created_at).label('last_sale_date')
            ).join(
                Sale, Sale.id == SaleItem.sale_id
            ).group_by(
                SaleItem.product_id
            ).subquery()
            
            # Main query
            query = db.session.query(
                Product.id,
                Product.name,
                Product.category,
                Product.stock_quantity,
                Product.cost,
                last_sale_subquery.c.last_sale_date
            ).outerjoin(
                last_sale_subquery,
                last_sale_subquery.c.product_id == Product.id
            ).filter(
                Product.is_active == True,
                Product.stock_quantity >= min_stock,
                or_(
                    last_sale_subquery.c.last_sale_date == None,
                    last_sale_subquery.c.last_sale_date < cutoff_date
                )
            )
            
            results = query.all()
            
            dead_stock = []
            for r in results:
                days_since_sale = None
                if r.last_sale_date:
                    days_since_sale = (datetime.utcnow() - r.last_sale_date).days
                else:
                    days_since_sale = 999  # Never sold
                
                stock_quantity = safe_number(r.stock_quantity)
                estimated_value = safe_number(r.cost) * stock_quantity
                
                dead_stock.append({
                    'product_id': r.id,
                    'product_name': r.name,
                    'category': r.category,
                    'stock_quantity': stock_quantity,
                    'days_since_last_sale': days_since_sale,
                    'estimated_inventory_value': round(estimated_value, 2),
                    'unit_cost': safe_number(r.cost)
                })
            
            return dead_stock, None
            
        except Exception as e:
            _log_analytics_exception("Dead stock analytics error", e, query if 'query' in locals() else None)
            return None, str(e)
    
    @staticmethod
    def get_monthly_growth(months=12):
        """
        Monthly growth analytics for revenue, expenses, and transactions
        
        Returns:
            Month-over-month growth percentages
        """
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=months * 30)
            
            # Monthly revenue
            revenue_query = db.session.query(
                extract('year', Sale.created_at).label('year'),
                extract('month', Sale.created_at).label('month'),
                func.coalesce(func.sum(Sale.grand_total), 0).label('revenue'),
                func.count(Sale.id).label('transaction_count')
            ).filter(
                Sale.created_at >= start_date
            ).group_by(
                extract('year', Sale.created_at),
                extract('month', Sale.created_at)
            ).order_by('year', 'month').all()
            
            # Monthly expenses
            expense_query = db.session.query(
                extract('year', FinanceTransaction.transaction_date).label('year'),
                extract('month', FinanceTransaction.transaction_date).label('month'),
                func.coalesce(func.sum(FinanceTransaction.amount), 0).label('expenses')
            ).filter(
                FinanceTransaction.transaction_type == 'expense',
                FinanceTransaction.transaction_date >= start_date
            ).group_by(
                extract('year', FinanceTransaction.transaction_date),
                extract('month', FinanceTransaction.transaction_date)
            ).order_by('year', 'month').all()
            
            # Combine data
            monthly_data = {}
            
            for r in revenue_query:
                key = f"{int(r.year)}-{int(r.month):02d}"
                monthly_data[key] = {
                    'year': int(r.year),
                    'month': int(r.month),
                    'revenue': safe_number(r.revenue),
                    'transaction_count': safe_int(r.transaction_count),
                    'expenses': 0
                }
            
            for e in expense_query:
                key = f"{int(e.year)}-{int(e.month):02d}"
                if key in monthly_data:
                    monthly_data[key]['expenses'] = safe_number(e.expenses)
                else:
                    monthly_data[key] = {
                        'year': int(e.year),
                        'month': int(e.month),
                        'revenue': 0,
                        'transaction_count': 0,
                        'expenses': safe_number(e.expenses)
                    }
            
            # Calculate growth rates
            sorted_months = sorted(monthly_data.keys())
            growth_data = []
            
            for i, month_key in enumerate(sorted_months):
                data = monthly_data[month_key]
                data['profit'] = data['revenue'] - data['expenses']
                
                if i > 0:
                    prev_key = sorted_months[i - 1]
                    prev_data = monthly_data[prev_key]
                    
                    # Revenue growth
                    if prev_data['revenue'] > 0:
                        data['revenue_growth_pct'] = round(
                            ((data['revenue'] - prev_data['revenue']) / prev_data['revenue']) * 100, 2
                        )
                    else:
                        data['revenue_growth_pct'] = 0
                    
                    # Expense growth
                    if prev_data['expenses'] > 0:
                        data['expense_growth_pct'] = round(
                            ((data['expenses'] - prev_data['expenses']) / prev_data['expenses']) * 100, 2
                        )
                    else:
                        data['expense_growth_pct'] = 0
                    
                    # Transaction growth
                    if prev_data['transaction_count'] > 0:
                        data['transaction_growth_pct'] = round(
                            ((data['transaction_count'] - prev_data['transaction_count']) / 
                             prev_data['transaction_count']) * 100, 2
                        )
                    else:
                        data['transaction_growth_pct'] = 0
                else:
                    data['revenue_growth_pct'] = 0
                    data['expense_growth_pct'] = 0
                    data['transaction_growth_pct'] = 0
                
                data['month_key'] = month_key
                growth_data.append(data)
            
            return growth_data, None
            
        except Exception as e:
            _log_analytics_exception("Monthly growth analytics error", e)
            return None, str(e)
    
    @staticmethod
    def get_revenue_vs_expenses(period='30d'):
        """
        Time-series comparison of revenue vs expenses
        
        Args:
            period: '7d', '30d', '90d', '1y'
        """
        try:
            # Calculate date range
            end_date = datetime.utcnow()
            if period == '7d':
                start_date = end_date - timedelta(days=7)
                group_by_format = 'day'
            elif period == '30d':
                start_date = end_date - timedelta(days=30)
                group_by_format = 'day'
            elif period == '90d':
                start_date = end_date - timedelta(days=90)
                group_by_format = 'week'
            elif period == '1y':
                start_date = end_date - timedelta(days=365)
                group_by_format = 'month'
            else:
                start_date = end_date - timedelta(days=30)
                group_by_format = 'day'
            
            # Revenue by period
            if group_by_format == 'day':
                revenue_query = db.session.query(
                    func.date(Sale.created_at).label('period'),
                    func.coalesce(func.sum(Sale.grand_total), 0).label('revenue')
                ).filter(
                    Sale.created_at >= start_date
                ).group_by(func.date(Sale.created_at)).order_by('period').all()
                
                expense_query = db.session.query(
                    func.date(FinanceTransaction.transaction_date).label('period'),
                    func.coalesce(func.sum(FinanceTransaction.amount), 0).label('expenses')
                ).filter(
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= start_date
                ).group_by(func.date(FinanceTransaction.transaction_date)).order_by('period').all()
            
            elif group_by_format == 'month':
                revenue_query = db.session.query(
                    extract('year', Sale.created_at).label('year'),
                    extract('month', Sale.created_at).label('month'),
                    func.coalesce(func.sum(Sale.grand_total), 0).label('revenue')
                ).filter(
                    Sale.created_at >= start_date
                ).group_by(
                    extract('year', Sale.created_at),
                    extract('month', Sale.created_at)
                ).order_by('year', 'month').all()
                
                expense_query = db.session.query(
                    extract('year', FinanceTransaction.transaction_date).label('year'),
                    extract('month', FinanceTransaction.transaction_date).label('month'),
                    func.coalesce(func.sum(FinanceTransaction.amount), 0).label('expenses')
                ).filter(
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= start_date
                ).group_by(
                    extract('year', FinanceTransaction.transaction_date),
                    extract('month', FinanceTransaction.transaction_date)
                ).order_by('year', 'month').all()
            
            # Combine data
            data_map = {}
            
            for r in revenue_query:
                if group_by_format == 'day':
                    key = str(r.period)
                else:
                    key = f"{int(r.year)}-{int(r.month):02d}"
                
                data_map[key] = {
                    'period': key,
                    'revenue': safe_number(r.revenue),
                    'expenses': 0
                }
            
            for e in expense_query:
                if group_by_format == 'day':
                    key = str(e.period)
                else:
                    key = f"{int(e.year)}-{int(e.month):02d}"
                
                if key in data_map:
                    data_map[key]['expenses'] = safe_number(e.expenses)
                else:
                    data_map[key] = {
                        'period': key,
                        'revenue': 0,
                        'expenses': safe_number(e.expenses)
                    }
            
            # Calculate net profit
            for key in data_map:
                data_map[key]['net_profit'] = data_map[key]['revenue'] - data_map[key]['expenses']
            
            result = sorted(data_map.values(), key=lambda x: x['period'])
            
            return result, None
            
        except Exception as e:
            _log_analytics_exception("Revenue vs expenses analytics error", e)
            return None, str(e)
    
    @staticmethod
    def get_inventory_turnover(start_date=None, end_date=None):
        """
        Inventory turnover ratio by category
        
        Formula: COGS / Average Inventory Value
        Higher ratio = faster moving inventory
        """
        try:
            # Calculate COGS by category
            cogs_query = db.session.query(
                Product.category,
                func.coalesce(func.sum(SaleItem.unit_cost * SaleItem.quantity), 0).label('cogs')
            ).join(
                SaleItem, SaleItem.product_id == Product.id
            ).join(
                Sale, Sale.id == SaleItem.sale_id
            )
            
            if start_date:
                cogs_query = cogs_query.filter(Sale.created_at >= start_date)
            if end_date:
                cogs_query = cogs_query.filter(Sale.created_at <= end_date)
            
            cogs_results = cogs_query.group_by(Product.category).all()
            
            # Calculate average inventory value by category
            inventory_query = db.session.query(
                Product.category,
                func.coalesce(func.sum(Product.cost * Product.stock_quantity), 0).label('inventory_value'),
                func.coalesce(func.sum(Product.stock_quantity), 0).label('total_stock')
            ).filter(
                Product.is_active == True
            ).group_by(Product.category).all()
            
            # Combine data
            turnover_data = []
            
            for cogs_row in cogs_results:
                category = cogs_row.category
                cogs = safe_number(cogs_row.cogs)
                
                # Find matching inventory
                inventory_value = 0
                total_stock = 0
                
                for inv_row in inventory_query:
                    if inv_row.category == category:
                        inventory_value = safe_number(inv_row.inventory_value)
                        total_stock = safe_number(inv_row.total_stock)
                        break
                
                # Calculate turnover ratio
                turnover_ratio = (cogs / inventory_value) if inventory_value > 0 else 0
                
                # Classify velocity
                if turnover_ratio > 4:
                    velocity = 'fast'
                elif turnover_ratio > 2:
                    velocity = 'moderate'
                else:
                    velocity = 'slow'
                
                turnover_data.append({
                    'category': category,
                    'cogs': cogs,
                    'avg_inventory_value': inventory_value,
                    'turnover_ratio': round(turnover_ratio, 2),
                    'stock_velocity': velocity,
                    'total_stock': total_stock,
                    'slow_moving': velocity == 'slow'
                })
            
            return turnover_data, None
            
        except Exception as e:
            _log_analytics_exception("Inventory turnover analytics error", e)
            return None, str(e)
    
    @staticmethod
    def get_procurement_costs(start_date=None, end_date=None):
        """
        Procurement cost analytics by supplier
        
        Tracks:
            - Supplier spending
            - Purchase frequency
            - Average order value
            - Supplier ranking
        """
        try:
            query = db.session.query(
                PurchaseOrder.vendor_id,
                func.count(PurchaseOrder.id).label('purchase_count'),
                func.coalesce(func.sum(PurchaseOrder.total_amount), 0).label('total_spent'),
                func.coalesce(func.avg(PurchaseOrder.total_amount), 0).label('avg_order_value')
            ).join(
                PurchaseRequest, PurchaseRequest.id == PurchaseOrder.purchase_request_id
            ).filter(
                PurchaseOrder.status.in_(['confirmed', 'shipped', 'delivered', 'completed'])
            )
            
            if start_date:
                query = query.filter(PurchaseOrder.order_date >= start_date)
            if end_date:
                query = query.filter(PurchaseOrder.order_date <= end_date)
            
            results = query.group_by(
                PurchaseOrder.vendor_id
            ).order_by(
                desc('total_spent')
            ).all()
            
            # Get vendor names
            from app.models import Vendor
            
            procurement_data = []
            for r in results:
                vendor = Vendor.query.get(r.vendor_id)
                
                procurement_data.append({
                    'vendor_id': r.vendor_id,
                    'vendor_name': vendor.name if vendor else 'Unknown',
                    'purchase_count': safe_int(r.purchase_count),
                    'total_spent': safe_number(r.total_spent),
                    'avg_order_value': safe_number(r.avg_order_value)
                })
            
            return procurement_data, None
            
        except Exception as e:
            _log_analytics_exception("Procurement cost analytics error", e, query if 'query' in locals() else None)
            return None, str(e)
    
    @staticmethod
    def get_kpi_summary():
        """
        Comprehensive KPI summary for enterprise dashboard
        
        Returns:
            Dictionary with all key performance indicators
        """
        try:
            # Today's revenue
            today = datetime.utcnow().date()
            today_start = datetime.combine(today, datetime.min.time())
            today_end = datetime.combine(today, datetime.max.time())
            
            today_revenue_query = db.session.query(func.coalesce(func.sum(Sale.grand_total), 0)).filter(
                Sale.created_at >= today_start,
                Sale.created_at <= today_end
            )
            today_revenue = safe_number(today_revenue_query.scalar())
            
            # This month's revenue
            month_start = today.replace(day=1)
            month_revenue_query = db.session.query(func.coalesce(func.sum(Sale.grand_total), 0)).filter(
                Sale.created_at >= month_start
            )
            month_revenue = safe_number(month_revenue_query.scalar())
            
            # Gross profit (revenue - COGS)
            gross_profit_query = db.session.query(
                func.coalesce(
                    func.sum(SaleItem.subtotal - (SaleItem.unit_cost * SaleItem.quantity)),
                    0
                ).label('gross_profit')
            ).join(Sale, Sale.id == SaleItem.sale_id).filter(
                Sale.created_at >= month_start
            )
            gross_profit = safe_number(gross_profit_query.scalar())
            
            # Net profit (gross profit - expenses)
            month_expenses_query = db.session.query(func.coalesce(func.sum(FinanceTransaction.amount), 0)).filter(
                FinanceTransaction.transaction_type == 'expense',
                FinanceTransaction.transaction_date >= month_start
            )
            month_expenses = safe_number(month_expenses_query.scalar())
            
            net_profit = gross_profit - month_expenses
            
            # Profit margin
            profit_margin = (net_profit / month_revenue * 100) if month_revenue > 0 else 0
            
            # Inventory value
            inventory_value = db.session.query(
                func.coalesce(func.sum(Product.cost * Product.stock_quantity), 0)
            ).filter(Product.is_active == True).scalar()
            inventory_value = safe_number(inventory_value)
            
            # Average order value
            avg_order_value = db.session.query(func.coalesce(func.avg(Sale.grand_total), 0)).filter(
                Sale.created_at >= month_start
            ).scalar()
            avg_order_value = safe_number(avg_order_value)
            
            # Dead stock count
            dead_stock_result, _ = AnalyticsService.get_dead_stock(30, 5)
            dead_stock_count = len(dead_stock_result) if dead_stock_result else 0
            
            # Total transactions this month
            transaction_count = db.session.query(func.coalesce(func.count(Sale.id), 0)).filter(
                Sale.created_at >= month_start
            ).scalar()
            transaction_count = safe_int(transaction_count)
            
            # Best selling products
            best_selling_query = db.session.query(
                Product.id,
                Product.name,
                Product.category,
                func.coalesce(func.sum(SaleItem.quantity), 0).label('total_sold')
            ).outerjoin(
                SaleItem, Product.id == SaleItem.product_id
            ).outerjoin(
                Sale, Sale.id == SaleItem.sale_id
            ).filter(
                Sale.created_at >= month_start
            ).group_by(
                Product.id, Product.name, Product.category
            ).order_by(desc('total_sold')).limit(5).all()
            
            # Worst selling products (low sales)
            worst_selling_query = db.session.query(
                Product.id,
                Product.name,
                Product.category,
                func.coalesce(func.sum(SaleItem.quantity), 0).label('total_sold')
            ).outerjoin(
                SaleItem, Product.id == SaleItem.product_id
            ).outerjoin(
                Sale, Sale.id == SaleItem.sale_id
            ).filter(
                Sale.created_at >= month_start
            ).group_by(
                Product.id, Product.name, Product.category
            ).order_by('total_sold').limit(5).all()
            
            # Low stock risk products
            low_stock_query = db.session.query(
                Product.id,
                Product.name,
                Product.category,
                Product.stock_quantity,
                Product.min_stock_level
            ).filter(
                Product.is_active == True,
                Product.stock_quantity <= Product.min_stock_level
            ).order_by(Product.stock_quantity).limit(10).all()
            
            # Top profit category
            profit_by_category = db.session.query(
                Product.category,
                func.coalesce(
                    func.sum(SaleItem.subtotal - (SaleItem.unit_cost * SaleItem.quantity)),
                    0
                ).label('profit')
            ).join(
                SaleItem, Product.id == SaleItem.product_id
            ).join(Sale, Sale.id == SaleItem.sale_id).filter(
                Sale.created_at >= month_start
            ).group_by(Product.category).order_by(desc('profit')).first()
            
            # Busiest sales hour
            busiest_hour_query = db.session.query(
                extract('hour', Sale.created_at).label('hour'),
                func.count(Sale.id).label('transaction_count')
            ).filter(
                Sale.created_at >= month_start
            ).group_by('hour').order_by(desc('transaction_count')).first()
            
            return {
                'revenue_today': safe_number(today_revenue),
                'revenue_this_month': safe_number(month_revenue),
                'gross_profit': safe_number(gross_profit),
                'net_profit': safe_number(net_profit),
                'profit_margin_percentage': round(profit_margin, 2),
                'inventory_value': safe_number(inventory_value),
                'average_order_value': safe_number(avg_order_value),
                'dead_stock_count': safe_int(dead_stock_count),
                'transaction_count_this_month': safe_int(transaction_count),
                'best_selling_products': [
                    {
                        'id': p.id,
                        'name': p.name,
                        'category': p.category,
                        'total_sold': safe_int(p.total_sold)
                    }
                    for p in best_selling_query
                ],
                'worst_selling_products': [
                    {
                        'id': p.id,
                        'name': p.name,
                        'category': p.category,
                        'total_sold': safe_int(p.total_sold)
                    }
                    for p in worst_selling_query
                ],
                'low_stock_risk_products': [
                    {
                        'id': p.id,
                        'name': p.name,
                        'category': p.category,
                        'stock_quantity': safe_number(p.stock_quantity),
                        'min_stock_level': safe_number(p.min_stock_level),
                        'risk_level': 'critical' if safe_number(p.stock_quantity) == 0 else 'low'
                    }
                    for p in low_stock_query
                ],
                'top_profit_category': {
                    'category': profit_by_category.category,
                    'profit': safe_number(profit_by_category.profit)
                } if profit_by_category else {'category': None, 'profit': 0},
                'busiest_sales_hour': {
                    'hour': safe_int(busiest_hour_query.hour) if busiest_hour_query else 0,
                    'transaction_count': safe_int(busiest_hour_query.transaction_count) if busiest_hour_query else 0
                }
            }, None
            
        except Exception as e:
            _log_analytics_exception("KPI summary analytics error", e)
            return {
                'revenue': 0,
                'profit': 0,
                'transactions': 0,
                'growth': 0,
                'revenue_today': 0,
                'revenue_this_month': 0,
                'gross_profit': 0,
                'net_profit': 0,
                'profit_margin_percentage': 0,
                'inventory_value': 0,
                'average_order_value': 0,
                'dead_stock_count': 0,
                'transaction_count_this_month': 0,
                'best_selling_products': [],
                'worst_selling_products': [],
                'low_stock_risk_products': [],
                'top_profit_category': {'category': None, 'profit': 0},
                'busiest_sales_hour': {'hour': 0, 'transaction_count': 0}
            }, str(e)
