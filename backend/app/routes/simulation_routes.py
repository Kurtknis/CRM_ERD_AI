"""
Realtime Simulation Routes
Enterprise system validation through simulated events
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.employee import Employee
from app.services.realtime_simulator import realtime_simulator
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import logging

logger = logging.getLogger(__name__)

simulation_bp = Blueprint('simulation', __name__)

@simulation_bp.route('/start', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def start_simulation():
    """Start realtime simulation"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        data = request.get_json()
        event_types = data.get('event_types', ['sales', 'inventory', 'procurement', 'finance', 'alerts'])
        interval = data.get('interval', 5)
        
        # Validate event types
        valid_types = ['sales', 'inventory', 'procurement', 'finance', 'alerts']
        invalid_types = [t for t in event_types if t not in valid_types]
        if invalid_types:
            return fail(f"Invalid event types: {invalid_types}", status_code=400)
        
        result = realtime_simulator.start_simulation(event_types, interval)
        
        return success(result)
        
    except Exception as e:
        logger.error(f"Start simulation error: {str(e)}")
        return fail("Failed to start simulation", details=str(e))

@simulation_bp.route('/stop', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def stop_simulation():
    """Stop realtime simulation"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        result = realtime_simulator.stop_simulation()
        
        return success(result)
        
    except Exception as e:
        logger.error(f"Stop simulation error: {str(e)}")
        return fail("Failed to stop simulation", details=str(e))

@simulation_bp.route('/status', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_simulation_status():
    """Get current simulation status"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        status = realtime_simulator.get_simulation_status()
        system_metrics = realtime_simulator.get_system_load_metrics()
        
        return success({
            'simulation': status,
            'system_metrics': system_metrics
        })
        
    except Exception as e:
        logger.error(f"Get simulation status error: {str(e)}")
        return fail("Failed to get simulation status", details=str(e))

@simulation_bp.route('/generate-event', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def generate_single_event():
    """Generate a single simulation event"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        data = request.get_json()
        event_type = data.get('event_type')
        branch_id = data.get('branch_id')
        
        if not event_type:
            return fail("Event type is required", status_code=400)
        
        # Generate single event
        if branch_id:
            from app.models.branch import Branch
            branch = Branch.query.get(branch_id)
            if not branch:
                return fail("Branch not found", status_code=404)
            
            # Generate event for specific branch
            if event_type == 'sales':
                realtime_simulator._simulate_sale_event(branch)
            elif event_type == 'inventory':
                realtime_simulator._simulate_inventory_event(branch)
            elif event_type == 'procurement':
                realtime_simulator._simulate_procurement_event(branch)
            elif event_type == 'finance':
                realtime_simulator._simulate_finance_event(branch)
            elif event_type == 'alerts':
                realtime_simulator._simulate_alert_event(branch)
            else:
                return fail("Invalid event type", status_code=400)
        else:
            # Generate event for random branch
            realtime_simulator.generate_simulation_events()
        
        return success({
            'message': f'Generated {event_type} event',
            'event_type': event_type,
            'branch_id': branch_id,
            'timestamp': realtime_simulator.last_simulation_time.isoformat()
        })
        
    except Exception as e:
        logger.error(f"Generate single event error: {str(e)}")
        return fail("Failed to generate event", details=str(e))

@simulation_bp.route('/reset-counts', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def reset_event_counts():
    """Reset event counters"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        result = realtime_simulator.reset_event_counts()
        
        return success(result)
        
    except Exception as e:
        logger.error(f"Reset event counts error: {str(e)}")
        return fail("Failed to reset event counts", details=str(e))

@simulation_bp.route('/system-metrics', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_system_metrics():
    """Get system load metrics"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        metrics = realtime_simulator.get_system_load_metrics()
        
        return success(metrics)
        
    except Exception as e:
        logger.error(f"Get system metrics error: {str(e)}")
        return fail("Failed to get system metrics", details=str(e))

@simulation_bp.route('/validate-websocket', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def validate_websocket():
    """Validate WebSocket connectivity"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        from app import socketio_service
        
        if not socketio_service:
            return fail("SocketIO service not available", status_code=500)
        
        # Send test notification
        test_notification = {
            'type': 'websocket_test',
            'severity': 'info',
            'title': 'WebSocket Validation',
            'message': 'WebSocket connectivity test successful',
            'data': {
                'test_id': f"ws_test_{datetime.utcnow().timestamp()}",
                'user_id': user_id,
                'connected_users': socketio_service.get_connected_users_count()
            },
            'action_required': False,
            'created_at': datetime.utcnow().isoformat()
        }
        
        # Send to specific user
        socketio_service.emit_notification(test_notification, user_ids=[user_id])
        
        return success({
            'message': 'WebSocket validation test sent',
            'test_id': test_notification['data']['test_id'],
            'connected_users': socketio_service.get_connected_users_count(),
            'service_available': True
        })
        
    except Exception as e:
        logger.error(f"WebSocket validation error: {str(e)}")
        return fail("Failed to validate WebSocket", details=str(e))

@simulation_bp.route('/stress-test', methods=['POST'])
@jwt_required()
@role_required(['admin'])
def run_stress_test():
    """Run stress test with high event volume"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        data = request.get_json()
        duration_seconds = data.get('duration', 60)  # Default 1 minute
        events_per_second = data.get('events_per_second', 10)
        event_types = data.get('event_types', ['sales', 'inventory'])
        
        # Validate parameters
        if duration_seconds > 300:  # Max 5 minutes
            return fail("Duration cannot exceed 300 seconds", status_code=400)
        
        if events_per_second > 100:  # Max 100 events per second
            return fail("Events per second cannot exceed 100", status_code=400)
        
        # Start stress test
        import threading
        import time
        
        def stress_test_worker():
            """Worker function for stress testing"""
            start_time = time.time()
            end_time = start_time + duration_seconds
            
            while time.time() < end_time and realtime_simulator.is_running:
                realtime_simulator.generate_simulation_events()
                time.sleep(1.0 / events_per_second)
            
            logger.info(f"Stress test completed. Duration: {duration_seconds}s, Events/sec: {events_per_second}")
        
        # Start stress test in background
        stress_thread = threading.Thread(target=stress_test_worker)
        stress_thread.daemon = True
        stress_thread.start()
        
        return success({
            'message': 'Stress test started',
            'duration_seconds': duration_seconds,
            'events_per_second': events_per_second,
            'event_types': event_types,
            'estimated_total_events': duration_seconds * events_per_second,
            'thread_id': stress_thread.ident
        })
        
    except Exception as e:
        logger.error(f"Stress test error: {str(e)}")
        return fail("Failed to start stress test", details=str(e))

@simulation_bp.route('/dashboard-data', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def get_dashboard_data():
    """Get dashboard data for realtime monitoring"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Get simulation status
        simulation_status = realtime_simulator.get_simulation_status()
        
        # Get system metrics
        system_metrics = realtime_simulator.get_system_load_metrics()
        
        # Get WebSocket status
        from app import socketio_service
        websocket_status = {
            'connected_users': socketio_service.get_connected_users_count() if socketio_service else 0,
            'service_available': socketio_service is not None
        }
        
        # Get recent event summary
        total_events = sum(simulation_status['event_counts'].values())
        events_per_minute = realtime_simulator._calculate_events_per_minute()
        
        return success({
            'simulation': simulation_status,
            'system_metrics': system_metrics,
            'websocket': websocket_status,
            'summary': {
                'total_events_generated': total_events,
                'events_per_minute': events_per_minute,
                'simulation_uptime': simulation_status['uptime_seconds'],
                'is_active': simulation_status['is_running']
            },
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Get dashboard data error: {str(e)}")
        return fail("Failed to get dashboard data", details=str(e))

# Import datetime for the validation endpoint
from datetime import datetime
