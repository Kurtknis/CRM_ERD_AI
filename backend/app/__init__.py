import logging
import os
import sys
import time
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.exceptions import HTTPException

from config import config

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
socketio_service = None
_QUERY_TIMING_INSTALLED = False


def create_app(config_name=None):
    """Production-safe Flask app factory with deterministic startup order."""
    selected_config = config_name or os.getenv("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config.get(selected_config, config["default"]))
    app.config["ENV_NAME"] = selected_config
    app.config.setdefault("STARTED_AT", time.time())
    app.config.setdefault("SERVICE_STATUS", {})

    _configure_logging(app)
    _validate_core_config(app)
    _configure_cors(app)
    _init_extensions(app)
    _init_jwt(app)
    _init_socketio(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_middleware(app)
    _register_cli(app)
    _run_startup_validation(app)

    return app


def _configure_logging(app):
    level = logging.DEBUG if app.debug else logging.INFO
    if app.config["ENV_NAME"] == "production":
        level = logging.WARNING

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )

    root = logging.getLogger()
    root.setLevel(level)

    for handler in list(root.handlers):
        root.removeHandler(handler)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    console.setLevel(level)
    root.addHandler(console)

    log_dir = Path(app.root_path).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    file_handler = RotatingFileHandler(
        log_dir / "backend.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO if app.config["ENV_NAME"] != "production" else logging.WARNING)
    root.addHandler(file_handler)

    for noisy_logger in (
        "sqlalchemy.engine",
        "sqlalchemy.pool",
        "engineio",
        "socketio",
        "werkzeug",
        "faker",
        "faker.factory",
    ):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    app.logger.handlers.clear()
    app.logger.propagate = True
    app.logger.setLevel(level)


def _validate_core_config(app):
    required = {
        "SECRET_KEY": app.config.get("SECRET_KEY"),
        "JWT_SECRET_KEY": app.config.get("JWT_SECRET_KEY"),
        "SQLALCHEMY_DATABASE_URI": app.config.get("SQLALCHEMY_DATABASE_URI"),
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError(f"Missing required configuration: {', '.join(missing)}")

    if app.config["ENV_NAME"] == "production":
        weak = []
        if "change-in-production" in str(app.config.get("SECRET_KEY")):
            weak.append("SECRET_KEY")
        if "change-in-production" in str(app.config.get("JWT_SECRET_KEY")):
            weak.append("JWT_SECRET_KEY")
        if weak:
            raise RuntimeError(f"Weak production secrets: {', '.join(weak)}")


def _configure_cors(app):
    origins = app.config.get("CORS_ORIGINS") or [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": origins,
                "supports_credentials": True,
                "allow_headers": ["Content-Type", "Authorization", "Accept"],
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
                "expose_headers": ["Content-Type", "Authorization"],
            }
        },
    )


def _init_extensions(app):
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    _install_query_timing(app)


def _install_query_timing(app):
    global _QUERY_TIMING_INSTALLED
    if _QUERY_TIMING_INSTALLED:
        return

    slow_ms = int(app.config.get("SLOW_QUERY_MS", 500))

    @event.listens_for(Engine, "before_cursor_execute")
    def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        context._query_start_time = time.perf_counter()

    @event.listens_for(Engine, "after_cursor_execute")
    def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        started = getattr(context, "_query_start_time", None)
        if started is None:
            return
        elapsed_ms = (time.perf_counter() - started) * 1000
        if elapsed_ms >= slow_ms:
            app.logger.warning("Slow query %.1fms: %s", elapsed_ms, statement[:300])

    _QUERY_TIMING_INSTALLED = True


def _init_jwt(app):
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token has expired", "code": "TOKEN_EXPIRED"}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error_string):
        return jsonify({"error": "Invalid token", "message": str(error_string), "code": "TOKEN_INVALID"}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error_string):
        return jsonify({"error": "Authorization required", "message": str(error_string), "code": "TOKEN_MISSING"}), 401

    @jwt.needs_fresh_token_loader
    def token_not_fresh_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Fresh token required", "code": "TOKEN_NOT_FRESH"}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token has been revoked", "code": "TOKEN_REVOKED"}), 401

    @jwt.user_identity_loader
    def user_identity_lookup(user):
        if isinstance(user, int):
            return str(user)
        return str(user.id) if hasattr(user, "id") else str(user)

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        from app.models import User

        identity = jwt_data.get("sub")
        try:
            user_id = int(identity) if identity else None
        except (TypeError, ValueError):
            return None
        return User.query.get(user_id) if user_id else None


def _init_socketio(app):
    global socketio_service
    try:
        from app.services.socketio_service import socketio_service as service

        service.init_app(app)
        socketio_service = service
        app.config["SERVICE_STATUS"]["socketio"] = "ok"
        app.logger.info("SocketIO initialized")
    except Exception as exc:
        socketio_service = None
        app.config["SERVICE_STATUS"]["socketio"] = "degraded"
        app.logger.warning("SocketIO disabled: %s", exc, exc_info=app.debug)


def _register_blueprints(app):
    blueprint_specs = [
        ("app.routes.health_routes", "health_bp", "/api"),
        ("app.routes.auth_routes", "auth_bp", "/api/auth"),
        ("app.routes.dashboard_routes", "dashboard_bp", "/api/dashboard"),
        ("app.routes.product_routes", "products_bp", "/api/products"),
        ("app.routes.sales_routes", "sales_bp", "/api/sales"),
        ("app.routes.inventory_routes", "inventory_bp", "/api/inventory"),
        ("app.routes.finance_routes", "finance_bp", "/api/finance"),
        ("app.routes.employee_routes", "employee_bp", "/api/employees"),
        ("app.routes.procurement_routes", "procurement_bp", "/api/procurement"),
        ("app.routes.audit_routes", "audit_bp", "/api/audit"),
        ("app.routes.analytics_routes", "analytics_bp", "/api/analytics"),
        ("app.routes.branch_routes", "branch_bp", "/api/branches"),
        ("app.routes.stock_transfer_routes", "stock_transfer_bp", "/api/stock-transfers"),
        ("app.routes.inventory_intelligence_routes", "inventory_intelligence_bp", "/api/inventory-intelligence"),
        ("app.routes.financial_intelligence_routes", "financial_intelligence_bp", "/api/financial-intelligence"),
        ("app.routes.alert_routes", "alert_bp", "/api/alerts"),
        ("app.routes.export_routes", "export_bp", "/api/export"),
        ("app.routes.export_history_routes", "export_history_bp", "/api/export-history"),
        ("app.routes.simulation_routes", "simulation_bp", "/api/simulation"),
    ]

    registered_names = set()
    for module_name, attr_name, prefix in blueprint_specs:
        try:
            module = __import__(module_name, fromlist=[attr_name])
            blueprint = getattr(module, attr_name)
            if blueprint.name in registered_names or blueprint.name in app.blueprints:
                app.logger.warning("Skipping duplicate blueprint: %s", blueprint.name)
                continue
            app.register_blueprint(blueprint, url_prefix=prefix)
            registered_names.add(blueprint.name)
        except Exception as exc:
            app.config["SERVICE_STATUS"][f"blueprint:{attr_name}"] = "degraded"
            app.logger.warning("Blueprint %s unavailable: %s", attr_name, exc, exc_info=app.debug)

    _validate_routes(app)


def _validate_routes(app):
    rule_counts = {}
    for rule in app.url_map.iter_rules():
        signature = (rule.rule, tuple(sorted(rule.methods or [])))
        rule_counts[signature] = rule_counts.get(signature, 0) + 1

    duplicate_rules = [rule for rule, count in rule_counts.items() if count > 1]
    if duplicate_rules:
        raise RuntimeError(f"Duplicate route rules detected: {duplicate_rules}")


def _register_error_handlers(app):
    from app.utils.api_response import fail

    @app.errorhandler(404)
    def not_found(error):
        payload, status = fail("Not found", status_code=404, code="NOT_FOUND")
        return jsonify(payload), status

    @app.errorhandler(405)
    def method_not_allowed(error):
        payload, status = fail("Method not allowed", status_code=405, code="METHOD_NOT_ALLOWED")
        return jsonify(payload), status

    @app.errorhandler(HTTPException)
    def http_error(error):
        payload, status = fail(error.description, status_code=error.code, code=error.name.upper().replace(" ", "_"))
        return jsonify(payload), status

    @app.errorhandler(Exception)
    def unhandled_exception(error):
        db.session.rollback()
        app.logger.error("Unhandled exception: %s", error)
        app.logger.debug(traceback.format_exc())
        payload, status = fail("Internal server error", status_code=500, code="UNHANDLED_EXCEPTION")
        return jsonify(payload), status


def _register_middleware(app):
    @app.before_request
    def start_timer():
        request._started_at = time.perf_counter()

    @app.after_request
    def add_runtime_headers(response):
        started = getattr(request, "_started_at", None)
        if started:
            response.headers["X-Response-Time-ms"] = f"{(time.perf_counter() - started) * 1000:.1f}"
        return response

    @app.teardown_appcontext
    def cleanup_session(exception=None):
        if exception:
            db.session.rollback()
        db.session.remove()


def _register_cli(app):
    try:
        from app.commands.seed_command import seed_data

        app.cli.add_command(seed_data)
    except Exception as exc:
        app.logger.warning("Seed command unavailable: %s", exc, exc_info=app.debug)


def _run_startup_validation(app):
    diagnostics = {
        "environment": app.config["ENV_NAME"],
        "routes": len(list(app.url_map.iter_rules())),
        "blueprints": sorted(app.blueprints.keys()),
        "socketio": app.config["SERVICE_STATUS"].get("socketio", "unknown"),
    }

    try:
        from app.models import User, Employee, Branch  # noqa: F401

        diagnostics["models"] = "ok"
    except Exception as exc:
        diagnostics["models"] = f"degraded: {exc}"
        app.logger.warning("Model validation warning: %s", exc, exc_info=app.debug)

    if not app.config.get("JWT_SECRET_KEY"):
        diagnostics["jwt"] = "missing"
        raise RuntimeError("JWT_SECRET_KEY is required")
    diagnostics["jwt"] = "ok"

    app.logger.info("Startup diagnostics: %s", diagnostics)
