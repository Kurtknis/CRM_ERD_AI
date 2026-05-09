from app import db
from app.models import Employee, User, AuditLog
from datetime import datetime

class EmployeeService:
    """Employee service layer"""
    
    @staticmethod
    def create_employee(user_id, first_name, last_name, phone=None, address=None, 
                       position=None, department=None, salary=None, hire_date=None):
        """Create new employee profile"""
        # Check if user exists
        user = User.query.get(user_id)
        if not user:
            return None, "User not found"
        
        # Check if employee profile already exists
        if Employee.query.filter_by(user_id=user_id).first():
            return None, "Employee profile already exists for this user"
        
        employee = Employee(
            user_id=user_id,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            address=address,
            position=position,
            department=department,
            salary=salary,
            hire_date=hire_date or datetime.utcnow().date()
        )
        
        db.session.add(employee)
        db.session.commit()
        
        return employee.to_dict(), None
    
    @staticmethod
    def update_employee(employee_id, **kwargs):
        """Update employee information"""
        employee = Employee.query.get(employee_id)
        if not employee:
            return None, "Employee not found"
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(employee, key) and value is not None:
                setattr(employee, key, value)
        
        db.session.commit()
        return employee.to_dict(), None
    
    @staticmethod
    def delete_employee(employee_id):
        """Delete employee (soft delete by setting status to inactive)"""
        employee = Employee.query.get(employee_id)
        if not employee:
            return None, "Employee not found"
        
        employee.status = 'inactive'
        employee.user.is_active = False
        
        db.session.commit()
        return True, None
    
    @staticmethod
    def get_employees(status=None, department=None):
        """Get all employees with optional filters"""
        query = Employee.query
        
        if status:
            query = query.filter_by(status=status)
        if department:
            query = query.filter_by(department=department)
        
        employees = query.order_by(Employee.last_name, Employee.first_name).all()
        return [employee.to_dict() for employee in employees], None
    
    @staticmethod
    def get_employee_by_id(employee_id):
        """Get employee by ID"""
        employee = Employee.query.get(employee_id)
        if not employee:
            return None, "Employee not found"
        
        return employee.to_dict(), None
    
    @staticmethod
    def get_employee_by_user_id(user_id):
        """Get employee by user ID"""
        employee = Employee.query.filter_by(user_id=user_id).first()
        if not employee:
            return None, "Employee not found"
        
        return employee.to_dict(), None
