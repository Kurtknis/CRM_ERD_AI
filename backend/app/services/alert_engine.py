"""
Alert and Notification Engine
System-generated alerts for inventory, sales, security, and operational monitoring
"""

from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_
from app import db
from app.models.product import Product
from app.models.sale import Sale
from app.models.inventory_movement import InventoryMovement
from app.models import PurchaseRequest, PurchaseOrder, PurchaseInvoice
from app.models.user import User
from app.models.employee import Employee
from app import socketio_service
import logging

logger = logging.getLogger(__name__)

class AlertEngine:
    """Comprehensive alert and notification system"""
    
    # Alert types and severity levels
    ALERT_TYPES = {
        'low_stock': {'severity': 'warning', 'category': 'inventory'},
        'out_of_stock': {'severity': 'critical', 'category': 'inventory'},
        'dead_stock': {'severity': 'info', 'category': 'inventory'},
        'unusual_sales_spike': {'severity': 'warning', 'category': 'sales'},
        'negative_profit_margin': {'severity': 'critical', 'category': 'financial'},
        'procurement_overdue': {'severity': 'warning', 'category': 'procurement'},
        'failed_login': {'severity': 'warning', 'category': 'security'},
        'inactive_product': {'severity': 'info', 'category': 'inventory'},
        'high_expense_ratio': {'severity': 'warning', 'category': 'financial'},
        'stock_transfer_delay': {'severity': 'warning', 'category': 'operations'},
        'payment_overdue': {'severity': 'critical', 'category': 'financial'}
    }
    
    @staticmethod
    def generate_inventory_alerts(branch_id):
        """Generate inventory-related alerts"""
        alerts = []
        
        try:
            # Low stock alerts
            low_stock_products = Product.query.filter(
                and_(
                    Product.branch_id == branch_id,
                    Product.is_active == True,
                    Product.stock_quantity <= Product.min_stock_level,
                    Product.stock_quantity > 0
                )
            ).all()
            
            for product in low_stock_products:
                severity = 'critical' if product.stock_quantity <= (product.min_stock_level * 0.5) else 'warning'
                
                alerts.append({
                    'type': 'low_stock',
                    'severity': severity,
                    'title': f'Low Stock: {product.name}',
                    'message': f'Product {product.name} has only {product.stock_quantity} units remaining (minimum: {product.min_stock_level})',
                    'branch_id': branch_id,
                    'product_id': product.id,
                    'data': {
                        'product_name': product.name,
                        'sku': product.sku,
                        'current_stock': product.stock_quantity,
                        'min_stock': product.min_stock_level,
                        'reorder_point': product.reorder_point
                    },
                    'action_required': True,
                    'action_url': f'/inventory/product/{product.id}',
                    'created_at': datetime.utcnow()
                })
            
            # Out of stock alerts
            out_of_stock_products = Product.query.filter(
                and_(
                    Product.branch_id == branch_id,
                    Product.is_active == True,
                    Product.stock_quantity == 0
                )
            ).all()
            
            for product in out_of_stock_products:
                alerts.append({
                    'type': 'out_of_stock',
                    'severity': 'critical',
                    'title': f'Out of Stock: {product.name}',
                    'message': f'Product {product.name} is completely out of stock',
                    'branch_id': branch_id,
                    'product_id': product.id,
                    'data': {
                        'product_name': product.name,
                        'sku': product.sku,
                        'last_sale_date': product.last_sale_date.isoformat() if product.last_sale_date else None
                    },
                    'action_required': True,
                    'action_url': f'/inventory/product/{product.id}',
                    'created_at': datetime.utcnow()
                })
            
            # Dead stock alerts
            dead_stock_products = Product.query.filter(
                and_(
                    Product.branch_id == branch_id,
                    Product.is_active == True,
                    Product.days_since_last_sale >= 30,
                    Product.stock_quantity > 0
                )
            ).all()
            
            for product in dead_stock_products:
                severity = 'critical' if product.days_since_last_sale >= 90 else 'info'
                
                alerts.append({
                    'type': 'dead_stock',
                    'severity': severity,
                    'title': f'Dead Stock: {product.name}',
                    'message': f'Product {product.name} hasn\'t sold in {product.days_since_last_sale} days',
                    'branch_id': branch_id,
                    'product_id': product.id,
                    'data': {
                        'product_name': product.name,
                        'sku': product.sku,
                        'days_since_last_sale': product.days_since_last_sale,
                        'stock_quantity': product.stock_quantity,
                        'inventory_value': float(product.stock_quantity * product.cost)
                    },
                    'action_required': severity == 'critical',
                    'action_url': f'/inventory/product/{product.id}',
                    'created_at': datetime.utcnow()
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Inventory alert generation error: {str(e)}")
            return []
    
    @staticmethod
    def generate_sales_alerts(branch_id):
        """Generate sales-related alerts"""
        alerts = []
        
        try:
            # Unusual sales spike detection
            today = datetime.utcnow().date()
            yesterday = today - timedelta(days=1)
            
            # Get today's sales
            today_sales = db.session.query(func.sum(Sale.grand_total)).filter(
                and_(
                    Sale.branch_id == branch_id,
                    func.date(Sale.created_at) == today,
                    Sale.status == 'completed'
                )
            ).scalar() or 0
            
            # Get average daily sales for the past week
            week_ago = today - timedelta(days=7)
            avg_daily_sales = db.session.query(
                func.avg(func.sum(Sale.grand_total))
            ).filter(
                and_(
                    Sale.branch_id == branch_id,
                    func.date(Sale.created_at) >= week_ago,
                    func.date(Sale.created_at) < today,
                    Sale.status == 'completed'
                )
            ).group_by(func.date(Sale.created_at)).scalar() or 0
            
            # Check for unusual spike (more than 3x average)
            if avg_daily_sales > 0 and today_sales > (avg_daily_sales * 3):
                alerts.append({
                    'type': 'unusual_sales_spike',
                    'severity': 'warning',
                    'title': 'Unusual Sales Spike Detected',
                    'message': f'Today\'s sales ({today_sales:.0f}) are significantly higher than average ({avg_daily_sales:.0f})',
                    'branch_id': branch_id,
                    'data': {
                        'today_sales': float(today_sales),
                        'avg_daily_sales': float(avg_daily_sales),
                        'spike_ratio': today_sales / avg_daily_sales
                    },
                    'action_required': False,
                    'action_url': '/analytics',
                    'created_at': datetime.utcnow()
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Sales alert generation error: {str(e)}")
            return []
    
    @staticmethod
    def generate_financial_alerts(branch_id):
        """Generate financial-related alerts"""
        alerts = []
        
        try:
            # Negative profit margin alerts
            from app.services.financial_intelligence import FinancialIntelligenceService
            
            sku_profitability = FinancialIntelligenceService.calculate_sku_profitability(branch_id)
            
            unprofitable_products = [sku for sku in sku_profitability if sku['profit_margin'] < 0]
            
            if unprofitable_products:
                alerts.append({
                    'type': 'negative_profit_margin',
                    'severity': 'critical',
                    'title': f'{len(unprofitable_products)} Products Operating at Loss',
                    'message': f'{len(unprofitable_products)} products have negative profit margins',
                    'branch_id': branch_id,
                    'data': {
                        'unprofitable_products': unprofitable_products[:5],  # Top 5 worst performers
                        'total_loss': sum(sku['gross_profit'] for sku in unprofitable_products)
                    },
                    'action_required': True,
                    'action_url': '/financial-intelligence/sku-profitability',
                    'created_at': datetime.utcnow()
                })
            
            # High expense ratio alerts
            from app.services.financial_intelligence import FinancialIntelligenceService
            
            expense_ratios = FinancialIntelligenceService.analyze_expense_ratios(branch_id)
            
            if expense_ratios and expense_ratios.get('profit_margin', 0) < 5:
                alerts.append({
                    'type': 'high_expense_ratio',
                    'severity': 'warning',
                    'title': 'Low Profit Margin Detected',
                    'message': f'Current profit margin is {expense_ratios.get("profit_margin", 0):.1f}%',
                    'branch_id': branch_id,
                    'data': {
                        'profit_margin': expense_ratios.get('profit_margin', 0),
                        'total_expenses': expense_ratios.get('total_expenses', 0),
                        'revenue': expense_ratios.get('revenue', 0)
                    },
                    'action_required': True,
                    'action_url': '/financial-intelligence/expense-ratios',
                    'created_at': datetime.utcnow()
                })
            
            # Payment overdue alerts
            overdue_invoices = db.session.query(
                PurchaseInvoice.id,
                PurchaseInvoice.invoice_number,
                PurchaseInvoice.total_amount,
                PurchaseInvoice.due_date,
                PurchaseOrder.po_number
            ).join(PurchaseOrder).filter(
                and_(
                    PurchaseOrder.branch_id == branch_id,
                    PurchaseInvoice.payment_status == 'unpaid',
                    PurchaseInvoice.due_date < datetime.utcnow().date()
                )
            ).all()
            
            if overdue_invoices:
                total_overdue = sum(invoice.total_amount for invoice in overdue_invoices)
                
                alerts.append({
                    'type': 'payment_overdue',
                    'severity': 'critical',
                    'title': f'{len(overdue_invoices)} Overdue Payments',
                    'message': f'Total overdue amount: {total_overdue:.0f}',
                    'branch_id': branch_id,
                    'data': {
                        'overdue_count': len(overdue_invoices),
                        'total_overdue': float(total_overdue),
                        'overdue_invoices': [
                            {
                                'invoice_number': invoice.invoice_number,
                                'po_number': invoice.po_number,
                                'amount': float(invoice.total_amount),
                                'due_date': invoice.due_date.isoformat()
                            }
                            for invoice in overdue_invoices[:5]
                        ]
                    },
                    'action_required': True,
                    'action_url': '/procurement/invoices',
                    'created_at': datetime.utcnow()
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Financial alert generation error: {str(e)}")
            return []
    
    @staticmethod
    def generate_procurement_alerts(branch_id):
        """Generate procurement-related alerts"""
        alerts = []
        
        try:
            # Overdue procurement requests
            three_days_ago = datetime.utcnow() - timedelta(days=3)
            
            overdue_requests = db.session.query(
                PurchaseRequest.id,
                PurchaseRequest.pr_number,
                PurchaseRequest.title,
                PurchaseRequest.request_date,
                PurchaseRequest.needed_by_date
            ).filter(
                and_(
                    PurchaseRequest.branch_id == branch_id,
                    PurchaseRequest.status == 'submitted',
                    PurchaseRequest.request_date < three_days_ago
                )
            ).all()
            
            if overdue_requests:
                alerts.append({
                    'type': 'procurement_overdue',
                    'severity': 'warning',
                    'title': f'{len(overdue_requests)} Procurement Requests Overdue',
                    'message': f'{len(overdue_requests)} requests pending approval for over 3 days',
                    'branch_id': branch_id,
                    'data': {
                        'overdue_count': len(overdue_requests),
                        'requests': [
                            {
                                'pr_number': request.pr_number,
                                'title': request.title,
                                'request_date': request.request_date.isoformat(),
                                'needed_by_date': request.needed_by_date.isoformat() if request.needed_by_date else None
                            }
                            for request in overdue_requests[:5]
                        ]
                    },
                    'action_required': True,
                    'action_url': '/procurement/requests',
                    'created_at': datetime.utcnow()
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Procurement alert generation error: {str(e)}")
            return []
    
    @staticmethod
    def generate_security_alerts(branch_id=None):
        """Generate security-related alerts"""
        alerts = []
        
        try:
            # Failed login alerts (last hour)
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)
            
            # This would require audit log data - placeholder implementation
            # In a real implementation, you'd query failed login attempts from audit logs
            
            return alerts
            
        except Exception as e:
            logger.error(f"Security alert generation error: {str(e)}")
            return []
    
    @staticmethod
    def generate_all_alerts(branch_id=None):
        """Generate all types of alerts for a branch or all branches"""
        all_alerts = []
        
        try:
            if branch_id:
                # Generate alerts for specific branch
                all_alerts.extend(AlertEngine.generate_inventory_alerts(branch_id))
                all_alerts.extend(AlertEngine.generate_sales_alerts(branch_id))
                all_alerts.extend(AlertEngine.generate_financial_alerts(branch_id))
                all_alerts.extend(AlertEngine.generate_procurement_alerts(branch_id))
                all_alerts.extend(AlertEngine.generate_security_alerts(branch_id))
            else:
                # Generate alerts for all branches
                from app.models.branch import Branch
                branches = Branch.query.filter_by(is_active=True).all()
                
                for branch in branches:
                    branch_alerts = AlertEngine.generate_all_alerts(branch.id)
                    all_alerts.extend(branch_alerts)
            
            # Sort by severity and creation time
            severity_order = {'critical': 1, 'warning': 2, 'info': 3}
            all_alerts.sort(key=lambda x: (severity_order.get(x['severity'], 4), x['created_at']), reverse=True)
            
            return all_alerts
            
        except Exception as e:
            logger.error(f"Alert generation error: {str(e)}")
            return []
    
    @staticmethod
    def send_alert_notification(alert, user_ids=None, branch_ids=None):
        """Send alert notification via SocketIO"""
        try:
            if not socketio_service:
                return
            
            notification_data = {
                'id': f"alert_{datetime.utcnow().timestamp()}",
                'type': alert['type'],
                'severity': alert['severity'],
                'title': alert['title'],
                'message': alert['message'],
                'data': alert.get('data', {}),
                'action_required': alert.get('action_required', False),
                'action_url': alert.get('action_url'),
                'created_at': alert['created_at'].isoformat()
            }
            
            # Send to specific users
            if user_ids:
                socketio_service.emit_notification(notification_data, user_ids=user_ids)
            
            # Send to branch rooms
            if branch_ids:
                socketio_service.emit_notification(notification_data, branch_ids=branch_ids)
            
            # Send to all if no specific targets
            if not user_ids and not branch_ids and alert.get('branch_id'):
                socketio_service.emit_notification(notification_data, branch_ids=[alert['branch_id']])
            
            logger.info(f"Alert notification sent: {alert['title']}")
            
        except Exception as e:
            logger.error(f"Alert notification error: {str(e)}")
    
    @staticmethod
    def process_and_send_alerts(branch_id=None):
        """Generate alerts and send notifications"""
        try:
            alerts = AlertEngine.generate_all_alerts(branch_id)
            
            # Send critical and warning alerts immediately
            for alert in alerts:
                if alert['severity'] in ['critical', 'warning']:
                    AlertEngine.send_alert_notification(alert, branch_ids=[alert['branch_id']])
            
            return alerts
            
        except Exception as e:
            logger.error(f"Alert processing error: {str(e)}")
            return []
    
    @staticmethod
    def get_active_alerts(branch_id=None, severity=None, limit=50):
        """Get active alerts (would require persistent storage in production)"""
        try:
            alerts = AlertEngine.generate_all_alerts(branch_id)
            
            # Filter by severity if specified
            if severity:
                alerts = [alert for alert in alerts if alert['severity'] == severity]
            
            # Limit results
            alerts = alerts[:limit]
            
            return alerts
            
        except Exception as e:
            logger.error(f"Get alerts error: {str(e)}")
            return []
    
    @staticmethod
    def get_alert_summary(branch_id=None):
        """Get summary of alerts by type and severity"""
        try:
            alerts = AlertEngine.generate_all_alerts(branch_id)
            
            summary = {
                'total_alerts': len(alerts),
                'by_severity': {
                    'critical': len([a for a in alerts if a['severity'] == 'critical']),
                    'warning': len([a for a in alerts if a['severity'] == 'warning']),
                    'info': len([a for a in alerts if a['severity'] == 'info'])
                },
                'by_type': {},
                'by_branch': {},
                'action_required': len([a for a in alerts if a.get('action_required', False)])
            }
            
            # Count by type
            for alert in alerts:
                alert_type = alert['type']
                if alert_type not in summary['by_type']:
                    summary['by_type'][alert_type] = 0
                summary['by_type'][alert_type] += 1
            
            # Count by branch
            for alert in alerts:
                branch_id = alert['branch_id']
                if branch_id not in summary['by_branch']:
                    summary['by_branch'][branch_id] = 0
                summary['by_branch'][branch_id] += 1
            
            return summary
            
        except Exception as e:
            logger.error(f"Alert summary error: {str(e)}")
            return {
                'total_alerts': 0,
                'by_severity': {'critical': 0, 'warning': 0, 'info': 0},
                'by_type': {},
                'by_branch': {},
                'action_required': 0
            }
