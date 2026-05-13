"""
Smart Inventory Intelligence Service
Provides demand forecasting, reorder recommendations, and inventory optimization
"""

import numpy as np
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_
from app import db
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.models.inventory_movement import InventoryMovement
import logging

logger = logging.getLogger(__name__)

class InventoryIntelligenceService:
    """Advanced inventory intelligence and forecasting service"""
    
    @staticmethod
    def analyze_product_demand(product_id, branch_id, days_back=90):
        """
        Analyze historical demand patterns for a product
        
        Returns:
            dict: Demand analysis with trends, seasonality, and forecasts
        """
        try:
            # Get historical sales data
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days_back)
            
            # Daily sales data
            daily_sales = db.session.query(
                func.date(Sale.created_at).label('date'),
                func.sum(SaleItem.quantity).label('quantity'),
                func.count(Sale.id).label('transactions')
            ).join(SaleItem).join(Sale).filter(
                and_(
                    SaleItem.product_id == product_id,
                    Sale.branch_id == branch_id,
                    Sale.created_at >= start_date,
                    Sale.created_at <= end_date,
                    Sale.status == 'completed'
                )
            ).group_by(func.date(Sale.created_at)).order_by('date').all()
            
            if not daily_sales:
                return {
                    'trend': 'no_data',
                    'avg_daily_demand': 0,
                    'demand_volatility': 0,
                    'seasonality_factor': 1.0,
                    'forecast_7_days': 0,
                    'forecast_30_days': 0,
                    'confidence_score': 0
                }
            
            # Extract data for analysis
            dates = [row.date for row in daily_sales]
            quantities = [float(row.quantity) for row in daily_sales]
            
            # Calculate basic statistics
            avg_demand = np.mean(quantities)
            demand_volatility = np.std(quantities) / avg_demand if avg_demand > 0 else 0
            
            # Trend analysis (simple linear regression)
            if len(quantities) >= 7:
                x = np.arange(len(quantities))
                coeffs = np.polyfit(x, quantities, 1)
                trend_slope = coeffs[0]
                
                if trend_slope > 0.1:
                    trend = 'increasing'
                elif trend_slope < -0.1:
                    trend = 'decreasing'
                else:
                    trend = 'stable'
            else:
                trend = 'insufficient_data'
                trend_slope = 0
            
            # Seasonality detection (simplified - weekly pattern)
            if len(daily_sales) >= 28:  # At least 4 weeks
                weekly_pattern = {}
                for i, date in enumerate(dates):
                    day_of_week = date.weekday()
                    if day_of_week not in weekly_pattern:
                        weekly_pattern[day_of_week] = []
                    weekly_pattern[day_of_week].append(quantities[i])
                
                # Calculate average for each day of week
                weekly_avg = {day: np.mean(values) for day, values in weekly_pattern.items()}
                overall_avg = np.mean(list(weekly_avg.values()))
                
                # Seasonality factor (ratio of best day to worst day)
                if overall_avg > 0:
                    max_day = max(weekly_avg.values())
                    min_day = min(weekly_avg.values())
                    seasonality_factor = max_day / min_day if min_day > 0 else 1.0
                else:
                    seasonality_factor = 1.0
            else:
                seasonality_factor = 1.0
            
            # Demand forecasting
            forecast_7_days = max(0, avg_demand * (1 + trend_slope * 7))
            forecast_30_days = max(0, avg_demand * (1 + trend_slope * 30))
            
            # Apply seasonality adjustment
            if seasonality_factor > 1.2:
                forecast_7_days *= 1.1
                forecast_30_days *= 1.1
            elif seasonality_factor < 0.8:
                forecast_7_days *= 0.9
                forecast_30_days *= 0.9
            
            # Confidence score based on data quality
            data_points = len(daily_sales)
            if data_points >= 60:
                confidence_score = 0.9
            elif data_points >= 30:
                confidence_score = 0.7
            elif data_points >= 14:
                confidence_score = 0.5
            else:
                confidence_score = 0.3
            
            # Adjust confidence based on volatility
            if demand_volatility > 0.5:
                confidence_score *= 0.8
            elif demand_volatility > 0.3:
                confidence_score *= 0.9
            
            return {
                'trend': trend,
                'trend_slope': float(trend_slope),
                'avg_daily_demand': float(avg_demand),
                'demand_volatility': float(demand_volatility),
                'seasonality_factor': float(seasonality_factor),
                'forecast_7_days': float(forecast_7_days),
                'forecast_30_days': float(forecast_30_days),
                'confidence_score': float(confidence_score),
                'data_points': data_points
            }
            
        except Exception as e:
            logger.error(f"Demand analysis error for product {product_id}: {str(e)}")
            return None
    
    @staticmethod
    def calculate_reorder_recommendation(product_id, branch_id):
        """
        Calculate optimal reorder point and quantity for a product
        
        Returns:
            dict: Reorder recommendations with safety stock calculations
        """
        try:
            product = Product.query.filter_by(
                id=product_id,
                branch_id=branch_id
            ).first()
            
            if not product:
                return None
            
            # Get demand analysis
            demand_analysis = InventoryIntelligenceService.analyze_product_demand(
                product_id, branch_id
            )
            
            if not demand_analysis or demand_analysis['avg_daily_demand'] == 0:
                return {
                    'should_reorder': False,
                    'reorder_point': product.reorder_point,
                    'reorder_quantity': product.reorder_quantity,
                    'safety_stock': 0,
                    'reason': 'No demand data available'
                }
            
            avg_daily_demand = demand_analysis['avg_daily_demand']
            demand_volatility = demand_analysis['demand_volatility']
            confidence_score = demand_analysis['confidence_score']
            
            # Lead time estimation (days) - could be supplier-specific
            lead_time_days = 7  # Default 7 days lead time
            
            # Calculate safety stock based on demand variability and lead time
            # Safety Stock = Z * σ * √LT
            # where Z is service level (1.65 for 95% service), σ is demand std dev, LT is lead time
            service_level_z = 1.65  # 95% service level
            daily_std_dev = avg_daily_demand * demand_volatility
            safety_stock = service_level_z * daily_std_dev * (lead_time_days ** 0.5)
            
            # Calculate reorder point
            # ROP = (Average Daily Demand × Lead Time) + Safety Stock
            reorder_point = (avg_daily_demand * lead_time_days) + safety_stock
            
            # Calculate economic order quantity (EOQ)
            # EOQ = √(2 × D × S / H)
            # where D = annual demand, S = ordering cost, H = holding cost per unit per year
            annual_demand = avg_daily_demand * 365
            ordering_cost = 5000  # Fixed ordering cost (could be supplier-specific)
            holding_cost_rate = 0.25  # 25% of unit cost per year
            holding_cost_per_unit = float(product.cost) * holding_cost_rate
            
            if holding_cost_per_unit > 0:
                eoq = (2 * annual_demand * ordering_cost / holding_cost_per_unit) ** 0.5
            else:
                eoq = product.reorder_quantity or 50
            
            # Apply confidence-based adjustments
            if confidence_score < 0.5:
                safety_stock *= 1.5  # Increase safety stock for low confidence
                eoq *= 0.8  # Reduce order quantity for uncertainty
            
            # Round to reasonable values
            safety_stock = max(1, round(safety_stock))
            reorder_point = max(1, round(reorder_point))
            eoq = max(1, round(eoq))
            
            # Determine if should reorder now
            should_reorder = product.stock_quantity <= reorder_point
            
            # Calculate urgency
            if product.stock_quantity == 0:
                urgency = 'critical'
            elif product.stock_quantity <= safety_stock:
                urgency = 'high'
            elif product.stock_quantity <= reorder_point:
                urgency = 'medium'
            else:
                urgency = 'low'
            
            return {
                'should_reorder': should_reorder,
                'reorder_point': reorder_point,
                'reorder_quantity': int(eoq),
                'safety_stock': int(safety_stock),
                'urgency': urgency,
                'current_stock': product.stock_quantity,
                'days_of_stock': product.stock_quantity / avg_daily_demand if avg_daily_demand > 0 else 999,
                'lead_time_days': lead_time_days,
                'confidence_score': confidence_score,
                'avg_daily_demand': avg_daily_demand,
                'demand_volatility': demand_volatility
            }
            
        except Exception as e:
            logger.error(f"Reorder calculation error for product {product_id}: {str(e)}")
            return None
    
    @staticmethod
    def detect_dead_stock(branch_id, days_threshold=30, min_stock=1):
        """
        Detect dead stock products that haven't sold recently
        
        Returns:
            list: Dead stock products with recommendations
        """
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days_threshold)
            
            # Find products with no sales in the threshold period
            dead_stock_query = db.session.query(Product).filter(
                and_(
                    Product.branch_id == branch_id,
                    Product.is_active == True,
                    Product.stock_quantity >= min_stock
                )
            ).outerjoin(
                SaleItem, Product.id == SaleItem.product_id
            ).outerjoin(
                Sale, and_(
                    Sale.id == SaleItem.sale_id,
                    Sale.created_at >= start_date,
                    Sale.status == 'completed'
                )
            ).group_by(Product.id).having(func.count(Sale.id) == 0).all()
            
            dead_stock_products = []
            for product in dead_stock_query:
                # Calculate inventory value
                inventory_value = product.stock_quantity * float(product.cost)
                
                # Get last sale date (if any)
                last_sale = db.session.query(func.max(Sale.created_at)).join(SaleItem).filter(
                    and_(
                        SaleItem.product_id == product.id,
                        Sale.status == 'completed'
                    )
                ).scalar()
                
                days_since_last_sale = None
                if last_sale:
                    days_since_last_sale = (end_date - last_sale).days
                else:
                    days_since_last_sale = 999  # Never sold
                
                # Categorize dead stock severity
                if days_since_last_sale >= 90:
                    severity = 'critical'
                    action = 'Consider discontinuing or heavy discount'
                elif days_since_last_sale >= 60:
                    severity = 'high'
                    action = 'Promotional pricing needed'
                elif days_since_last_sale >= 30:
                    severity = 'medium'
                    action = 'Monitor and consider promotion'
                else:
                    severity = 'low'
                    action = 'Normal monitoring'
                
                dead_stock_products.append({
                    'product_id': product.id,
                    'product_name': product.name,
                    'sku': product.sku,
                    'category': product.category,
                    'stock_quantity': product.stock_quantity,
                    'unit_cost': float(product.cost),
                    'inventory_value': float(inventory_value),
                    'days_since_last_sale': days_since_last_sale,
                    'last_sale_date': last_sale.isoformat() if last_sale else None,
                    'severity': severity,
                    'recommended_action': action,
                    'potential_discount': min(0.5, days_since_last_sale / 180)  # Up to 50% discount
                })
            
            # Sort by days since last sale (descending)
            dead_stock_products.sort(key=lambda x: x['days_since_last_sale'], reverse=True)
            
            return dead_stock_products
            
        except Exception as e:
            logger.error(f"Dead stock detection error: {str(e)}")
            return []
    
    @staticmethod
    def identify_fast_moving_products(branch_id, days_back=30):
        """
        Identify fast-moving products for optimization
        
        Returns:
            list: Fast-moving products with performance metrics
        """
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days_back)
            
            # Get products with high sales volume
            fast_moving_query = db.session.query(
                Product,
                func.sum(SaleItem.quantity).label('total_sold'),
                func.sum(SaleItem.subtotal).label('total_revenue'),
                func.count(Sale.id).label('transaction_count'),
                func.avg(SaleItem.unit_price).label('avg_price')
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
                and_(
                    Product.branch_id == branch_id,
                    Product.is_active == True
                )
            ).group_by(Product.id).having(
                func.sum(SaleItem.quantity) >= 10  # At least 10 units sold
            ).order_by(func.sum(SaleItem.quantity).desc()).all()
            
            fast_moving_products = []
            for product, total_sold, total_revenue, transaction_count, avg_price in fast_moving_query:
                # Calculate performance metrics
                avg_daily_sales = total_sold / days_back
                turnover_rate = total_sold / max(product.stock_quantity, 1)
                profit_margin = ((avg_price or 0) - float(product.cost)) / (avg_price or 1) * 100
                
                # Categorize performance
                if turnover_rate > 4 and profit_margin > 20:
                    performance = 'excellent'
                elif turnover_rate > 2 and profit_margin > 15:
                    performance = 'good'
                elif turnover_rate > 1:
                    performance = 'average'
                else:
                    performance = 'below_average'
                
                fast_moving_products.append({
                    'product_id': product.id,
                    'product_name': product.name,
                    'sku': product.sku,
                    'category': product.category,
                    'total_sold': int(total_sold),
                    'total_revenue': float(total_revenue),
                    'transaction_count': int(transaction_count),
                    'avg_daily_sales': float(avg_daily_sales),
                    'turnover_rate': float(turnover_rate),
                    'profit_margin': float(profit_margin),
                    'current_stock': product.stock_quantity,
                    'performance': performance,
                    'days_of_stock': product.stock_quantity / avg_daily_sales if avg_daily_sales > 0 else 999
                })
            
            return fast_moving_products
            
        except Exception as e:
            logger.error(f"Fast moving products analysis error: {str(e)}")
            return []
    
    @staticmethod
    def generate_inventory_report(branch_id):
        """
        Generate comprehensive inventory intelligence report
        
        Returns:
            dict: Complete inventory analysis report
        """
        try:
            # Get all active products for the branch
            products = Product.query.filter_by(
                branch_id=branch_id,
                is_active=True
            ).all()
            
            # Analyze each product
            product_analysis = []
            reorder_recommendations = []
            low_stock_products = []
            
            for product in products:
                # Get demand analysis
                demand_analysis = InventoryIntelligenceService.analyze_product_demand(
                    product.id, branch_id
                )
                
                # Get reorder recommendation
                reorder_rec = InventoryIntelligenceService.calculate_reorder_recommendation(
                    product.id, branch_id
                )
                
                if demand_analysis and reorder_rec:
                    analysis = {
                        'product_id': product.id,
                        'product_name': product.name,
                        'sku': product.sku,
                        'category': product.category,
                        'current_stock': product.stock_quantity,
                        'demand_analysis': demand_analysis,
                        'reorder_recommendation': reorder_rec
                    }
                    
                    product_analysis.append(analysis)
                    
                    if reorder_rec['should_reorder']:
                        reorder_recommendations.append(analysis)
                    
                    if product.stock_quantity <= product.min_stock_level:
                        low_stock_products.append(analysis)
            
            # Get dead stock and fast moving products
            dead_stock = InventoryIntelligenceService.detect_dead_stock(branch_id)
            fast_moving = InventoryIntelligenceService.identify_fast_moving_products(branch_id)
            
            # Calculate summary statistics
            total_products = len(products)
            total_inventory_value = sum(p.stock_quantity * float(p.cost) for p in products)
            low_stock_count = len(low_stock_products)
            dead_stock_count = len(dead_stock)
            fast_moving_count = len(fast_moving)
            
            return {
                'summary': {
                    'total_products': total_products,
                    'total_inventory_value': float(total_inventory_value),
                    'low_stock_products': low_stock_count,
                    'dead_stock_products': dead_stock_count,
                    'fast_moving_products': fast_moving_count,
                    'reorder_recommendations': len(reorder_recommendations)
                },
                'product_analysis': product_analysis,
                'reorder_recommendations': reorder_recommendations,
                'low_stock_products': low_stock_products,
                'dead_stock_products': dead_stock,
                'fast_moving_products': fast_moving,
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Inventory report generation error: {str(e)}")
            return None
    
    @staticmethod
    def update_product_intelligence(branch_id=None):
        """
        Update intelligence fields for all products in a branch
        This should be run periodically (e.g., daily)
        """
        try:
            if branch_id:
                products = Product.query.filter_by(branch_id=branch_id, is_active=True).all()
            else:
                products = Product.query.filter_by(is_active=True).all()
            
            updated_count = 0
            for product in products:
                # Update inventory intelligence fields
                product.update_inventory_intelligence()
                updated_count += 1
            
            db.session.commit()
            logger.info(f"Updated intelligence for {updated_count} products")
            
            return updated_count
            
        except Exception as e:
            logger.error(f"Product intelligence update error: {str(e)}")
            db.session.rollback()
            return 0
