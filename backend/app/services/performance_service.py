"""
Performance Optimization Service
Query optimization, caching, and performance monitoring
"""

import time
import functools
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_, desc, asc
from sqlalchemy.orm import selectinload, joinedload, contains_eager
from sqlalchemy.orm.strategy_options import Load
from app import db
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.models.inventory_movement import InventoryMovement
from app.models import PurchaseRequest, PurchaseOrder
from app.models.finance import FinanceTransaction
from app.models.branch import Branch
from app.models.employee import Employee
import logging

logger = logging.getLogger(__name__)

class PerformanceService:
    """Performance optimization and monitoring service"""
    
    def __init__(self):
        self.query_cache = {}
        self.cache_timeout = 300  # 5 minutes
        self.performance_metrics = {
            'query_times': [],
            'cache_hits': 0,
            'cache_misses': 0,
            'slow_queries': []
        }
    
    def get_optimized_products(self, branch_id=None, include_related=True, limit=None):
        """Get products with optimized loading"""
        try:
            start_time = time.time()
            
            # Build base query with optimized loading
            query = Product.query.filter_by(is_active=True)
            
            if branch_id:
                query = query.filter_by(branch_id=branch_id)
            
            if include_related:
                # Use selectinload for better performance on one-to-many relationships
                query = query.options(
                    selectinload(Product.sale_items),  # Load sale items efficiently
                    selectinload(Product.inventory_movements),  # Load inventory movements
                    joinedload(Product.branch)  # Use joinedload for many-to-one
                )
            
            if limit:
                query = query.limit(limit)
            
            products = query.all()
            
            # Record performance metrics
            query_time = (time.time() - start_time) * 1000
            self._record_query_time('get_optimized_products', query_time)
            
            return products
            
        except Exception as e:
            logger.error(f"Optimized products query error: {str(e)}")
            raise
    
    def get_optimized_sales(self, branch_id=None, start_date=None, end_date=None, include_items=True, page=1, per_page=50):
        """Get sales with optimized loading and pagination"""
        try:
            start_time = time.time()
            
            # Build base query
            query = Sale.query.filter_by(status='completed')
            
            if branch_id:
                query = query.filter_by(branch_id=branch_id)
            
            if start_date:
                query = query.filter(Sale.created_at >= start_date)
            
            if end_date:
                query = query.filter(Sale.created_at <= end_date)
            
            # Optimize loading strategy
            if include_items:
                # Use joinedload for better performance on one-to-many within pagination
                query = query.options(
                    joinedload(Sale.items).joinedload(SaleItem.product),
                    joinedload(Sale.cashier),
                    joinedload(Sale.branch)
                )
            else:
                query = query.options(
                    joinedload(Sale.cashier),
                    joinedload(Sale.branch)
                )
            
            # Apply pagination
            query = query.order_by(desc(Sale.created_at))
            paginated_query = query.paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            # Record performance metrics
            query_time = (time.time() - start_time) * 1000
            self._record_query_time('get_optimized_sales', query_time)
            
            return paginated_query
            
        except Exception as e:
            logger.error(f"Optimized sales query error: {str(e)}")
            raise
    
    def get_optimized_analytics_summary(self, branch_id=None, days=30):
        """Get analytics summary with optimized aggregation"""
        try:
            start_time = time.time()
            
            # Cache key
            cache_key = f'analytics_summary_{branch_id}_{days}'
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                self.performance_metrics['cache_hits'] += 1
                return cached_result
            
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # Use optimized aggregation queries
            sales_summary = db.session.query(
                func.count(Sale.id).label('total_sales'),
                func.sum(Sale.grand_total).label('total_revenue'),
                func.avg(Sale.grand_total).label('avg_order_value'),
                func.count(func.distinct(Sale.cashier_id)).label('active_cashiers')
            ).filter(
                and_(
                    Sale.status == 'completed',
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date
                )
            )
            
            if branch_id:
                sales_summary = sales_summary.filter(Sale.branch_id == branch_id)
            
            sales_result = sales_summary.first()
            
            # Get top products with optimized query
            top_products = db.session.query(
                Product.name,
                func.sum(SaleItem.quantity).label('total_sold'),
                func.sum(SaleItem.subtotal).label('total_revenue')
            ).join(SaleItem).join(Sale).filter(
                and_(
                    Sale.status == 'completed',
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date
                )
            )
            
            if branch_id:
                top_products = top_products.filter(Sale.branch_id == branch_id)
            
            top_products = top_products.group_by(Product.id, Product.name).order_by(
                desc(func.sum(SaleItem.quantity))
            ).limit(10).all()
            
            # Get hourly sales pattern
            hourly_sales = db.session.query(
                func.extract('hour', Sale.created_at).label('hour'),
                func.count(Sale.id).label('transaction_count'),
                func.sum(Sale.grand_total).label('total_revenue')
            ).filter(
                and_(
                    Sale.status == 'completed',
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date
                )
            )
            
            if branch_id:
                hourly_sales = hourly_sales.filter(Sale.branch_id == branch_id)
            
            hourly_sales = hourly_sales.group_by(
                func.extract('hour', Sale.created_at)
            ).order_by('hour').all()
            
            # Compile results
            result = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': days
                },
                'sales_summary': {
                    'total_sales': sales_result.total_sales or 0,
                    'total_revenue': float(sales_result.total_revenue or 0),
                    'avg_order_value': float(sales_result.avg_order_value or 0),
                    'active_cashiers': sales_result.active_cashiers or 0
                },
                'top_products': [
                    {
                        'name': product.name,
                        'total_sold': int(product.total_sold),
                        'total_revenue': float(product.total_revenue)
                    }
                    for product in top_products
                ],
                'hourly_sales': [
                    {
                        'hour': int(hour.hour),
                        'transaction_count': hour.transaction_count,
                        'total_revenue': float(hour.total_revenue)
                    }
                    for hour in hourly_sales
                ]
            }
            
            # Cache the result
            self._set_cache(cache_key, result)
            self.performance_metrics['cache_misses'] += 1
            
            # Record performance metrics
            query_time = (time.time() - start_time) * 1000
            self._record_query_time('get_optimized_analytics_summary', query_time)
            
            return result
            
        except Exception as e:
            logger.error(f"Optimized analytics summary error: {str(e)}")
            raise
    
    def get_optimized_inventory_summary(self, branch_id=None):
        """Get inventory summary with optimized queries"""
        try:
            start_time = time.time()
            
            # Cache key
            cache_key = f'inventory_summary_{branch_id}'
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                self.performance_metrics['cache_hits'] += 1
                return cached_result
            
            # Use optimized aggregation
            query = db.session.query(
                func.count(Product.id).label('total_products'),
                func.sum(Product.stock_quantity * Product.cost).label('total_value'),
                func.count(func.case([(Product.stock_quantity <= Product.min_stock_level, 1)])).label('low_stock_count'),
                func.count(func.case([(Product.stock_quantity == 0, 1)])).label('out_of_stock_count'),
                func.count(func.case([(Product.days_since_last_sale >= 30, 1)])).label('dead_stock_count')
            ).filter(Product.is_active == True)
            
            if branch_id:
                query = query.filter(Product.branch_id == branch_id)
            
            result = query.first()
            
            # Get category breakdown
            category_breakdown = db.session.query(
                Product.category,
                func.count(Product.id).label('product_count'),
                func.sum(Product.stock_quantity * Product.cost).label('category_value')
            ).filter(Product.is_active == True)
            
            if branch_id:
                category_breakdown = category_breakdown.filter(Product.branch_id == branch_id)
            
            category_breakdown = category_breakdown.group_by(Product.category).all()
            
            # Compile results
            summary = {
                'total_products': result.total_products or 0,
                'total_inventory_value': float(result.total_value or 0),
                'low_stock_count': result.low_stock_count or 0,
                'out_of_stock_count': result.out_of_stock_count or 0,
                'dead_stock_count': result.dead_stock_count or 0,
                'category_breakdown': [
                    {
                        'category': cat.category,
                        'product_count': cat.product_count,
                        'category_value': float(cat.category_value)
                    }
                    for cat in category_breakdown
                ]
            }
            
            # Cache the result
            self._set_cache(cache_key, summary)
            self.performance_metrics['cache_misses'] += 1
            
            # Record performance metrics
            query_time = (time.time() - start_time) * 1000
            self._record_query_time('get_optimized_inventory_summary', query_time)
            
            return summary
            
        except Exception as e:
            logger.error(f"Optimized inventory summary error: {str(e)}")
            raise
    
    def get_optimized_financial_summary(self, branch_id=None, days=30):
        """Get financial summary with optimized queries"""
        try:
            start_time = time.time()
            
            # Cache key
            cache_key = f'financial_summary_{branch_id}_{days}'
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                self.performance_metrics['cache_hits'] += 1
                return cached_result
            
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # Revenue summary
            revenue_query = db.session.query(
                func.sum(Sale.grand_total).label('total_revenue'),
                func.count(Sale.id).label('transaction_count'),
                func.avg(Sale.grand_total).label('avg_transaction_value')
            ).filter(
                and_(
                    Sale.status == 'completed',
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date
                )
            )
            
            if branch_id:
                revenue_query = revenue_query.filter(Sale.branch_id == branch_id)
            
            revenue_result = revenue_query.first()
            
            # Expense summary
            expense_query = db.session.query(
                func.sum(FinanceTransaction.amount).label('total_expenses'),
                func.count(FinanceTransaction.id).label('transaction_count')
            ).filter(
                and_(
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= start_date.date(),
                    FinanceTransaction.transaction_date <= end_date.date()
                )
            )
            
            if branch_id:
                expense_query = expense_query.filter(FinanceTransaction.branch_id == branch_id)
            
            expense_result = expense_query.first()
            
            # Expense breakdown by category
            expense_breakdown = db.session.query(
                FinanceTransaction.category,
                func.sum(FinanceTransaction.amount).label('category_total'),
                func.count(FinanceTransaction.id).label('transaction_count')
            ).filter(
                and_(
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= start_date.date(),
                    FinanceTransaction.transaction_date <= end_date.date()
                )
            )
            
            if branch_id:
                expense_breakdown = expense_breakdown.filter(FinanceTransaction.branch_id == branch_id)
            
            expense_breakdown = expense_breakdown.group_by(FinanceTransaction.category).all()
            
            # Calculate profit metrics
            total_revenue = float(revenue_result.total_revenue or 0)
            total_expenses = float(expense_result.total_expenses or 0)
            gross_profit = total_revenue - total_expenses
            profit_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
            
            # Compile results
            summary = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': days
                },
                'revenue': {
                    'total_revenue': total_revenue,
                    'transaction_count': revenue_result.transaction_count or 0,
                    'avg_transaction_value': float(revenue_result.avg_transaction_value or 0)
                },
                'expenses': {
                    'total_expenses': total_expenses,
                    'transaction_count': expense_result.transaction_count or 0
                },
                'profitability': {
                    'gross_profit': gross_profit,
                    'profit_margin': profit_margin
                },
                'expense_breakdown': [
                    {
                        'category': expense.category,
                        'total': float(expense.category_total),
                        'transaction_count': expense.transaction_count
                    }
                    for expense in expense_breakdown
                ]
            }
            
            # Cache the result
            self._set_cache(cache_key, summary)
            self.performance_metrics['cache_misses'] += 1
            
            # Record performance metrics
            query_time = (time.time() - start_time) * 1000
            self._record_query_time('get_optimized_financial_summary', query_time)
            
            return summary
            
        except Exception as e:
            logger.error(f"Optimized financial summary error: {str(e)}")
            raise
    
    def get_optimized_procurement_summary(self, branch_id=None, days=30):
        """Get procurement summary with optimized queries"""
        try:
            start_time = time.time()
            
            # Cache key
            cache_key = f'procurement_summary_{branch_id}_{days}'
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                self.performance_metrics['cache_hits'] += 1
                return cached_result
            
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # Purchase requests summary
            pr_summary = db.session.query(
                func.count(PurchaseRequest.id).label('total_requests'),
                func.sum(PurchaseRequest.estimated_total).label('total_value'),
                func.count(func.case([(PurchaseRequest.status == 'pending', 1)])).label('pending_count'),
                func.count(func.case([(PurchaseRequest.status == 'approved', 1)])).label('approved_count'),
                func.count(func.case([(PurchaseRequest.status == 'completed', 1)])).label('completed_count')
            ).filter(PurchaseRequest.request_date >= start_date)
            
            if branch_id:
                pr_summary = pr_summary.filter(PurchaseRequest.branch_id == branch_id)
            
            pr_result = pr_summary.first()
            
            # Purchase orders summary
            po_summary = db.session.query(
                func.count(PurchaseOrder.id).label('total_orders'),
                func.sum(PurchaseOrder.total_amount).label('total_value'),
                func.count(func.case([(PurchaseOrder.status == 'pending', 1)])).label('pending_count'),
                func.count(func.case([(PurchaseOrder.status == 'completed', 1)])).label('completed_count')
            ).filter(PurchaseOrder.order_date >= start_date)
            
            if branch_id:
                po_summary = po_summary.filter(PurchaseOrder.branch_id == branch_id)
            
            po_result = po_summary.first()
            
            # Compile results
            summary = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': days
                },
                'purchase_requests': {
                    'total_requests': pr_result.total_requests or 0,
                    'total_value': float(pr_result.total_value or 0),
                    'pending_count': pr_result.pending_count or 0,
                    'approved_count': pr_result.approved_count or 0,
                    'completed_count': pr_result.completed_count or 0
                },
                'purchase_orders': {
                    'total_orders': po_result.total_orders or 0,
                    'total_value': float(po_result.total_value or 0),
                    'pending_count': po_result.pending_count or 0,
                    'completed_count': po_result.completed_count or 0
                }
            }
            
            # Cache the result
            self._set_cache(cache_key, summary)
            self.performance_metrics['cache_misses'] += 1
            
            # Record performance metrics
            query_time = (time.time() - start_time) * 1000
            self._record_query_time('get_optimized_procurement_summary', query_time)
            
            return summary
            
        except Exception as e:
            logger.error(f"Optimized procurement summary error: {str(e)}")
            raise
    
    def _record_query_time(self, query_name, query_time):
        """Record query performance metrics"""
        self.performance_metrics['query_times'].append({
            'query': query_name,
            'time_ms': query_time,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        # Keep only last 1000 query times
        if len(self.performance_metrics['query_times']) > 1000:
            self.performance_metrics['query_times'] = self.performance_metrics['query_times'][-1000:]
        
        # Log slow queries
        if query_time > 1000:  # More than 1 second
            self.performance_metrics['slow_queries'].append({
                'query': query_name,
                'time_ms': query_time,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            # Keep only last 100 slow queries
            if len(self.performance_metrics['slow_queries']) > 100:
                self.performance_metrics['slow_queries'] = self.performance_metrics['slow_queries'][-100:]
            
            logger.warning(f"Slow query detected: {query_name} took {query_time:.2f}ms")
    
    def _get_from_cache(self, key):
        """Get value from cache"""
        if key in self.query_cache:
            cached_time, value = self.query_cache[key]
            if (datetime.utcnow() - cached_time).seconds < self.cache_timeout:
                return value
            else:
                # Remove expired cache entry
                del self.query_cache[key]
        return None
    
    def _set_cache(self, key, value):
        """Set value in cache"""
        self.query_cache[key] = (datetime.utcnow(), value)
        
        # Limit cache size
        if len(self.query_cache) > 100:
            # Remove oldest entries
            oldest_keys = sorted(
                self.query_cache.keys(),
                key=lambda k: self.query_cache[k][0]
            )[:10]
            for k in oldest_keys:
                del self.query_cache[k]
    
    def clear_cache(self):
        """Clear performance cache"""
        self.query_cache.clear()
        self.performance_metrics['cache_hits'] = 0
        self.performance_metrics['cache_misses'] = 0
    
    def get_performance_metrics(self):
        """Get performance metrics"""
        total_queries = len(self.performance_metrics['query_times'])
        avg_query_time = 0
        
        if total_queries > 0:
            avg_query_time = sum(q['time_ms'] for q in self.performance_metrics['query_times']) / total_queries
        
        cache_total = self.performance_metrics['cache_hits'] + self.performance_metrics['cache_misses']
        cache_hit_rate = 0
        if cache_total > 0:
            cache_hit_rate = (self.performance_metrics['cache_hits'] / cache_total) * 100
        
        return {
            'total_queries': total_queries,
            'avg_query_time_ms': round(avg_query_time, 2),
            'slow_queries_count': len(self.performance_metrics['slow_queries']),
            'cache_hit_rate': round(cache_hit_rate, 2),
            'cache_hits': self.performance_metrics['cache_hits'],
            'cache_misses': self.performance_metrics['cache_misses'],
            'cache_size': len(self.query_cache),
            'recent_slow_queries': self.performance_metrics['slow_queries'][-5:],
            'recent_query_times': self.performance_metrics['query_times'][-10:]
        }
    
    def optimize_database_indexes(self):
        """Get recommendations for database optimization"""
        recommendations = []
        
        # Analyze slow queries for index recommendations
        for slow_query in self.performance_metrics['slow_queries'][-10:]:
            query_name = slow_query['query']
            
            if 'sales' in query_name.lower():
                recommendations.append({
                    'type': 'index',
                    'table': 'sales',
                    'columns': ['branch_id', 'created_at', 'status'],
                    'reason': 'Frequent filtering on sales queries'
                })
            
            if 'inventory' in query_name.lower():
                recommendations.append({
                    'type': 'index',
                    'table': 'products',
                    'columns': ['branch_id', 'is_active', 'stock_quantity'],
                    'reason': 'Frequent inventory filtering'
                })
        
        # General recommendations
        recommendations.extend([
            {
                'type': 'partitioning',
                'table': 'sales',
                'reason': 'Consider partitioning by date for large datasets'
            },
            {
                'type': 'materialized_view',
                'table': 'analytics_summary',
                'reason': 'Consider materialized views for complex aggregations'
            }
        ])
        
        return recommendations

# Performance monitoring decorator
def monitor_performance(query_name=None):
    """Decorator to monitor function performance"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = (time.time() - start_time) * 1000
                
                # Log performance
                logger.info(f"Performance: {query_name or func.__name__} took {execution_time:.2f}ms")
                
                return result
            except Exception as e:
                execution_time = (time.time() - start_time) * 1000
                logger.error(f"Performance Error: {query_name or func.__name__} failed after {execution_time:.2f}ms - {str(e)}")
                raise
        
        return wrapper
    return decorator

# Global performance service instance
performance_service = PerformanceService()
