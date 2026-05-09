from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from config import config
import logging
import traceback

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

def create_app(config_name='development'):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG if app.config['DEBUG'] else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    app.logger.setLevel(logging.DEBUG if app.config['DEBUG'] else logging.INFO)
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    # CORS: MUST specify explicit origins when supports_credentials=True
    # Wildcard (*) with credentials=True is rejected by browsers
    CORS(app,
         resources={
             r"/api/*": {
                 "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
                 "supports_credentials": True,
                 "allow_headers": ["Content-Type", "Authorization", "Accept"],
                 "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
                 "expose_headers": ["Content-Type", "Authorization"]
             }
         })
    
    # JWT Error Handlers - CRITICAL to prevent 422 errors on token issues
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        app.logger.warning(f"JWT expired: {jwt_payload}")
        return jsonify({'error': 'Token has expired', 'code': 'TOKEN_EXPIRED'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error_string):
        app.logger.warning(f"JWT invalid: {error_string}")
        return jsonify({'error': 'Invalid token', 'message': str(error_string), 'code': 'TOKEN_INVALID'}), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error_string):
        app.logger.warning(f"JWT missing: {error_string}")
        return jsonify({'error': 'Authorization required', 'message': str(error_string), 'code': 'TOKEN_MISSING'}), 401
    
    @jwt.needs_fresh_token_loader
    def token_not_fresh_callback(jwt_header, jwt_payload):
        app.logger.warning("JWT needs fresh token")
        return jsonify({'error': 'Fresh token required', 'code': 'TOKEN_NOT_FRESH'}), 401
    
    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        app.logger.warning("JWT revoked")
        return jsonify({'error': 'Token has been revoked', 'code': 'TOKEN_REVOKED'}), 401
    
    # User identity loader for JWT - ensures identity is converted to int for DB lookups
    @jwt.user_identity_loader
    def user_identity_lookup(user):
        """Serialize user identity to string for JWT storage."""
        if isinstance(user, int):
            return str(user)
        return str(user.id) if hasattr(user, 'id') else str(user)
    
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        """Lookup user from JWT identity."""
        from app.models import User
        identity = jwt_data.get("sub")
        try:
            user_id = int(identity) if identity else None
        except (ValueError, TypeError):
            app.logger.error(f"Invalid JWT identity: {identity}")
            return None
        if user_id:
            return User.query.get(user_id)
        return None
    
    # Register blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.sales_routes import sales_bp
    from app.routes.inventory_routes import inventory_bp
    from app.routes.finance_routes import finance_bp
    from app.routes.employee_routes import employee_bp
    from app.routes.procurement_routes import procurement_bp
    from app.routes.audit_routes import audit_bp
    from app.routes.analytics_routes import analytics_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(sales_bp, url_prefix='/api/sales')
    app.register_blueprint(inventory_bp, url_prefix='/api/inventory')
    app.register_blueprint(finance_bp, url_prefix='/api/finance')
    app.register_blueprint(employee_bp, url_prefix='/api/employees')
    app.register_blueprint(procurement_bp, url_prefix='/api/procurement')
    app.register_blueprint(audit_bp, url_prefix='/api/audit')
    app.register_blueprint(analytics_bp, url_prefix='/api/analytics')
    
    # Global error handlers
    @app.errorhandler(400)
    def bad_request(error):
        app.logger.warning(f"400 Bad Request: {error}")
        return jsonify({'error': 'Bad request', 'message': str(error.description) if hasattr(error, 'description') else str(error)}), 400
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found', 'message': str(error.description) if hasattr(error, 'description') else str(error)}), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({'error': 'Method not allowed'}), 405
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"500 Internal Server Error: {error}")
        app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error', 'message': 'An unexpected error occurred'}), 500
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        db_status = 'disconnected'
        try:
            db.session.execute(db.text('SELECT 1'))
            db_status = 'connected'
        except Exception as e:
            app.logger.error(f"Health check DB error: {e}")
            db_status = 'error'
        
        return jsonify({
            'status': 'healthy' if db_status == 'connected' else 'unhealthy',
            'database': db_status,
            'api': 'running'
        }), 200 if db_status == 'connected' else 503
    
    # Log registered routes
    app.logger.info("Registered routes:")
    for rule in app.url_map.iter_rules():
        app.logger.info(f"  {rule.endpoint}: {rule.rule} [{', '.join(rule.methods)}]")
    
    return app
