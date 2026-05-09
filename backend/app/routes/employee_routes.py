from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.services.employee_service import EmployeeService
from datetime import datetime
import traceback

employee_bp = Blueprint('employees', __name__)


def _safe_parse_date(date_str):
    """Safely parse an ISO date string."""
    if not date_str:
        return None
    try:
        if 'T' in date_str:
            return datetime.fromisoformat(date_str).date()
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError) as e:
        current_app.logger.warning(f"Date parse error for '{date_str}': {e}")
        return None


@employee_bp.route('/', methods=['POST'])
@jwt_required()
def create_employee():
    """Create new employee"""
    try:
        data = request.get_json() or {}
        hire_date = _safe_parse_date(data.get('hire_date'))

        result, error = EmployeeService.create_employee(
            user_id=data.get('user_id'),
            first_name=data.get('first_name'),
            last_name=data.get('last_name'),
            phone=data.get('phone'),
            address=data.get('address'),
            position=data.get('position'),
            department=data.get('department'),
            salary=data.get('salary'),
            hire_date=hire_date
        )

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 201
    except Exception as e:
        current_app.logger.error(f"Create employee error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@employee_bp.route('/', methods=['GET'])
@jwt_required()
def get_employees():
    """Get all employees"""
    try:
        status = request.args.get('status')
        department = request.args.get('department')

        result, error = EmployeeService.get_employees(status=status, department=department)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get employees error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@employee_bp.route('/<int:employee_id>', methods=['GET'])
@jwt_required()
def get_employee(employee_id):
    """Get employee by ID"""
    try:
        result, error = EmployeeService.get_employee_by_id(employee_id)

        if error:
            return jsonify({'error': error}), 404

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Get employee error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@employee_bp.route('/<int:employee_id>', methods=['PUT'])
@jwt_required()
def update_employee(employee_id):
    """Update employee"""
    try:
        data = request.get_json() or {}
        result, error = EmployeeService.update_employee(employee_id, **data)

        if error:
            return jsonify({'error': error}), 400

        return jsonify(result), 200
    except Exception as e:
        current_app.logger.error(f"Update employee error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500


@employee_bp.route('/<int:employee_id>', methods=['DELETE'])
@jwt_required()
def delete_employee(employee_id):
    """Delete employee (soft delete)"""
    try:
        result, error = EmployeeService.delete_employee(employee_id)

        if error:
            return jsonify({'error': error}), 404

        return jsonify({'message': 'Employee deleted successfully'}), 200
    except Exception as e:
        current_app.logger.error(f"Delete employee error: {e}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': 'Internal server error'}), 500
