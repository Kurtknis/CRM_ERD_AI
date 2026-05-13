"""
Health Check Routes Blueprint
Centralized health monitoring endpoints for production deployment
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
from app.services.health_check_service import health_checker
from app.utils.decorators import optional_auth, log_requests

# Create health blueprint
health_bp = Blueprint('health', __name__)

@health_bp.route('/health', methods=['GET', 'OPTIONS'])
@log_requests
def main_health_check():
    """
    Main health check endpoint
    Readiness probe for Kubernetes/Docker
    Returns 200 if ready to accept traffic, 503 if not
    Used by load balancers and orchestration platforms
    """
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        health_data, status_code = health_checker.get_readiness()
        return jsonify(health_data), status_code
    except Exception as e:
        return jsonify({
            'status': 'not_ready',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

@health_bp.route('/health/live', methods=['GET'])
@health_bp.route('/health/liveness', methods=['GET'])
@log_requests
def liveness_probe():
    """
    Liveness probe for Kubernetes/Docker
    Returns 200 if app is running, 503 if dead
    Fast check that should never fail unless app is dead
    """
    try:
        health_data, status_code = health_checker.get_liveness()
        return jsonify(health_data), status_code
    except Exception as e:
        return jsonify({
            'status': 'dead',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

@health_bp.route('/health/ready', methods=['GET'])
@health_bp.route('/health/readiness', methods=['GET'])
@log_requests
def readiness_probe():
    """
    Readiness probe for Kubernetes/Docker
    Returns 200 if ready to accept traffic, 503 if not
    Only fails on critical dependencies (database)
    """
    try:
        health_data, status_code = health_checker.get_readiness()
        return jsonify(health_data), status_code
    except Exception as e:
        return jsonify({
            'status': 'not_ready',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

@health_bp.route('/health/detailed', methods=['GET'])
@log_requests
def detailed_health_check():
    """
    Comprehensive health check with full system status
    Returns 200 for healthy/warning, 503 only for critical errors
    Includes detailed component information
    """
    try:
        health_data, status_code = health_checker.get_health_summary()
        return jsonify(health_data), status_code
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

@health_bp.route('/health/components/<component>', methods=['GET'])
@log_requests
def component_health_check(component):
    """
    Check health of specific component
    Returns 200 for healthy/warning, 503 for critical
    """
    try:
        if component == 'database':
            result = health_checker._check_database()
            return jsonify(result), 200 if result['status'] == 'ok' else 503
        elif component == 'cache':
            result = health_checker._check_cache()
            return jsonify(result), 200 if result['status'] in ['ok', 'disabled'] else 503
        elif component == 'resources':
            result = health_checker._check_system_resources()
            return jsonify(result), 200 if result['status'] in ['ok', 'warning'] else 503
        else:
            return jsonify({
                'status': 'error',
                'error': f'Unknown component: {component}',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@health_bp.route('/health/version', methods=['GET'])
@log_requests
def version_check():
    """
    Returns application version information
    """
    try:
        version_info = {
            'version': health_checker.version,
            'build_date': '2024-05-12',
            'git_commit': 'abc123',
            'python_version': '3.11',
            'flask_version': '2.3.x',
            'timestamp': datetime.utcnow().isoformat()
        }
        return jsonify(version_info), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500
