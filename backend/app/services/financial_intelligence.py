"""
Financial Intelligence Service
Provides SKU-level profit margins, COGS analysis, and cashflow projections
"""

from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_
from app import db
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.models.finance import FinanceTransaction
from app.models.procurement_workflow import PurchaseOrder, PurchaseInvoice, PurchasePayment
from app.models.inventory_movement import InventoryMovement
from app.utils.api_errors import ApiError
import logging

# Safe optional imports
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

logger = logging.getLogger(__name__)

class FinancialIntelligenceService:
    """Advanced financial intelligence and analysis service"""
    
    @staticmethod
    def calculate_sku_profitability(branch_id, start_date=None, end_date=None):
        """
        Calculate SKU-level profitability analysis
        
        Returns:
            list: SKU profitability metrics with margins and performance
        """
        try:
            # Check dependencies
            if not HAS_NUMPY:
                raise ApiError(
                    "NumPy is not installed. Please install numpy>=2.1.0",
                    code="NUMPY_MISSING",
                    status_code=500
                )
            
            # Default to last 90 days if no dates provided
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=90)
            if not end_date:
                end_date = datetime.utcnow()
            
            # Get sales data by SKU
            sku_sales = db.session.query(
                Product.id.label('product_id'),
                Product.name,
                Product.sku,
                Product.category,
                Product.price,
                Product.cost,
                func.sum(SaleItem.quantity).label('total_sold'),
                func.sum(SaleItem.subtotal).label('total_revenue'),
                func.sum(SaleItem.quantity * SaleItem.unit_cost).label('total_cogs'),
                func.count(Sale.id).label('transaction_count'),
                func.avg(SaleItem.unit_price).label('avg_selling_price'),
                func.min(Sale.created_at).label('first_sale'),
                func.max(Sale.created_at).label('last_sale')
            ).join(
                SaleItem, Product.id == SaleItem.product_id
            ).join(
                Sale, and_(
                    Sale.id == SaleItem.sale_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).filter(
                Product.branch_id == branch_id,
                Product.is_active == True
            ).group_by(
                Product.id, Product.name, Product.sku, Product.category, Product.price, Product.cost
            ).all()
            
            sku_analysis = []
            for sku in sku_sales:
                # Calculate financial metrics
                total_revenue = float(sku.total_revenue or 0)
                total_cogs = float(sku.total_cogs or 0)
                gross_profit = total_revenue - total_cogs
                profit_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
                
                # Calculate additional metrics
                avg_transaction_value = total_revenue / sku.transaction_count if sku.transaction_count > 0 else 0
                units_per_transaction = sku.total_sold / sku.transaction_count if sku.transaction_count > 0 else 0
                
                # Inventory turnover
                current_stock = db.session.query(Product.stock_quantity).filter(
                    Product.id == sku.product_id
                ).scalar() or 0
                
                avg_daily_sales = sku.total_sold / ((end_date - start_date).days or 1)
                days_of_inventory = current_stock / avg_daily_sales if avg_daily_sales > 0 else 999
                
                # Profitability classification
                if profit_margin >= 30:
                    profitability_tier = 'high'
                elif profit_margin >= 15:
                    profitability_tier = 'medium'
                elif profit_margin >= 5:
                    profitability_tier = 'low'
                else:
                    profitability_tier = 'unprofitable'
                
                # Performance score (0-100)
                performance_score = 0
                if profit_margin > 0:
                    performance_score += min(40, profit_margin)  # Max 40 points for margin
                if sku.total_sold > 0:
                    performance_score += min(30, sku.total_sold / 10)  # Max 30 points for volume
                if avg_transaction_value > 0:
                    performance_score += min(20, avg_transaction_value / 1000)  # Max 20 points for ATV
                if days_of_inventory < 30:
                    performance_score += 10  # Bonus 10 points for good inventory management
                
                sku_analysis.append({
                    'product_id': sku.product_id,
                    'product_name': sku.name,
                    'sku': sku.sku,
                    'category': sku.category,
                    'unit_price': float(sku.price),
                    'unit_cost': float(sku.cost),
                    'total_sold': int(sku.total_sold),
                    'total_revenue': total_revenue,
                    'total_cogs': total_cogs,
                    'gross_profit': gross_profit,
                    'profit_margin': round(profit_margin, 2),
                    'transaction_count': sku.transaction_count,
                    'avg_selling_price': float(sku.avg_selling_price),
                    'avg_transaction_value': float(avg_transaction_value),
                    'units_per_transaction': float(units_per_transaction),
                    'current_stock': current_stock,
                    'avg_daily_sales': float(avg_daily_sales),
                    'days_of_inventory': round(days_of_inventory, 1),
                    'profitability_tier': profitability_tier,
                    'performance_score': round(min(100, performance_score), 1),
                    'first_sale': sku.first_sale.isoformat() if sku.first_sale else None,
                    'last_sale': sku.last_sale.isoformat() if sku.last_sale else None
                })
            
            # Sort by performance score
            sku_analysis.sort(key=lambda x: x['performance_score'], reverse=True)
            
            return sku_analysis
            
        except Exception as e:
            logger.error(f"SKU profitability analysis error: {str(e)}")
            return []
    
    @staticmethod
    def calculate_cogs_analysis(branch_id, start_date=None, end_date=None):
        """
        Calculate comprehensive COGS analysis
        
        Returns:
            dict: COGS breakdown and analysis
        """
        try:
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=90)
            if not end_date:
                end_date = datetime.utcnow()
            
            # Get COGS from sales
            sales_cogs = db.session.query(
                func.sum(SaleItem.quantity * SaleItem.unit_cost).label('sales_cogs'),
                func.count(SaleItem.id).label('transaction_items')
            ).join(Sale).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).first()
            
            # Get COGS from inventory movements (adjustments, waste, etc.)
            adjustment_cogs = db.session.query(
                func.sum(InventoryMovement.quantity * InventoryMovement.unit_cost).label('adjustment_cogs')
            ).filter(
                and_(
                    InventoryMovement.branch_id == branch_id,
                    InventoryMovement.created_at >= start_date,
                    InventoryMovement.created_at <= end_date,
                    InventoryMovement.movement_type.in_(['adjustment', 'waste', 'damage'])
                )
            ).scalar() or 0
            
            # Get procurement costs
            procurement_cogs = db.session.query(
                func.sum(PurchaseInvoice.total_amount).label('procurement_cogs')
            ).join(PurchaseOrder).filter(
                and_(
                    PurchaseOrder.branch_id == branch_id,
                    PurchaseInvoice.invoice_date >= start_date.date(),
                    PurchaseInvoice.invoice_date <= end_date.date(),
                    PurchaseInvoice.status.in_(['approved', 'paid'])
                )
            ).scalar() or 0
            
            # Calculate COGS by category
            cogs_by_category = db.session.query(
                Product.category,
                func.sum(SaleItem.quantity * SaleItem.unit_cost).label('category_cogs'),
                func.sum(SaleItem.subtotal).label('category_revenue')
            ).join(SaleItem).join(Sale).join(Product).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).group_by(Product.category).all()
            
            category_analysis = []
            for cat in cogs_by_category:
                category_cogs = float(cat.category_cogs or 0)
                category_revenue = float(cat.category_revenue or 0)
                category_margin = ((category_revenue - category_cogs) / category_revenue * 100) if category_revenue > 0 else 0
                
                category_analysis.append({
                    'category': cat.category,
                    'cogs': category_cogs,
                    'revenue': category_revenue,
                    'profit': category_revenue - category_cogs,
                    'margin_percentage': round(category_margin, 2)
                })
            
            # Sort by COGS amount
            category_analysis.sort(key=lambda x: x['cogs'], reverse=True)
            
            total_cogs = (float(sales_cogs.sales_cogs or 0) + adjustment_cogs + procurement_cogs)
            
            return {
                'total_cogs': total_cogs,
                'sales_cogs': float(sales_cogs.sales_cogs or 0),
                'adjustment_cogs': adjustment_cogs,
                'procurement_cogs': procurement_cogs,
                'cogs_by_category': category_analysis,
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days
                }
            }
            
        except Exception as e:
            logger.error(f"COGS analysis error: {str(e)}")
            return None
    
    @staticmethod
    def generate_cashflow_projection(branch_id, months_ahead=6):
        """
        Generate cashflow projection for upcoming months
        
        Returns:
            dict: Monthly cashflow projections with analysis
        """
        try:
            projections = []
            current_date = datetime.utcnow().date()
            
            # Get historical data for the last 3 months
            historical_start = current_date - timedelta(days=90)
            
            # Historical revenue trends
            historical_revenue = db.session.query(
                extract('year', Sale.created_at).label('year'),
                extract('month', Sale.created_at).label('month'),
                func.sum(Sale.grand_total).label('monthly_revenue')
            ).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= historical_start,
                    Sale.status == 'completed'
                )
            ).group_by(
                extract('year', Sale.created_at),
                extract('month', Sale.created_at)
            ).all()
            
            # Historical expenses
            historical_expenses = db.session.query(
                extract('year', FinanceTransaction.transaction_date).label('year'),
                extract('month', FinanceTransaction.transaction_date).label('month'),
                func.sum(FinanceTransaction.amount).label('monthly_expenses')
            ).filter(
                and_(
                    FinanceTransaction.branch_id == branch_id,
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= historical_start
                )
            ).group_by(
                extract('year', FinanceTransaction.transaction_date),
                extract('month', FinanceTransaction.transaction_date)
            ).all()
            
            # Calculate averages and trends
            avg_monthly_revenue = np.mean([float(r.monthly_revenue) for r in historical_revenue]) if historical_revenue else 0
            avg_monthly_expenses = np.mean([float(e.monthly_expenses) for e in historical_expenses]) if historical_expenses else 0
            
            # Simple trend calculation (last month vs average)
            if len(historical_revenue) >= 2:
                latest_revenue = float(historical_revenue[-1].monthly_revenue)
                revenue_trend = (latest_revenue - avg_monthly_revenue) / avg_monthly_revenue if avg_monthly_revenue > 0 else 0
            else:
                revenue_trend = 0.1  # Default 10% growth assumption
            
            # Generate projections for each month
            for i in range(1, months_ahead + 1):
                projection_date = current_date + timedelta(days=30 * i)
                year = projection_date.year
                month = projection_date.month
                
                # Apply trend with diminishing effect over time
                trend_factor = 1 + (revenue_trend * (1 - i * 0.1))  # Trend diminishes over time
                seasonal_factor = 1.0  # Could be enhanced with seasonal data
                
                # Projected revenue with some randomness
                projected_revenue = avg_monthly_revenue * trend_factor * seasonal_factor * np.random.uniform(0.9, 1.1)
                
                # Projected expenses (typically more stable)
                projected_expenses = avg_monthly_expenses * np.random.uniform(0.95, 1.05)
                
                # Add seasonality for restaurant business
                if month in [12, 1, 2]:  # Holiday season
                    projected_revenue *= 1.2
                elif month in [6, 7, 8]:  # Summer
                    projected_revenue *= 1.1
                
                # Calculate cashflow
                net_cashflow = projected_revenue - projected_expenses
                cashflow_status = 'positive' if net_cashflow > 0 else 'negative'
                
                # Get outstanding payables (invoices to pay)
                outstanding_payables = db.session.query(
                    func.sum(PurchaseInvoice.total_amount - PurchaseInvoice.paid_amount)
                ).join(PurchaseOrder).filter(
                    and_(
                        PurchaseOrder.branch_id == branch_id,
                        PurchaseInvoice.payment_status == 'unpaid',
                        PurchaseInvoice.due_date <= projection_date + timedelta(days=30)
                    )
                ).scalar() or 0
                
                # Get outstanding receivables (less common in restaurant but possible)
                outstanding_receivables = 0  # Could be enhanced for catering/deposits
                
                projections.append({
                    'month': month,
                    'year': year,
                    'projected_revenue': round(projected_revenue, 2),
                    'projected_expenses': round(projected_expenses, 2),
                    'net_cashflow': round(net_cashflow, 2),
                    'cashflow_status': cashflow_status,
                    'outstanding_payables': float(outstanding_payables),
                    'outstanding_receivables': outstanding_receivables,
                    'confidence_score': max(0.5, 0.9 - (i * 0.1))  # Confidence decreases over time
                })
            
            # Calculate summary statistics
            total_projected_revenue = sum(p['projected_revenue'] for p in projections)
            total_projected_expenses = sum(p['projected_expenses'] for p in projections)
            total_net_cashflow = sum(p['net_cashflow'] for p in projections)
            
            positive_months = len([p for p in projections if p['net_cashflow'] > 0])
            
            return {
                'projections': projections,
                'summary': {
                    'total_projected_revenue': round(total_projected_revenue, 2),
                    'total_projected_expenses': round(total_projected_expenses, 2),
                    'total_net_cashflow': round(total_net_cashflow, 2),
                    'average_monthly_cashflow': round(total_net_cashflow / months_ahead, 2),
                    'positive_months': positive_months,
                    'negative_months': months_ahead - positive_months,
                    'cashflow_trend': 'improving' if positive_months > months_ahead // 2 else 'declining'
                },
                'assumptions': {
                    'based_on_historical_days': 90,
                    'trend_factor_applied': True,
                    'seasonality_adjustment': True,
                    'confidence_decay': True
                },
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Cashflow projection error: {str(e)}")
            return None
    
    @staticmethod
    def analyze_expense_ratios(branch_id, start_date=None, end_date=None):
        """
        Analyze expense ratios and cost structure
        
        Returns:
            dict: Expense ratio analysis with benchmarks
        """
        try:
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=90)
            if not end_date:
                end_date = datetime.utcnow()
            
            # Get total revenue for the period
            total_revenue = db.session.query(func.sum(Sale.grand_total)).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).scalar() or 0
            
            if total_revenue == 0:
                return {'error': 'No revenue data for the period'}
            
            # Get expenses by category
            expenses_by_category = db.session.query(
                FinanceTransaction.category,
                func.sum(FinanceTransaction.amount).label('category_expense'),
                func.count(FinanceTransaction.id).label('transaction_count')
            ).filter(
                and_(
                    FinanceTransaction.branch_id == branch_id,
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.transaction_date >= start_date,
                    FinanceTransaction.transaction_date <= end_date
                )
            ).group_by(FinanceTransaction.category).all()
            
            expense_analysis = []
            total_expenses = 0
            
            for expense in expenses_by_category:
                category_amount = float(expense.category_expense or 0)
                expense_ratio = (category_amount / total_revenue) * 100
                
                # Industry benchmarks for restaurants
                benchmarks = {
                    'rent': 8,      # 8% of revenue
                    'labor': 30,    # 30% of revenue
                    'food_cost': 28, # 28% of revenue
                    'utilities': 5,  # 5% of revenue
                    'marketing': 3, # 3% of revenue
                    'other': 6      # 6% of revenue
                }
                
                benchmark = benchmarks.get(expense.category.lower(), 10)
                variance = expense_ratio - benchmark
                performance = 'optimal' if abs(variance) <= 2 else 'high' if variance > 2 else 'low'
                
                expense_analysis.append({
                    'category': expense.category,
                    'amount': category_amount,
                    'expense_ratio': round(expense_ratio, 2),
                    'benchmark': benchmark,
                    'variance': round(variance, 2),
                    'performance': performance,
                    'transaction_count': expense.transaction_count
                })
                
                total_expenses += category_amount
            
            # Sort by expense amount
            expense_analysis.sort(key=lambda x: x['amount'], reverse=True)
            
            # Calculate key metrics
            profit_margin = ((total_revenue - total_expenses) / total_revenue) * 100
            breakeven_ratio = (total_expenses / total_revenue) * 100
            
            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days
                },
                'revenue': float(total_revenue),
                'total_expenses': total_expenses,
                'net_profit': total_revenue - total_expenses,
                'profit_margin': round(profit_margin, 2),
                'breakeven_ratio': round(breakeven_ratio, 2),
                'expenses_by_category': expense_analysis,
                'key_insights': {
                    'highest_expense_category': expense_analysis[0]['category'] if expense_analysis else None,
                    'total_expense_ratio': round((total_expenses / total_revenue) * 100, 2),
                    'profitability_status': 'healthy' if profit_margin > 10 else 'concerning' if profit_margin > 0 else 'loss'
                }
            }
            
        except Exception as e:
            logger.error(f"Expense ratio analysis error: {str(e)}")
            return None
    
    @staticmethod
    def calculate_operating_costs(branch_id, start_date=None, end_date=None):
        """
        Calculate detailed operating costs analysis
        
        Returns:
            dict: Comprehensive operating costs breakdown
        """
        try:
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=90)
            if not end_date:
                end_date = datetime.utcnow()
            
            # Fixed costs (rent, utilities, insurance, etc.)
            fixed_costs = db.session.query(
                func.sum(FinanceTransaction.amount).label('total_fixed'),
                func.count(FinanceTransaction.id).label('transaction_count')
            ).filter(
                and_(
                    FinanceTransaction.branch_id == branch_id,
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.category.in_(['rent', 'insurance', 'software', 'licenses']),
                    FinanceTransaction.transaction_date >= start_date,
                    FinanceTransaction.transaction_date <= end_date
                )
            ).first()
            
            # Variable costs (labor, food cost, supplies)
            variable_costs = db.session.query(
                func.sum(FinanceTransaction.amount).label('total_variable'),
                func.count(FinanceTransaction.id).label('transaction_count')
            ).filter(
                and_(
                    FinanceTransaction.branch_id == branch_id,
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.category.in_(['labor', 'food_cost', 'supplies', 'utilities']),
                    FinanceTransaction.transaction_date >= start_date,
                    FinanceTransaction.transaction_date <= end_date
                )
            ).first()
            
            # COGS from sales
            cogs = db.session.query(
                func.sum(SaleItem.quantity * SaleItem.unit_cost).label('total_cogs')
            ).join(Sale).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).scalar() or 0
            
            # Get revenue for calculations
            total_revenue = db.session.query(func.sum(Sale.grand_total)).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).scalar() or 0
            
            # Calculate metrics
            total_fixed = float(fixed_costs.total_fixed or 0)
            total_variable = float(variable_costs.total_variable or 0)
            total_cogs_amount = float(cogs)
            
            total_operating_costs = total_fixed + total_variable + total_cogs_amount
            
            # Cost per cover (if we have transaction count)
            total_covers = db.session.query(func.count(Sale.id)).filter(
                and_(
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).scalar() or 1
            
            cost_per_cover = total_operating_costs / total_covers
            
            # Labor cost percentage
            labor_cost = db.session.query(func.sum(FinanceTransaction.amount)).filter(
                and_(
                    FinanceTransaction.branch_id == branch_id,
                    FinanceTransaction.transaction_type == 'expense',
                    FinanceTransaction.category == 'labor',
                    FinanceTransaction.transaction_date >= start_date,
                    FinanceTransaction.transaction_date <= end_date
                )
            ).scalar() or 0
            
            labor_cost_percentage = (labor_cost / total_revenue * 100) if total_revenue > 0 else 0
            
            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days
                },
                'cost_breakdown': {
                    'fixed_costs': {
                        'amount': total_fixed,
                        'percentage': round((total_fixed / total_operating_costs * 100), 2) if total_operating_costs > 0 else 0,
                        'transaction_count': fixed_costs.transaction_count or 0
                    },
                    'variable_costs': {
                        'amount': total_variable,
                        'percentage': round((total_variable / total_operating_costs * 100), 2) if total_operating_costs > 0 else 0,
                        'transaction_count': variable_costs.transaction_count or 0
                    },
                    'cogs': {
                        'amount': total_cogs_amount,
                        'percentage': round((total_cogs_amount / total_operating_costs * 100), 2) if total_operating_costs > 0 else 0
                    }
                },
                'total_operating_costs': total_operating_costs,
                'revenue': total_revenue,
                'cost_per_cover': round(cost_per_cover, 2),
                'labor_cost_percentage': round(labor_cost_percentage, 2),
                'operating_margin': round(((total_revenue - total_operating_costs) / total_revenue * 100), 2) if total_revenue > 0 else 0,
                'total_covers': total_covers
            }
            
        except Exception as e:
            logger.error(f"Operating costs analysis error: {str(e)}")
            return None
    
    @staticmethod
    def generate_financial_report(branch_id, start_date=None, end_date=None):
        """
        Generate comprehensive financial intelligence report
        
        Returns:
            dict: Complete financial analysis with all metrics
        """
        try:
            # Get all financial analyses
            sku_profitability = FinancialIntelligenceService.calculate_sku_profitability(branch_id, start_date, end_date)
            cogs_analysis = FinancialIntelligenceService.calculate_cogs_analysis(branch_id, start_date, end_date)
            cashflow_projection = FinancialIntelligenceService.generate_cashflow_projection(branch_id)
            expense_ratios = FinancialIntelligenceService.analyze_expense_ratios(branch_id, start_date, end_date)
            operating_costs = FinancialIntelligenceService.calculate_operating_costs(branch_id, start_date, end_date)
            
            # Calculate summary statistics
            total_products = len(sku_profitability) if sku_profitability else 0
            profitable_skus = len([sku for sku in sku_profitability if sku['profit_margin'] > 0]) if sku_profitability else 0
            
            # Top performers
            top_performers = sku_profitability[:5] if sku_profitability else []
            worst_performers = sku_profitability[-5:] if sku_profitability else []
            
            # Category performance
            category_performance = {}
            if sku_profitability:
                for sku in sku_profitability:
                    category = sku['category']
                    if category not in category_performance:
                        category_performance[category] = {
                            'total_revenue': 0,
                            'total_profit': 0,
                            'product_count': 0,
                            'avg_margin': 0
                        }
                    
                    category_performance[category]['total_revenue'] += sku['total_revenue']
                    category_performance[category]['total_profit'] += sku['gross_profit']
                    category_performance[category]['product_count'] += 1
                
                # Calculate averages
                for cat in category_performance:
                    if category_performance[cat]['product_count'] > 0:
                        category_performance[cat]['avg_margin'] = (
                            category_performance[cat]['total_profit'] / 
                            category_performance[cat]['total_revenue'] * 100
                        ) if category_performance[cat]['total_revenue'] > 0 else 0
            
            return {
                'summary': {
                    'total_products_analyzed': total_products,
                    'profitable_products': profitable_skus,
                    'profitability_rate': round((profitable_skus / total_products * 100), 2) if total_products > 0 else 0,
                    'period': {
                        'start_date': start_date.isoformat() if start_date else None,
                        'end_date': end_date.isoformat() if end_date else None
                    }
                },
                'sku_profitability': sku_profitability,
                'cogs_analysis': cogs_analysis,
                'cashflow_projection': cashflow_projection,
                'expense_ratios': expense_ratios,
                'operating_costs': operating_costs,
                'top_performers': top_performers,
                'worst_performers': worst_performers,
                'category_performance': category_performance,
                'recommendations': FinancialIntelligenceService._generate_financial_recommendations(
                    sku_profitability, expense_ratios, operating_costs
                ),
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Financial report generation error: {str(e)}")
            return None
    
    @staticmethod
    def _generate_financial_recommendations(sku_profitability, expense_ratios, operating_costs):
        """Generate actionable financial recommendations"""
        recommendations = []
        
        if not sku_profitability or not expense_ratios or not operating_costs:
            return recommendations
        
        # SKU-level recommendations
        unprofitable_skus = [sku for sku in sku_profitability if sku['profit_margin'] < 0]
        if len(unprofitable_skus) > 0:
            recommendations.append({
                'type': 'sku_optimization',
                'priority': 'high',
                'title': 'Review Unprofitable Products',
                'description': f'{len(unprofitable_skus)} products are operating at a loss',
                'action': 'Consider price adjustments, cost reduction, or discontinuation',
                'impact': 'Potential profit improvement of 5-15%'
            })
        
        # Expense ratio recommendations
        if expense_ratios.get('profit_margin', 0) < 10:
            recommendations.append({
                'type': 'expense_management',
                'priority': 'high',
                'title': 'Improve Profit Margins',
                'description': f'Current profit margin is {expense_ratios.get("profit_margin", 0):.1f}%',
                'action': 'Review expense categories and implement cost control measures',
                'impact': 'Target 15-20% profit margin for healthy operations'
            })
        
        # Operating cost recommendations
        if operating_costs.get('labor_cost_percentage', 0) > 35:
            recommendations.append({
                'type': 'labor_optimization',
                'priority': 'medium',
                'title': 'Optimize Labor Costs',
                'description': f'Labor costs are {operating_costs.get("labor_cost_percentage", 0):.1f}% of revenue',
                'action': 'Review staffing levels and implement efficiency measures',
                'impact': 'Target 25-30% labor cost ratio'
            })
        
        # Top performer recommendations
        if sku_profitability:
            top_performer = sku_profitability[0]
            if top_performer['profit_margin'] > 40:
                recommendations.append({
                    'type': 'growth_opportunity',
                    'priority': 'medium',
                    'title': 'Expand High-Margin Products',
                    'description': f'{top_performer["product_name"]} has {top_performer["profit_margin"]:.1f}% margin',
                    'action': 'Increase marketing and inventory for top performers',
                    'impact': 'Revenue growth with maintained profitability'
                })
        
        return recommendations
