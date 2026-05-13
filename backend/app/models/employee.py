from app import db
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric, Date, ForeignKey
from sqlalchemy.orm import relationship

class Employee(db.Model):
    __tablename__ = 'employees'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, unique=True)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=True, index=True)
    
    # Personal information
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    phone = Column(String(20))
    address = Column(Text)
    email = Column(String(100))
    
    # Employment details
    position = Column(String(50))
    department = Column(String(50))
    employee_id = Column(String(20), unique=True)  # Employee number
    salary = Column(Numeric(15, 2))
    hire_date = Column(Date)
    termination_date = Column(Date)
    
    # Branch management
    is_branch_manager = Column(Boolean, default=False)
    managed_branches = Column(String(500))  # JSON array of branch IDs for multi-branch managers
    
    # Status and metadata
    status = Column(String(20), default='active')  # active, inactive, on_leave, terminated
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    branch = relationship('Branch', back_populates='employees')
    user = relationship('User', back_populates='employee')
    
    @property
    def full_name(self):
        """Get full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def managed_branch_ids(self):
        """Get list of managed branch IDs"""
        if not self.managed_branches:
            return []
        import json
        try:
            return json.loads(self.managed_branches)
        except:
            return []
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'phone': self.phone,
            'address': self.address,
            'email': self.email,
            'position': self.position,
            'department': self.department,
            'employee_id': self.employee_id,
            'salary': float(self.salary) if self.salary else None,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
            'termination_date': self.termination_date.isoformat() if self.termination_date else None,
            'is_branch_manager': self.is_branch_manager,
            'managed_branches': self.managed_branches,
            'managed_branch_ids': self.managed_branch_ids,
            'status': self.status,
            'username': self.user.username if self.user else None,
            'user_email': self.user.email if self.user else None,
            'role': self.user.role if self.user else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def get_by_branch(cls, branch_id, active_only=True):
        """Get employees by branch"""
        query = cls.query.filter_by(branch_id=branch_id)
        if active_only:
            query = query.filter_by(status='active')
        return query.all()
    
    @classmethod
    def get_branch_managers(cls, branch_id):
        """Get managers for a specific branch"""
        return cls.query.filter(
            cls.branch_id == branch_id,
            cls.is_branch_manager == True,
            cls.status == 'active'
        ).all()
    
    def can_manage_branch(self, branch_id):
        """Check if employee can manage a branch"""
        if self.is_branch_manager:
            return branch_id in self.managed_branch_ids or branch_id == self.branch_id
        return False
