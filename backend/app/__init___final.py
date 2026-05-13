"""
Flask Application Factory
Production-ready Flask application with enterprise features
"""

import os
import logging
import traceback
from datetime import datetime
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import HTTPException
from app import db
from app.config import Config

# Import blueprints
from app.routes.auth_routes import auth_bp
from app.routes.user_routes import user_bp
from app.routes.employee_routes import employee_bp
from app.routes.branch_routes import branch_bp
from app.routes.product_routes import product_bp
from app.routes.sale_routes import sale_bp
from app.routes.inventory_routes import inventory_bp
from app.routes.finance_routes import finance_bp
from app.routes.procurement_routes import procurement_bp
from app.routes.analytics_routes import analytics_bp
from app.routes.export_routes import export_bp
from app.routes.export_history_routes import export_history_bp
from app.routes.alert_routes import alert_bp
from app.routes.simulation_routes import simulation_bp
from app.routes.health_routes import health_bp

# Import services
from app.services.socketio_service import socketio_service
from app.services.health_check_service import health_checker

# Import utilities
from app.utils.api_response import success, fail
from app.utils.api_errors import ApiError

# Import models
from app.models.user import User
from app.models.employee import Employee

def create_app(config_name='development'):
    """
    Application factory pattern with configuration management
    """
    app = Flask(__name__)
    
    # Load configuration
    if config_name == 'production':
        app.config.from_object('app.config.ProductionConfig')
    elif config_name == 'testing':
        app.config.from_object('app.config.TestingConfig')
    else:
        app.config.from_object('app.config.DevelopmentConfig')
    
    # Configure JWT
    jwt = JWTManager(app)
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 86400)
    
    # Configure CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Initialize extensions
    db.init_app(app)
    socketio_service.init_app(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(user_bp, url_prefix='/api/users')
    app.register_blueprint(employee_bp, url_prefix='/api/employees')
    app.register_blueprint(branch_bp, url_prefix='/api/branches')
    app.register_blueprint(product_bp, url_prefix='/api/products')
    app.register_blueprint(sale_bp, url_prefix='/api/sales')
    app.register_blueprint(inventory_bp, url_prefix='/api/inventory')
    app.register_blueprint(finance_bp, url_prefix='/api/finance')
    app.register_blueprint(procurement_bp, url_prefix='/api/procurement')
    app.register_blueprint(analytics_bp, url_prefix='/api/analytics')
    app.register_blueprint(export_bp, url_prefix='/api/export')
    app.register_blueprint(export_history_bp, url_prefix='/api/export-history')
    app.register_blueprint(alert_bp, url_prefix='/api/alerts')
    app.register_blueprint(simulation_bp, url_prefix='/api/simulation')
    
    # Register health blueprint (centralized health monitoring)
    app.register_blueprint(health_bp, url_prefix='/api')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        message = str(error) if hasattr(error, 'description') else "Not found"
        payload, status = fail(message, status_code=404, code="NOT_FOUND", details={"message": message})
        return jsonify(payload), status
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        payload, status = fail("Method not allowed", status_code=405, code="METHOD_NOT_ALLOWED")
        return jsonify(payload), status
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"500 Internal Server Error: {error}")
        app.logger.error(traceback.format_exc())
        payload, status = fail("Internal server error", status_code=500, code="INTERNAL_ERROR")
        return jsonify(payload), status
    
    @app.errorhandler(Exception)
    def unhandled_exception(error):
        # Let HTTPException pass through existing handlers.
        if isinstance(error, HTTPException):
            return error

        app.logger.error(f"Unhandled exception: {error}")
        app.logger.error(traceback.format_exc())
        payload, status = fail("Internal server error", status_code=500, code="UNHANDLED_EXCEPTION")
        return jsonify(payload), status
    
    # Register CLI commands
    from app.commands.seed_command import seed_data
    app.cli.add_command(seed_data)
    
    # Log registered routes
    app.logger.info("Registered routes:")
    for rule in app.url_map.iter_rules():
        app.logger.info(f"  {rule.endpoint}: {rule.rule} [{', '.join(rule.methods)}]")
    
    return app
