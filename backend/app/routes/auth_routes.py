from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.auth_service import AuthService
import traceback

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST', 'OPTIONS'])
def login():
    """Login endpoint with enhanced debugging"""
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        current_app.logger.info("=== LOGIN REQUEST RECEIVED ===")
        current_app.logger.info(f"Request method: {request.method}")
        current_app.logger.info(f"Request headers: {dict(request.headers)}")
        current_app.logger.info(f"Request origin: {request.origin}")
        
        data = request.get_json()
        current_app.logger.info(f"Request data: {data}")
        
        if not data:
            current_app.logger.error("No JSON data received")
            return jsonify({'error': 'No data provided'}), 400
        
        username = data.get('username')
        password = data.get('password')
        
        current_app.logger.info(f"Login attempt for username: {username}")
        
        if not username or not password:
            current_app.logger.error("Missing username or password")
            return jsonify({'error': 'Username and password required'}), 400
        
        result, error = AuthService.login(
            username=username,
            password=password,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        if error:
            current_app.logger.error(f"Login failed: {error}")
            return jsonify({'error': error}), 401
        
        current_app.logger.info(f"Login successful for user: {username}")
        return jsonify(result), 200
        
    except Exception as e:
        current_app.logger.error(f"Login exception: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@auth_bp.route('/test-login', methods=['POST'])
def test_login():
    """Test login endpoint - validates JWT generation independently"""
    try:
        data = request.get_json() or {}
        current_app.logger.info(f"Test login data received: {data}")
        
        from app.models import User
        from flask_jwt_extended import create_access_token
        from datetime import datetime
        
        users = User.query.all()
        current_app.logger.info(f"Total users in database: {len(users)}")
        
        # If username provided, validate and generate test token
        if data.get('username'):
            user = User.query.filter_by(username=data.get('username')).first()
            if not user:
                return jsonify({'error': 'User not found', 'user_exists': False}), 404
            
            password_check = user.check_password(data.get('password', ''))
            if not password_check:
                return jsonify({'error': 'Invalid password', 'password_valid': False}), 401
            
            # Generate a test token to validate JWT pipeline
            test_token = create_access_token(
                identity=str(user.id),
                additional_claims={'role': user.role, 'username': user.username, 'test': True}
            )
            
            return jsonify({
                'user_exists': True,
                'username': user.username,
                'role': user.role,
                'is_active': user.is_active,
                'password_valid': True,
                'test_token_generated': True,
                'test_token': test_token[:50] + '...',
                'token_length': len(test_token),
                'timestamp': datetime.utcnow().isoformat()
            }), 200
        
        # No username - return system status
        return jsonify({
            'total_users': len(users),
            'users': [{'username': u.username, 'role': u.role, 'active': u.is_active} for u in users],
            'jwt_configured': True,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Test login error: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register new user"""
    try:
        data = request.get_json()
        
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'cashier')
        
        if not username or not email or not password:
            return jsonify({'error': 'Username, email, and password required'}), 400
        
        result, error = AuthService.register(username, email, password, role)
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(result), 201
        
    except Exception as e:
        current_app.logger.error(f"Register error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout endpoint"""
    try:
        identity = get_jwt_identity()
        try:
            user_id = int(identity) if identity else None
        except (ValueError, TypeError):
            current_app.logger.error(f"Invalid identity in logout: {identity}")
            return jsonify({'error': 'Invalid token identity'}), 401
        
        AuthService.logout(
            user_id=user_id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        return jsonify({'message': 'Logged out successfully'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Logout error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user info"""
    try:
        from app.models import User
        identity = get_jwt_identity()
        try:
            user_id = int(identity) if identity else None
        except (ValueError, TypeError):
            current_app.logger.error(f"Invalid identity in /me: {identity}")
            return jsonify({'error': 'Invalid token identity'}), 401
        
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify(user.to_dict()), 200
        
    except Exception as e:
        current_app.logger.error(f"Get current user error: {str(e)}")
        return jsonify({'error': str(e)}), 500
