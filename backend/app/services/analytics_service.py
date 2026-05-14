"""
Enterprise 
Analytics Service
Provides business intelligence and analytics for BurgerPOS CRM
"""

from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_, extract, desc, inspect
from flask import current_app
from app import db
from app.models.sale import Sale, SaleItem
from app.models.product import Product
from app.models.inventory_movement import InventoryMovement
from app.models import PurchaseRequest, PurchaseOrder, Vendor
from app.models.finance import FinanceTransaction
from app.models.user import User
from app.models.analytics_summary import (
    ActivityLog,
    CategoryPerformanceSummary,
    DailySalesSummary,
    MonthlyFinanceSummary,
    ProductPerformanceSummary,
)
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

VALID_RANGES = {'today', 'week', 'month', 'quarter', 'year'}
RANGE_ALIASES = {
    '1d': 'today',
    '7d': 'week',
    '30d': 'month',
    '90d': 'quarter',
    '1y': 'year',
}
SUMMARY_TABLES = {
    'activity_logs',
    'category_performance_summary',
    'daily_sales_summary',
    'monthly_finance_summary',
    'product_performance_summary',
}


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


def normalize_range(date_range):
    normalized = RANGE_ALIASES.get(str(date_range or '').strip().lower(), str(date_range or '').strip().lower())
    return normalized if normalized in VALID_RANGES else 'month'


def empty_kpi_summary():
    return {
        'revenue': 0,
        'profit': 0,
        'transactions': 0,
        'growth': 0,
        'revenue_today': 0,
        'revenue_this_month': 0,
        'gross_profit': 0,
        'net_profit': 0,
        'cogs': 0,
        'gross_profit_margin_percentage': 0,
        'net_profit_margin_percentage': 0,
        'profit_margin_percentage': 0,
        'inventory_value': 0,
        'inventory_turnover_ratio': 0,
        'average_order_value': 0,
        'daily_burn_rate': 0,
        'dead_stock_count': 0,
        'transaction_count_this_month': 0,
        'category_contribution': [],
        'top_performing_hours': [],
        'sales_per_cashier': [],
        'fast_moving_products': [],
        'slow_moving_products': [],
        'best_selling_products': [],
        'worst_selling_products': [],
        'low_stock_risk_products': [],
        'top_profit_category': {'category': None, 'profit': 0},
        'busiest_sales_hour': {'hour': 0, 'transaction_count': 0}
    }


def empty_business_intelligence(date_range='month', start=None, end=None):
    now = datetime.utcnow()
    return {
        'success': True,
        'generated_at': now.isoformat(),
        'range': {
            'key': normalize_range(date_range),
            'start_date': (start or now).isoformat(),
            'end_date': (end or now).isoformat()
        },
        'kpis': empty_kpi_summary(),
        'insights': [],
        'forecast': {
            'method': 'empty_state',
            'generated_at': now.isoformat(),
            'horizon_days': 7,
            'revenue_projection_7d': 0,
            'order_projection_7d': 0,
            'daily_revenue_forecast': [],
            'product_demand_prediction': [],
            'procurement_trend': {'suggested_reorder_count': 0, 'explanation': 'No historical data available.'}
        },
        'summaries': {
            'daily_sales': [],
            'category_performance': [],
            'product_velocity': [],
            'sales_per_cashier': []
        },
        'ai_context': {
            'schema_version': 'bi.v1',
            'question_ready_topics': [],
            'notes': 'Empty-safe response. Run migrations and add transactions for richer analytics.'
        }
    }


class AnalyticsService:
    """Enterprise analytics and business intelligence service"""

    @staticmethod
    def _date_window(date_range='30d', start_date=None, end_date=None):
        """Normalize dashboard range selectors into concrete datetimes."""
        date_range = normalize_range(date_range)
        end = end_date or datetime.utcnow()
        if start_date:
            start = start_date
        elif date_range == 'today':
            start = datetime.combine(end.date(), datetime.min.time())
        elif date_range == 'week':
            start = end - timedelta(days=7)
        elif date_range == 'month':
            start = end - timedelta(days=30)
        elif date_range == 'quarter':
            start = end - timedelta(days=90)
        elif date_range == 'year':
            start = end - timedelta(days=365)
        else:
            start = end - timedelta(days=30)
        return start, end

    @staticmethod
    def summary_tables_available():
        """Return False when aggregation migration has not been applied yet."""
        try:
            existing_tables = set(inspect(db.engine).get_table_names())
            missing = sorted(SUMMARY_TABLES - existing_tables)
            if missing:
                current_app.logger.warning("Analytics summary tables missing; using empty-safe BI response: %s", missing)
                return False
            return True
        except Exception as exc:
            current_app.logger.warning("Unable to inspect analytics summary tables: %s", exc)
            return False

    @staticmethod
    def _pct_change(current, previous):
        current = safe_number(current)
        previous = safe_number(previous)
        if previous == 0:
            return 0 if current == 0 else 100
        return round(((current - previous) / previous) * 100, 2)

    @staticmethod
    def _linear_forecast(values, days=7):
        """Small explainable trend forecast. Falls back to moving average on short series."""
        numeric = [safe_number(v) for v in values if v is not None]
        if not numeric:
            return [0 for _ in range(days)]
        if len(numeric) < 3:
            avg = sum(numeric) / len(numeric)
            return [round(avg, 2) for _ in range(days)]

        n = len(numeric)
        xs = list(range(n))
        x_mean = sum(xs) / n
        y_mean = sum(numeric) / n
        denom = sum((x - x_mean) ** 2 for x in xs)
        slope = sum((x - x_mean) * (numeric[x] - y_mean) for x in xs) / denom if denom else 0
        intercept = y_mean - slope * x_mean
        moving_avg = sum(numeric[-7:]) / min(7, n)

        forecast = []
        for offset in range(1, days + 1):
            trend_value = intercept + slope * (n - 1 + offset)
            blended = (trend_value * 0.6) + (moving_avg * 0.4)
            forecast.append(round(max(0, blended), 2))
        return forecast

    @staticmethod
    def _upsert(model, lookup, values):
        if not AnalyticsService.summary_tables_available():
            return None
        row = model.query.filter_by(**lookup).first()
        if row is None:
            row = model(**lookup)
            db.session.add(row)
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.utcnow()
        return row

    @staticmethod
    def log_activity(user_id, action_type, entity_type, entity_id=None, old_value=None, new_value=None, commit=False):
        """Write normalized operational activity events for audit and future AI context."""
        if not AnalyticsService.summary_tables_available():
            return None
        log = ActivityLog(
            user_id=user_id,
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            old_value=old_value,
            new_value=new_value,
            timestamp=datetime.utcnow()
        )
        db.session.add(log)
        if commit:
            db.session.commit()
        return log

    @staticmethod
    def refresh_aggregations(start_date=None, end_date=None, commit=True):
        """
        Refresh summary tables used by enterprise analytics.

        This method is intentionally deterministic and can be called after a POS commit
        or by a scheduled job without changing transaction semantics.
        """
        try:
            if not AnalyticsService.summary_tables_available():
                return {
                    'daily_sales_summary': 0,
                    'monthly_finance_summary': 0,
                    'product_performance_summary': 0,
                    'category_performance_summary': 0,
                    'refreshed_at': datetime.utcnow().isoformat(),
                    'skipped': True,
                    'message': 'Analytics summary tables are not migrated yet.'
                }, None

            start, end = AnalyticsService._date_window('30d', start_date, end_date)
            today = datetime.utcnow().date()
            rolling_start = start.date()

            daily_rows = db.session.query(
                func.date(Sale.created_at).label('summary_date'),
                Sale.branch_id,
                func.coalesce(func.sum(Sale.grand_total), 0).label('revenue'),
                func.coalesce(func.sum(Sale.tax_amount), 0).label('tax_amount'),
                func.coalesce(func.sum(Sale.discount_amount), 0).label('discount_amount'),
                func.count(Sale.id).label('order_count'),
                func.coalesce(func.sum(SaleItem.quantity), 0).label('item_count'),
                func.coalesce(func.sum(SaleItem.unit_cost * SaleItem.quantity), 0).label('cogs'),
            ).outerjoin(
                SaleItem, SaleItem.sale_id == Sale.id
            ).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).group_by(
                func.date(Sale.created_at),
                Sale.branch_id
            ).all()

            for row in daily_rows:
                summary_date = row.summary_date
                if isinstance(summary_date, str):
                    summary_date = datetime.strptime(summary_date, '%Y-%m-%d').date()
                revenue = safe_number(row.revenue)
                cogs = safe_number(row.cogs)
                orders = safe_int(row.order_count)
                AnalyticsService._upsert(DailySalesSummary, {
                    'summary_date': summary_date,
                    'branch_id': row.branch_id,
                }, {
                    'revenue': revenue,
                    'gross_profit': revenue - cogs,
                    'cogs': cogs,
                    'tax_amount': safe_number(row.tax_amount),
                    'discount_amount': safe_number(row.discount_amount),
                    'order_count': orders,
                    'item_count': safe_int(row.item_count),
                    'average_order_value': revenue / orders if orders else 0,
                })

            month_rows = db.session.query(
                extract('year', Sale.created_at).label('year'),
                extract('month', Sale.created_at).label('month'),
                Sale.branch_id,
                func.coalesce(func.sum(Sale.grand_total), 0).label('revenue'),
                func.count(Sale.id).label('transaction_count'),
                func.coalesce(func.sum(SaleItem.unit_cost * SaleItem.quantity), 0).label('cogs'),
            ).outerjoin(
                SaleItem, SaleItem.sale_id == Sale.id
            ).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).group_by(
                extract('year', Sale.created_at),
                extract('month', Sale.created_at),
                Sale.branch_id
            ).all()

            for row in month_rows:
                year = int(row.year)
                month = int(row.month)
                month_start = datetime(year, month, 1)
                month_end = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
                expenses = db.session.query(func.coalesce(func.sum(FinanceTransaction.amount), 0)).filter(
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= month_start,
                    FinanceTransaction.transaction_date < month_end,
                    FinanceTransaction.branch_id == row.branch_id
                ).scalar()
                revenue = safe_number(row.revenue)
                cogs = safe_number(row.cogs)
                gross_profit = revenue - cogs
                expense_value = safe_number(expenses)
                AnalyticsService._upsert(MonthlyFinanceSummary, {
                    'year': year,
                    'month': month,
                    'branch_id': row.branch_id,
                }, {
                    'revenue': revenue,
                    'expenses': expense_value,
                    'gross_profit': gross_profit,
                    'net_profit': gross_profit - expense_value,
                    'transaction_count': safe_int(row.transaction_count),
                })

            product_sales = db.session.query(
                SaleItem.product_id,
                func.coalesce(func.sum(SaleItem.quantity), 0).label('quantity_sold'),
                func.coalesce(func.sum(SaleItem.subtotal), 0).label('revenue'),
                func.coalesce(func.sum(SaleItem.unit_cost * SaleItem.quantity), 0).label('cogs'),
                func.max(Sale.created_at).label('last_sale_date'),
            ).join(
                Sale, Sale.id == SaleItem.sale_id
            ).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).group_by(SaleItem.product_id).all()

            product_map = {row.product_id: row for row in product_sales}
            for product in Product.query.filter(Product.is_active == True).all():
                row = product_map.get(product.id)
                quantity = safe_int(row.quantity_sold) if row else 0
                revenue = safe_number(row.revenue) if row else 0
                cogs = safe_number(row.cogs) if row else 0
                last_sale = row.last_sale_date if row else None
                days_since_sale = (datetime.utcnow() - last_sale).days if last_sale else 999
                daily_burn = quantity / max(1, (end.date() - rolling_start).days + 1)
                if daily_burn >= 5:
                    velocity = 'fast'
                elif daily_burn >= 1:
                    velocity = 'moderate'
                else:
                    velocity = 'slow'
                suggested_days = int(product.stock_quantity / daily_burn) if daily_burn > 0 else None
                AnalyticsService._upsert(ProductPerformanceSummary, {
                    'product_id': product.id,
                    'period_start': rolling_start,
                    'period_type': 'rolling_30d',
                }, {
                    'quantity_sold': quantity,
                    'revenue': revenue,
                    'cogs': cogs,
                    'gross_profit': revenue - cogs,
                    'current_stock': product.stock_quantity,
                    'inventory_value': safe_number(product.cost) * safe_int(product.stock_quantity),
                    'days_since_last_sale': days_since_sale,
                    'daily_burn_rate': daily_burn,
                    'velocity_class': velocity,
                    'suggested_reorder_days': suggested_days,
                })

            category_rows = db.session.query(
                Product.category,
                func.coalesce(func.sum(SaleItem.quantity), 0).label('quantity_sold'),
                func.coalesce(func.sum(SaleItem.subtotal), 0).label('revenue'),
                func.coalesce(func.sum(SaleItem.unit_cost * SaleItem.quantity), 0).label('cogs'),
            ).join(
                SaleItem, SaleItem.product_id == Product.id
            ).join(
                Sale, Sale.id == SaleItem.sale_id
            ).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).group_by(Product.category).all()

            total_category_revenue = sum(safe_number(row.revenue) for row in category_rows)
            for row in category_rows:
                revenue = safe_number(row.revenue)
                cogs = safe_number(row.cogs)
                AnalyticsService._upsert(CategoryPerformanceSummary, {
                    'category': row.category,
                    'period_start': rolling_start,
                    'period_type': 'rolling_30d',
                }, {
                    'revenue': revenue,
                    'cogs': cogs,
                    'gross_profit': revenue - cogs,
                    'quantity_sold': safe_int(row.quantity_sold),
                    'contribution_percentage': (revenue / total_category_revenue * 100) if total_category_revenue else 0,
                })

            if commit:
                db.session.commit()

            return {
                'daily_sales_summary': len(daily_rows),
                'monthly_finance_summary': len(month_rows),
                'product_performance_summary': Product.query.filter(Product.is_active == True).count(),
                'category_performance_summary': len(category_rows),
                'refreshed_at': datetime.utcnow().isoformat()
            }, None

        except Exception as e:
            db.session.rollback()
            _log_analytics_exception("Aggregation refresh error", e)
            return None, str(e)

    @staticmethod
    def update_after_sale(sale_id):
        """Refresh affected summaries after a successful POS transaction commit."""
        sale = Sale.query.get(sale_id)
        if not sale:
            return None, "Sale not found"
        refresh_start = min(
            datetime.combine(sale.created_at.date(), datetime.min.time()),
            datetime.utcnow() - timedelta(days=30)
        )
        refresh_end = datetime.utcnow()
        return AnalyticsService.refresh_aggregations(refresh_start, refresh_end, commit=True)

    @staticmethod
    def get_forecast(date_range='30d', days=7):
        """Explainable sales, demand, and stock forecasts for the BI layer."""
        try:
            date_range = normalize_range(date_range)
            start, end = AnalyticsService._date_window(date_range)
            historical = db.session.query(
                func.date(Sale.created_at).label('date'),
                func.coalesce(func.sum(Sale.grand_total), 0).label('revenue'),
                func.count(Sale.id).label('orders'),
            ).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).group_by(func.date(Sale.created_at)).order_by(func.date(Sale.created_at)).all()

            revenue_values = [safe_number(row.revenue) for row in historical]
            order_values = [safe_int(row.orders) for row in historical]
            revenue_forecast = AnalyticsService._linear_forecast(revenue_values, days)
            order_forecast = AnalyticsService._linear_forecast(order_values, days)

            product_rows = []
            if AnalyticsService.summary_tables_available():
                product_rows = ProductPerformanceSummary.query.order_by(
                    ProductPerformanceSummary.daily_burn_rate.desc()
                ).limit(8).all()
            product_demand = []
            for row in product_rows:
                daily_burn = safe_number(row.daily_burn_rate)
                projected_units = round(daily_burn * days, 2)
                product_demand.append({
                    'product_id': row.product_id,
                    'product_name': row.product.name if row.product else None,
                    'category': row.product.category if row.product else None,
                    'daily_burn_rate': daily_burn,
                    'projected_units_7d': projected_units,
                    'current_stock': safe_int(row.current_stock),
                    'estimated_stockout_days': row.suggested_reorder_days,
                    'suggested_reorder_timing': 'now' if row.suggested_reorder_days is not None and row.suggested_reorder_days <= 7 else 'monitor',
                    'method': 'rolling_30d_consumption'
                })

            return {
                'method': 'moving_average_linear_regression_blend',
                'generated_at': datetime.utcnow().isoformat(),
                'horizon_days': days,
                'revenue_projection_7d': round(sum(revenue_forecast), 2),
                'order_projection_7d': round(sum(order_forecast), 2),
                'daily_revenue_forecast': [
                    {
                        'date': (datetime.utcnow().date() + timedelta(days=index + 1)).isoformat(),
                        'revenue': value,
                        'orders': round(order_forecast[index], 2)
                    }
                    for index, value in enumerate(revenue_forecast)
                ],
                'product_demand_prediction': product_demand,
                'procurement_trend': {
                    'suggested_reorder_count': len([p for p in product_demand if p['suggested_reorder_timing'] == 'now']),
                    'explanation': 'Products are flagged when estimated stockout is within the forecast horizon.'
                }
            }, None
        except Exception as e:
            _log_analytics_exception("Forecast analytics error", e)
            return None, str(e)

    @staticmethod
    def get_operational_insights(date_range='30d'):
        """Generate structured, explainable operational insight cards."""
        try:
            date_range = normalize_range(date_range)
            start, end = AnalyticsService._date_window(date_range)
            duration = end - start
            previous_start = start - duration
            previous_end = start

            current_revenue = safe_number(db.session.query(func.coalesce(func.sum(Sale.grand_total), 0)).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).scalar())
            previous_revenue = safe_number(db.session.query(func.coalesce(func.sum(Sale.grand_total), 0)).filter(
                Sale.created_at >= previous_start,
                Sale.created_at < previous_end,
                Sale.status == 'completed'
            ).scalar())

            current_gross_profit = safe_number(db.session.query(
                func.coalesce(func.sum(SaleItem.subtotal - (SaleItem.unit_cost * SaleItem.quantity)), 0)
            ).join(Sale, Sale.id == SaleItem.sale_id).filter(
                Sale.created_at >= start,
                Sale.created_at <= end,
                Sale.status == 'completed'
            ).scalar())
            previous_gross_profit = safe_number(db.session.query(
                func.coalesce(func.sum(SaleItem.subtotal - (SaleItem.unit_cost * SaleItem.quantity)), 0)
            ).join(Sale, Sale.id == SaleItem.sale_id).filter(
                Sale.created_at >= previous_start,
                Sale.created_at < previous_end,
                Sale.status == 'completed'
            ).scalar())

            insights = []
            profit_delta = AnalyticsService._pct_change(current_gross_profit, previous_gross_profit)
            if abs(profit_delta) >= 10:
                insights.append({
                    'type': 'profit_shift',
                    'severity': 'warning' if profit_delta < 0 else 'positive',
                    'title': f"Profit {'dropped' if profit_delta < 0 else 'increased'} {abs(profit_delta):.0f}%",
                    'message': f"Gross profit changed {profit_delta:.1f}% compared to the previous equivalent period.",
                    'metric': 'gross_profit',
                    'current_value': current_gross_profit,
                    'previous_value': previous_gross_profit,
                    'change_percentage': profit_delta,
                    'recommendation': 'Review category margins and high-cost inventory movements.' if profit_delta < 0 else 'Protect staffing and stock levels during this stronger demand period.'
                })

            revenue_delta = AnalyticsService._pct_change(current_revenue, previous_revenue)
            if abs(revenue_delta) >= 10:
                insights.append({
                    'type': 'revenue_shift',
                    'severity': 'info' if revenue_delta >= 0 else 'warning',
                    'title': f"Revenue {'increased' if revenue_delta >= 0 else 'declined'} {abs(revenue_delta):.0f}%",
                    'message': f"Sales revenue changed {revenue_delta:.1f}% over the selected range.",
                    'metric': 'revenue',
                    'current_value': current_revenue,
                    'previous_value': previous_revenue,
                    'change_percentage': revenue_delta,
                    'recommendation': 'Compare peak hours and cashier performance to isolate the driver.'
                })

            dead_stock, _ = AnalyticsService.get_dead_stock(30, 1)
            dead_stock_value = sum(safe_number(item.get('estimated_inventory_value')) for item in (dead_stock or []))
            if dead_stock_value > 0:
                insights.append({
                    'type': 'dead_stock_value',
                    'severity': 'warning',
                    'title': f"Dead stock value reached Rp {dead_stock_value:,.0f}".replace(',', '.'),
                    'message': f"{len(dead_stock or [])} active products have not sold in at least 30 days.",
                    'metric': 'dead_stock_value',
                    'current_value': dead_stock_value,
                    'previous_value': None,
                    'change_percentage': None,
                    'recommendation': 'Discount, bundle, or pause procurement for these products.'
                })

            fastest = None
            category = None
            if AnalyticsService.summary_tables_available():
                fastest = ProductPerformanceSummary.query.order_by(ProductPerformanceSummary.daily_burn_rate.desc()).first()
                category = CategoryPerformanceSummary.query.order_by(CategoryPerformanceSummary.contribution_percentage.desc()).first()
            if fastest and safe_number(fastest.daily_burn_rate) > 0:
                insights.append({
                    'type': 'stock_depletion',
                    'severity': 'critical' if fastest.suggested_reorder_days is not None and fastest.suggested_reorder_days <= 3 else 'info',
                    'title': f"{fastest.product.name if fastest.product else 'Product'} stock depletion accelerated",
                    'message': f"Average consumption is {safe_number(fastest.daily_burn_rate):.1f} units per day.",
                    'metric': 'daily_burn_rate',
                    'current_value': safe_number(fastest.daily_burn_rate),
                    'previous_value': None,
                    'change_percentage': None,
                    'recommendation': 'Review reorder timing before the next sales peak.'
                })

            if category:
                insights.append({
                    'type': 'category_contribution',
                    'severity': 'positive',
                    'title': f"{category.category} contributes {safe_number(category.contribution_percentage):.0f}% of revenue",
                    'message': f"{category.category} is the strongest category in the current rolling window.",
                    'metric': 'category_contribution_percentage',
                    'current_value': safe_number(category.contribution_percentage),
                    'previous_value': None,
                    'change_percentage': None,
                    'recommendation': 'Keep high-performing category items in stock during peak hours.'
                })

            return insights[:8], None
        except Exception as e:
            _log_analytics_exception("Operational insights error", e)
            return None, str(e)

    @staticmethod
    def get_business_intelligence(date_range='30d', start_date=None, end_date=None):
        """AI-ready enterprise analytics payload with normalized KPIs, insights, and forecasts."""
        try:
            date_range = normalize_range(date_range)
            start, end = AnalyticsService._date_window(date_range, start_date, end_date)
            has_summary_tables = AnalyticsService.summary_tables_available()
            if has_summary_tables:
                AnalyticsService.refresh_aggregations(start, end, commit=True)

            kpis, kpi_error = AnalyticsService.get_kpi_summary()
            if kpi_error:
                current_app.logger.warning("KPI summary degraded to empty-safe response: %s", kpi_error)
                kpis = empty_kpi_summary()

            forecast, forecast_error = AnalyticsService.get_forecast(date_range)
            if forecast_error:
                forecast = {}

            insights, insights_error = AnalyticsService.get_operational_insights(date_range)
            if insights_error:
                insights = []

            sales_per_cashier, _ = AnalyticsService.get_top_cashiers(start, end, 20)
            category_performance = []
            product_velocity = []
            daily_summary = []
            if has_summary_tables:
                category_performance = [
                    row.to_dict()
                    for row in CategoryPerformanceSummary.query.order_by(CategoryPerformanceSummary.revenue.desc()).all()
                ]
                product_velocity = [
                    row.to_dict()
                    for row in ProductPerformanceSummary.query.order_by(ProductPerformanceSummary.daily_burn_rate.desc()).limit(20).all()
                ]
                daily_summary = [
                    row.to_dict()
                    for row in DailySalesSummary.query.filter(
                        DailySalesSummary.summary_date >= start.date(),
                        DailySalesSummary.summary_date <= end.date()
                    ).order_by(DailySalesSummary.summary_date).all()
                ]

            return {
                'success': True,
                'generated_at': datetime.utcnow().isoformat(),
                'range': {
                    'key': date_range,
                    'start_date': start.isoformat(),
                    'end_date': end.isoformat()
                },
                'kpis': kpis,
                'insights': insights,
                'forecast': forecast,
                'summaries': {
                    'daily_sales': daily_summary,
                    'category_performance': category_performance,
                    'product_velocity': product_velocity,
                    'sales_per_cashier': sales_per_cashier or []
                },
                'ai_context': {
                    'schema_version': 'bi.v1',
                    'question_ready_topics': [
                        'profit_change',
                        'underperforming_products',
                        'reorder_timing',
                        'peak_hours',
                        'operational_anomalies'
                    ],
                    'notes': 'Forecasts use moving average and linear regression blend; no external AI APIs are used.'
                }
            }, None
        except Exception as e:
            _log_analytics_exception("Business intelligence payload error", e)
            start, end = AnalyticsService._date_window(date_range, start_date, end_date)
            fallback = empty_business_intelligence(date_range, start, end)
            fallback['degraded'] = True
            fallback['message'] = str(e)
            return fallback, None
    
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

            month_cogs = max(month_revenue - gross_profit, 0)
            
            # Net profit (gross profit - expenses)
            month_expenses_query = db.session.query(func.coalesce(func.sum(FinanceTransaction.amount), 0)).filter(
                FinanceTransaction.transaction_type == 'expense',
                FinanceTransaction.transaction_date >= month_start
            )
            month_expenses = safe_number(month_expenses_query.scalar())
            
            net_profit = gross_profit - month_expenses
            
            # Profit margins
            gross_profit_margin = (gross_profit / month_revenue * 100) if month_revenue > 0 else 0
            net_profit_margin = (net_profit / month_revenue * 100) if month_revenue > 0 else 0
            
            # Inventory value
            inventory_value = db.session.query(
                func.coalesce(func.sum(Product.cost * Product.stock_quantity), 0)
            ).filter(Product.is_active == True).scalar()
            inventory_value = safe_number(inventory_value)
            inventory_turnover_ratio = (month_cogs / inventory_value) if inventory_value > 0 else 0
            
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

            # Daily burn rate from inventory consumption
            days_elapsed = max(1, (today - month_start).days + 1)
            consumed_units = safe_number(db.session.query(
                func.coalesce(func.sum(func.abs(InventoryMovement.quantity)), 0)
            ).filter(
                InventoryMovement.created_at >= month_start,
                InventoryMovement.quantity < 0,
                InventoryMovement.movement_type.in_(['sale', 'transfer_out', 'adjustment'])
            ).scalar())
            daily_burn_rate = consumed_units / days_elapsed
            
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

            top_hours_query = db.session.query(
                extract('hour', Sale.created_at).label('hour'),
                func.count(Sale.id).label('transaction_count'),
                func.coalesce(func.sum(Sale.grand_total), 0).label('revenue')
            ).filter(
                Sale.created_at >= month_start
            ).group_by('hour').order_by(desc('transaction_count')).limit(5).all()

            category_revenue_query = db.session.query(
                Product.category,
                func.coalesce(func.sum(SaleItem.subtotal), 0).label('revenue')
            ).join(
                SaleItem, SaleItem.product_id == Product.id
            ).join(
                Sale, Sale.id == SaleItem.sale_id
            ).filter(
                Sale.created_at >= month_start
            ).group_by(Product.category).order_by(desc('revenue')).all()
            category_total = sum(safe_number(row.revenue) for row in category_revenue_query)

            sales_per_cashier, _ = AnalyticsService.get_top_cashiers(month_start, today_end, 10)
            fast_moving_products = []
            slow_moving_products = []
            if AnalyticsService.summary_tables_available():
                fast_moving_products = ProductPerformanceSummary.query.filter_by(
                    velocity_class='fast'
                ).order_by(ProductPerformanceSummary.daily_burn_rate.desc()).limit(10).all()
                slow_moving_products = ProductPerformanceSummary.query.filter_by(
                    velocity_class='slow'
                ).order_by(ProductPerformanceSummary.days_since_last_sale.desc()).limit(10).all()
            
            return {
                'revenue_today': safe_number(today_revenue),
                'revenue_this_month': safe_number(month_revenue),
                'gross_profit': safe_number(gross_profit),
                'net_profit': safe_number(net_profit),
                'cogs': safe_number(month_cogs),
                'gross_profit_margin_percentage': round(gross_profit_margin, 2),
                'net_profit_margin_percentage': round(net_profit_margin, 2),
                'profit_margin_percentage': round(net_profit_margin, 2),
                'inventory_value': safe_number(inventory_value),
                'inventory_turnover_ratio': round(inventory_turnover_ratio, 2),
                'average_order_value': safe_number(avg_order_value),
                'daily_burn_rate': round(daily_burn_rate, 2),
                'dead_stock_count': safe_int(dead_stock_count),
                'transaction_count_this_month': safe_int(transaction_count),
                'category_contribution': [
                    {
                        'category': row.category,
                        'revenue': safe_number(row.revenue),
                        'contribution_percentage': round((safe_number(row.revenue) / category_total * 100) if category_total else 0, 2)
                    }
                    for row in category_revenue_query
                ],
                'top_performing_hours': [
                    {
                        'hour': safe_int(row.hour),
                        'transaction_count': safe_int(row.transaction_count),
                        'revenue': safe_number(row.revenue)
                    }
                    for row in top_hours_query
                ],
                'sales_per_cashier': sales_per_cashier or [],
                'fast_moving_products': [row.to_dict() for row in fast_moving_products],
                'slow_moving_products': [row.to_dict() for row in slow_moving_products],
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
            return empty_kpi_summary(), str(e)
