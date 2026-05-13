"""
Realtime System Simulator
Enterprise validation through simulated business events
"""

import random
import time
from datetime import datetime, timedelta
from faker import Faker
from app import db, socketio_service
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.models.inventory_movement import InventoryMovement
from app.models import PurchaseRequest, PurchaseOrder
from app.models.finance import FinanceTransaction
from app.models.user import User
from app.models.branch import Branch
from app.services.alert_engine import AlertEngine
import logging

logger = logging.getLogger(__name__)

class RealtimeSimulator:
    """Enterprise realtime event simulator for system validation"""
    
    def __init__(self):
        self.fake = Faker()
        self.is_running = False
        self.simulation_thread = None
        self.event_counts = {
            'sales': 0,
            'inventory': 0,
            'procurement': 0,
            'finance': 0,
            'alerts': 0
        }
        self.last_simulation_time = datetime.utcnow()
    
    def start_simulation(self, event_types=None, interval=5):
        """Start realtime simulation"""
        if self.is_running:
            return {'status': 'already_running', 'message': 'Simulation already running'}
        
        self.is_running = True
        self.event_types = event_types or ['sales', 'inventory', 'procurement', 'finance', 'alerts']
        self.simulation_interval = interval
        
        logger.info(f"Starting realtime simulation with events: {self.event_types}")
        
        return {'status': 'started', 'message': f'Simulation started with {self.event_types}'}
    
    def stop_simulation(self):
        """Stop realtime simulation"""
        self.is_running = False
        logger.info("Realtime simulation stopped")
        
        return {
            'status': 'stopped',
            'message': 'Simulation stopped',
            'event_counts': self.event_counts,
            'last_run': self.last_simulation_time.isoformat()
        }
    
    def generate_simulation_events(self):
        """Generate simulation events"""
        if not self.is_running:
            return
        
        try:
            # Get active branches
            branches = Branch.query.filter_by(is_active=True).all()
            if not branches:
                return
            
            branch = random.choice(branches)
            
            # Generate events based on configured types
            if 'sales' in self.event_types:
                self._simulate_sale_event(branch)
            
            if 'inventory' in self.event_types:
                self._simulate_inventory_event(branch)
            
            if 'procurement' in self.event_types:
                self._simulate_procurement_event(branch)
            
            if 'finance' in self.event_types:
                self._simulate_finance_event(branch)
            
            if 'alerts' in self.event_types:
                self._simulate_alert_event(branch)
            
            self.last_simulation_time = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Simulation event generation error: {str(e)}")
    
    def _simulate_sale_event(self, branch):
        """Simulate a sale event"""
        try:
            # Get products for this branch
            products = Product.query.filter_by(branch_id=branch.id, is_active=True).limit(10).all()
            if not products:
                return
            
            # Create fake sale
            sale = Sale(
                invoice_number=f"SIM-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}",
                branch_id=branch.id,
                customer_name=self.fake.name(),
                subtotal=0,
                tax_amount=0,
                discount_amount=0,
                grand_total=0,
                payment_method=random.choice(['cash', 'card', 'transfer']),
                payment_status='completed',
                status='completed',
                order_type=random.choice(['dine_in', 'takeaway', 'delivery']),
                table_number=random.choice(['A1', 'A2', 'B1', 'B2', 'C1']) if random.random() > 0.5 else None,
                service_charge=random.uniform(0, 5000) if random.random() > 0.7 else 0
            )
            
            # Add sale items
            total = 0
            num_items = random.randint(1, 4)
            selected_products = random.sample(products, min(num_items, len(products)))
            
            for product in selected_products:
                quantity = random.randint(1, 3)
                unit_price = float(product.price)
                subtotal = quantity * unit_price
                
                sale_item = SaleItem(
                    sale=sale,
                    product_id=product.id,
                    product_name=product.name,
                    quantity=quantity,
                    unit_price=unit_price,
                    unit_cost=float(product.cost),
                    subtotal=subtotal
                )
                
                total += subtotal
            
            sale.subtotal = total
            sale.tax_amount = total * 0.1  # 10% tax
            sale.grand_total = sale.subtotal + sale.tax_amount - sale.discount_amount + sale.service_charge
            
            # Emit real-time sale update
            if socketio_service:
                socketio_service.emit_sale_update({
                    'invoice_number': sale.invoice_number,
                    'customer_name': sale.customer_name,
                    'grand_total': float(sale.grand_total),
                    'payment_method': sale.payment_method,
                    'branch_id': branch.id,
                    'branch_name': branch.name,
                    'items': [
                        {
                            'product_name': item.product_name,
                            'quantity': item.quantity,
                            'subtotal': float(item.subtotal)
                        }
                        for item in selected_products
                    ],
                    'simulation': True
                }, branch.id)
            
            self.event_counts['sales'] += 1
            logger.info(f"Simulated sale event: {sale.invoice_number} at {branch.name}")
            
        except Exception as e:
            logger.error(f"Sale simulation error: {str(e)}")
    
    def _simulate_inventory_event(self, branch):
        """Simulate inventory movement event"""
        try:
            # Get products for this branch
            products = Product.query.filter_by(branch_id=branch.id, is_active=True).limit(5).all()
            if not products:
                return
            
            product = random.choice(products)
            
            # Simulate different inventory movements
            movement_types = ['adjustment', 'waste', 'damage', 'transfer_in', 'transfer_out']
            movement_type = random.choice(movement_types)
            
            quantity = random.randint(-5, 10)
            if quantity == 0:
                quantity = random.randint(1, 5)
            
            # Create inventory movement
            movement = InventoryMovement(
                branch_id=branch.id,
                product_id=product.id,
                movement_type=movement_type,
                quantity=quantity,
                previous_quantity=product.stock_quantity,
                new_quantity=product.stock_quantity + quantity,
                unit_cost=float(product.cost),
                reference_type='simulation',
                notes=f'Simulated {movement_type} movement',
                created_by=1  # System user
            )
            
            # Update product stock
            product.stock_quantity += quantity
            
            # Emit real-time inventory update
            if socketio_service:
                socketio_service.emit_inventory_update({
                    'product_id': product.id,
                    'product_name': product.name,
                    'movement_type': movement_type,
                    'quantity': quantity,
                    'new_stock': product.stock_quantity,
                    'branch_id': branch.id,
                    'branch_name': branch.name,
                    'simulation': True
                }, branch.id)
            
            self.event_counts['inventory'] += 1
            logger.info(f"Simulated inventory event: {movement_type} for {product.name} at {branch.name}")
            
        except Exception as e:
            logger.error(f"Inventory simulation error: {str(e)}")
    
    def _simulate_procurement_event(self, branch):
        """Simulate procurement event"""
        try:
            # Simulate procurement workflow events
            event_types = ['request_created', 'request_approved', 'order_placed', 'delivery_received']
            event_type = random.choice(event_types)
            
            event_data = {
                'event_type': event_type,
                'branch_id': branch.id,
                'branch_name': branch.name,
                'timestamp': datetime.utcnow().isoformat(),
                'simulation': True
            }
            
            if event_type == 'request_created':
                event_data.update({
                    'pr_number': f"PR-SIM-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    'title': f"Simulated procurement request for {self.fake.word()}",
                    'priority': random.choice(['low', 'normal', 'high', 'urgent']),
                    'requested_by': self.fake.name()
                })
            elif event_type == 'request_approved':
                event_data.update({
                    'pr_number': f"PR-SIM-{random.randint(1000, 9999)}",
                    'approved_by': self.fake.name(),
                    'approval_notes': 'Simulated approval'
                })
            elif event_type == 'order_placed':
                event_data.update({
                    'po_number': f"PO-SIM-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    'vendor': self.fake.company(),
                    'total_amount': random.uniform(100000, 500000)
                })
            elif event_type == 'delivery_received':
                event_data.update({
                    'delivery_number': f"DEL-SIM-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    'items_received': random.randint(1, 10),
                    'condition': 'good'
                })
            
            # Emit real-time procurement update
            if socketio_service:
                socketio_service.emit_procurement_update(event_data, branch.id)
            
            self.event_counts['procurement'] += 1
            logger.info(f"Simulated procurement event: {event_type} at {branch.name}")
            
        except Exception as e:
            logger.error(f"Procurement simulation error: {str(e)}")
    
    def _simulate_finance_event(self, branch):
        """Simulate finance event"""
        try:
            event_types = ['expense', 'revenue', 'payment', 'refund']
            event_type = random.choice(event_types)
            
            event_data = {
                'event_type': event_type,
                'branch_id': branch.id,
                'branch_name': branch.name,
                'timestamp': datetime.utcnow().isoformat(),
                'amount': random.uniform(10000, 100000),
                'simulation': True
            }
            
            if event_type == 'expense':
                event_data.update({
                    'category': random.choice(['utilities', 'rent', 'supplies', 'maintenance']),
                    'description': f"Simulated {event_data['category']} expense",
                    'vendor': self.fake.company()
                })
            elif event_type == 'revenue':
                event_data.update({
                    'source': random.choice(['dine_in', 'takeaway', 'delivery', 'catering']),
                    'description': f"Simulated {event_data['source']} revenue"
                })
            elif event_type == 'payment':
                event_data.update({
                    'payment_method': random.choice(['cash', 'card', 'transfer']),
                    'reference': f"PAY-SIM-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
                })
            elif event_type == 'refund':
                event_data.update({
                    'reason': random.choice(['customer_dissatisfied', 'wrong_order', 'quality_issue']),
                    'original_sale': f"INV-{random.randint(1000, 9999)}"
                })
            
            # Emit real-time finance update
            if socketio_service:
                socketio_service.emit_notification({
                    'type': 'finance_event',
                    'data': event_data,
                    'message': f"Finance event: {event_type} - Rp {event_data['amount']:,.0f}",
                    'severity': 'info'
                }, branch_ids=[branch.id])
            
            self.event_counts['finance'] += 1
            logger.info(f"Simulated finance event: {event_type} at {branch.name}")
            
        except Exception as e:
            logger.error(f"Finance simulation error: {str(e)}")
    
    def _simulate_alert_event(self, branch):
        """Simulate alert event"""
        try:
            alert_types = ['low_stock', 'high_sales', 'system_warning', 'security_alert']
            alert_type = random.choice(alert_types)
            
            alert_data = {
                'type': alert_type,
                'severity': random.choice(['info', 'warning', 'critical']),
                'title': f"Simulated {alert_type.replace('_', ' ').title()}",
                'message': f"This is a simulated {alert_type} alert for system validation",
                'branch_id': branch.id,
                'branch_name': branch.name,
                'data': {
                    'simulation': True,
                    'test_mode': True
                },
                'action_required': alert_type in ['low_stock', 'security_alert'],
                'created_at': datetime.utcnow()
            }
            
            # Add specific alert data
            if alert_type == 'low_stock':
                products = Product.query.filter_by(branch_id=branch.id, is_active=True).limit(3).all()
                if products:
                    product = random.choice(products)
                    alert_data['data'].update({
                        'product_id': product.id,
                        'product_name': product.name,
                        'current_stock': random.randint(0, 5),
                        'min_stock': 10
                    })
                    alert_data['message'] = f"Low stock alert: {product.name} has only {alert_data['data']['current_stock']} units"
            
            elif alert_type == 'high_sales':
                alert_data['data'].update({
                    'sales_today': random.randint(50, 200),
                    'avg_daily': 100,
                    'increase_percent': random.randint(20, 100)
                })
                alert_data['message'] = f"High sales detected: {alert_data['data']['sales_today']} sales today ({alert_data['data']['increase_percent']}% above average)"
            
            # Emit real-time alert
            if socketio_service:
                AlertEngine.send_alert_notification(alert_data, branch_ids=[branch.id])
            
            self.event_counts['alerts'] += 1
            logger.info(f"Simulated alert event: {alert_type} at {branch.name}")
            
        except Exception as e:
            logger.error(f"Alert simulation error: {str(e)}")
    
    def get_simulation_status(self):
        """Get current simulation status"""
        return {
            'is_running': self.is_running,
            'event_types': getattr(self, 'event_types', []),
            'simulation_interval': getattr(self, 'simulation_interval', 5),
            'event_counts': self.event_counts,
            'last_simulation_time': self.last_simulation_time.isoformat(),
            'uptime_seconds': (datetime.utcnow() - self.last_simulation_time).total_seconds() if self.last_simulation_time else 0
        }
    
    def reset_event_counts(self):
        """Reset event counters"""
        self.event_counts = {
            'sales': 0,
            'inventory': 0,
            'procurement': 0,
            'finance': 0,
            'alerts': 0
        }
        return {'status': 'reset', 'message': 'Event counts reset'}
    
    def get_system_load_metrics(self):
        """Get system load metrics during simulation"""
        try:
            import psutil
            
            return {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'active_connections': len(socketio_service.connected_users) if socketio_service else 0,
                'events_per_minute': self._calculate_events_per_minute(),
                'simulation_impact': 'low' if psutil.cpu_percent() < 50 else 'medium' if psutil.cpu_percent() < 80 else 'high'
            }
        except Exception as e:
            return {'error': str(e)}
    
    def _calculate_events_per_minute(self):
        """Calculate events per minute rate"""
        if not self.last_simulation_time:
            return 0
        
        elapsed_minutes = (datetime.utcnow() - self.last_simulation_time).total_seconds() / 60
        if elapsed_minutes == 0:
            return 0
        
        total_events = sum(self.event_counts.values())
        return round(total_events / elapsed_minutes, 2)

# Global simulator instance
realtime_simulator = RealtimeSimulator()
