"""
Real-time SocketIO Service for Enterprise Operations
Handles live updates, notifications, and real-time dashboard feeds
"""

from flask_socketio import SocketIO, emit, join_room, leave_room
from flask import request
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class SocketIOService:
    """Enterprise SocketIO service for real-time operations"""
    
    def __init__(self, app=None):
        self.socketio = None
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize SocketIO with Flask app"""
        self.socketio = SocketIO(
            app,
            cors_allowed_origins="*",
            async_mode='threading',
            logger=False,
            engineio_logger=False
        )
        self.register_handlers()
        
        # Store connected users
        self.connected_users = {}
        self.user_rooms = {}  # user_id -> [room1, room2, ...]
    
    def register_handlers(self):
        """Register all SocketIO event handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            try:
                # Try to authenticate user if token is provided
                user_id = self._get_user_id_from_token()
                if user_id:
                    self.connected_users[request.sid] = user_id
                    self.user_rooms[user_id] = []
                    
                    # Join user to their personal room
                    join_room(f"user_{user_id}")
                    self.user_rooms[user_id].append(f"user_{user_id}")
                    
                    # Join user to their branch rooms
                    branch_ids = self._get_user_branches(user_id)
                    for branch_id in branch_ids:
                        room = f"branch_{branch_id}"
                        join_room(room)
                        self.user_rooms[user_id].append(room)
                    
                    logger.info(f"User {user_id} connected from {request.sid}")
                    emit('connected', {
                        'message': 'Connected successfully',
                        'user_id': user_id,
                        'timestamp': datetime.utcnow().isoformat()
                    })
                else:
                    logger.warning(f"Anonymous connection attempt from {request.sid}")
                    emit('error', {'message': 'Authentication required'})
                    return False
                    
            except Exception as e:
                logger.error(f"Connection error: {str(e)}")
                emit('error', {'message': 'Connection failed'})
                return False
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            user_id = self.connected_users.get(request.sid)
            if user_id:
                # Leave all rooms
                rooms = self.user_rooms.get(user_id, [])
                for room in rooms:
                    leave_room(room)
                
                # Clean up
                del self.connected_users[request.sid]
                if user_id in self.user_rooms:
                    del self.user_rooms[user_id]
                
                logger.info(f"User {user_id} disconnected")
        
        @self.socketio.on('join_branch')
        def handle_join_branch(data):
            """Join a specific branch room"""
            try:
                user_id = self._get_user_id_from_request()
                branch_id = data.get('branch_id')
                
                if not user_id or not branch_id:
                    emit('error', {'message': 'User ID and branch ID required'})
                    return
                
                # Verify user has access to this branch
                if not self._can_access_branch(user_id, branch_id):
                    emit('error', {'message': 'Access denied to this branch'})
                    return
                
                room = f"branch_{branch_id}"
                join_room(room)
                
                if user_id not in self.user_rooms:
                    self.user_rooms[user_id] = []
                self.user_rooms[user_id].append(room)
                
                emit('joined_branch', {
                    'branch_id': branch_id,
                    'message': f'Joined branch {branch_id}'
                })
                logger.info(f"User {user_id} joined branch {branch_id}")
                
            except Exception as e:
                logger.error(f"Join branch error: {str(e)}")
                emit('error', {'message': 'Failed to join branch'})
        
        @self.socketio.on('leave_branch')
        def handle_leave_branch(data):
            """Leave a specific branch room"""
            try:
                user_id = self._get_user_id_from_request()
                branch_id = data.get('branch_id')
                
                room = f"branch_{branch_id}"
                leave_room(room)
                
                if user_id in self.user_rooms:
                    self.user_rooms[user_id] = [
                        r for r in self.user_rooms[user_id] if r != room
                    ]
                
                emit('left_branch', {
                    'branch_id': branch_id,
                    'message': f'Left branch {branch_id}'
                })
                
            except Exception as e:
                logger.error(f"Leave branch error: {str(e)}")
                emit('error', {'message': 'Failed to leave branch'})
    
    def _get_user_id_from_token(self):
        """Extract user ID from JWT token"""
        try:
            verify_jwt_in_request()
            return get_jwt_identity()
        except:
            return None
    
    def _get_user_id_from_request(self):
        """Get user ID from current request"""
        return self.connected_users.get(request.sid)
    
    def _get_user_branches(self, user_id):
        """Get branch IDs for a user"""
        try:
            from app.models.employee import Employee
            employee = Employee.query.filter_by(user_id=user_id).first()
            if not employee:
                return [1]  # Default main branch
            
            branch_ids = [employee.branch_id]
            if employee.is_branch_manager and employee.managed_branch_ids:
                branch_ids.extend(employee.managed_branch_ids)
            
            return list(set(branch_ids))  # Remove duplicates
            
        except Exception as e:
            logger.error(f"Error getting user branches: {str(e)}")
            return [1]  # Default main branch
    
    def _can_access_branch(self, user_id, branch_id):
        """Check if user can access a branch"""
        try:
            from app.models.employee import Employee
            employee = Employee.query.filter_by(user_id=user_id).first()
            if not employee:
                return False
            
            # Admin can access all branches
            if hasattr(employee.user, 'role') and employee.user.role == 'admin':
                return True
            
            # Check if user's branch or managed branch
            if employee.branch_id == branch_id:
                return True
            
            if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking branch access: {str(e)}")
            return False
    
    # Real-time event emitters
    
    def emit_sale_update(self, sale_data, branch_id):
        """Emit real-time sale update"""
        if not self.socketio:
            return
        room = f"branch_{branch_id}"
        self.socketio.emit('sale_update', {
            'type': 'new_sale',
            'data': sale_data,
            'timestamp': datetime.utcnow().isoformat()
        }, room=room)
    
    def emit_inventory_update(self, inventory_data, branch_id):
        """Emit real-time inventory update"""
        if not self.socketio:
            return
        room = f"branch_{branch_id}"
        self.socketio.emit('inventory_update', {
            'type': 'stock_change',
            'data': inventory_data,
            'timestamp': datetime.utcnow().isoformat()
        }, room=room)
    
    def emit_low_stock_alert(self, product_data, branch_id):
        """Emit low stock alert"""
        if not self.socketio:
            return
        room = f"branch_{branch_id}"
        self.socketio.emit('alert', {
            'type': 'low_stock',
            'severity': 'warning',
            'data': product_data,
            'timestamp': datetime.utcnow().isoformat()
        }, room=room)
    
    def emit_procurement_update(self, procurement_data, branch_id):
        """Emit procurement update"""
        if not self.socketio:
            return
        room = f"branch_{branch_id}"
        self.socketio.emit('procurement_update', {
            'type': 'status_change',
            'data': procurement_data,
            'timestamp': datetime.utcnow().isoformat()
        }, room=room)
    
    def emit_notification(self, notification_data, user_ids=None, branch_ids=None):
        """Emit notification to specific users or branches"""
        if not self.socketio:
            return
        if user_ids:
            for user_id in user_ids:
                room = f"user_{user_id}"
                self.socketio.emit('notification', {
                    'data': notification_data,
                    'timestamp': datetime.utcnow().isoformat()
                }, room=room)
        
        if branch_ids:
            for branch_id in branch_ids:
                room = f"branch_{branch_id}"
                self.socketio.emit('notification', {
                    'data': notification_data,
                    'timestamp': datetime.utcnow().isoformat()
                }, room=room)
    
    def emit_kitchen_order(self, order_data, branch_id):
        """Emit new kitchen order"""
        if not self.socketio:
            return
        room = f"branch_{branch_id}"
        self.socketio.emit('kitchen_order', {
            'type': 'new_order',
            'data': order_data,
            'timestamp': datetime.utcnow().isoformat()
        }, room=room)
    
    def emit_stock_transfer_update(self, transfer_data):
        """Emit stock transfer update to relevant branches"""
        if not self.socketio:
            return
        from_branch = transfer_data.get('from_branch_id')
        to_branch = transfer_data.get('to_branch_id')
        
        rooms = []
        if from_branch:
            rooms.append(f"branch_{from_branch}")
        if to_branch:
            rooms.append(f"branch_{to_branch}")
        
        for room in rooms:
            self.socketio.emit('stock_transfer_update', {
                'type': 'status_change',
                'data': transfer_data,
                'timestamp': datetime.utcnow().isoformat()
            }, room=room)
    
    def emit_analytics_update(self, analytics_data, branch_id):
        """Emit analytics update"""
        if not self.socketio:
            return
        room = f"branch_{branch_id}"
        self.socketio.emit('analytics_update', {
            'data': analytics_data,
            'timestamp': datetime.utcnow().isoformat()
        }, room=room)
    
    def emit_system_alert(self, alert_data):
        """Emit system-wide alert"""
        if not self.socketio:
            return
        self.socketio.emit('system_alert', {
            'data': alert_data,
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Utility methods
    
    def get_connected_users_count(self):
        """Get count of connected users"""
        return len(getattr(self, 'connected_users', {}))
    
    def get_branch_users(self, branch_id):
        """Get users connected to a specific branch"""
        if not getattr(self, 'user_rooms', None):
            return 0
        room = f"branch_{branch_id}"
        # This would require tracking room memberships more carefully
        # For now, return approximate count
        return sum(1 for rooms in self.user_rooms.values() if room in rooms)

# Global socketio service instance
socketio_service = SocketIOService()
