"""
Export History Model
Track and validate export system usage
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app import db

class ExportHistory(db.Model):
    """Model to track export history and validation"""
    __tablename__ = 'export_history'
    
    id = Column(Integer, primary_key=True)
    export_type = Column(String(50), nullable=False, index=True)  # inventory_excel, sales_pdf, etc.
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500))  # Optional: path to stored file
    file_size = Column(BigInteger)  # File size in bytes
    
    # Request information
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=True, index=True)
    ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(Text)
    
    # Export parameters
    parameters = Column(Text)  # JSON string of export parameters
    filters = Column(Text)     # JSON string of applied filters
    
    # Processing information
    status = Column(String(20), default='pending', index=True)  # pending, processing, completed, failed
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    processing_time_ms = Column(Integer)  # Processing time in milliseconds
    
    # Error information
    error_message = Column(Text)
    error_code = Column(String(50))
    
    # Validation information
    record_count = Column(Integer)  # Number of records exported
    validation_status = Column(String(20))  # passed, failed, warning
    validation_errors = Column(Text)  # JSON string of validation errors
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship('User', backref='export_history')
    branch = relationship('Branch', backref='export_history')
    
    def __repr__(self):
        return f'<ExportHistory {self.export_type}: {self.file_name}>'
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'export_type': self.export_type,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'file_size_mb': round(self.file_size / (1024 * 1024), 2) if self.file_size else None,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'branch_id': self.branch_id,
            'branch_name': self.branch.name if self.branch else None,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'parameters': self.parameters,
            'filters': self.filters,
            'status': self.status,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'processing_time_ms': self.processing_time_ms,
            'processing_time_seconds': round(self.processing_time_ms / 1000, 2) if self.processing_time_ms else None,
            'error_message': self.error_message,
            'error_code': self.error_code,
            'record_count': self.record_count,
            'validation_status': self.validation_status,
            'validation_errors': self.validation_errors,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def create_export_record(cls, export_type, file_name, user_id, branch_id=None, 
                           file_size=None, parameters=None, filters=None, ip_address=None, 
                           user_agent=None):
        """Create a new export record"""
        export = cls(
            export_type=export_type,
            file_name=file_name,
            user_id=user_id,
            branch_id=branch_id,
            file_size=file_size,
            parameters=parameters,
            filters=filters,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        db.session.add(export)
        db.session.flush()  # Get the ID without committing
        
        return export
    
    def mark_completed(self, record_count=None, validation_status='passed', 
                      validation_errors=None, error_message=None):
        """Mark export as completed"""
        self.status = 'completed'
        self.completed_at = datetime.utcnow()
        
        if self.started_at:
            processing_time = (self.completed_at - self.started_at).total_seconds() * 1000
            self.processing_time_ms = int(processing_time)
        
        self.record_count = record_count
        self.validation_status = validation_status
        self.validation_errors = validation_errors
        
        if error_message:
            self.error_message = error_message
            self.status = 'failed'
    
    def mark_failed(self, error_message, error_code=None):
        """Mark export as failed"""
        self.status = 'failed'
        self.completed_at = datetime.utcnow()
        self.error_message = error_message
        self.error_code = error_code
        
        if self.started_at:
            processing_time = (self.completed_at - self.started_at).total_seconds() * 1000
            self.processing_time_ms = int(processing_time)
    
    @classmethod
    def get_export_statistics(cls, days=30, user_id=None, branch_id=None):
        """Get export statistics for the specified period"""
        from datetime import timedelta
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = cls.query.filter(cls.created_at >= start_date)
        
        if user_id:
            query = query.filter(cls.user_id == user_id)
        
        if branch_id:
            query = query.filter(cls.branch_id == branch_id)
        
        # Total exports
        total_exports = query.count()
        
        # Exports by type
        exports_by_type = db.session.query(
            cls.export_type,
            func.count(cls.id).label('count')
        ).filter(cls.created_at >= start_date)
        
        if user_id:
            exports_by_type = exports_by_type.filter(cls.user_id == user_id)
        
        if branch_id:
            exports_by_type = exports_by_type.filter(cls.branch_id == branch_id)
        
        exports_by_type = exports_by_type.group_by(cls.export_type).all()
        
        # Exports by status
        exports_by_status = db.session.query(
            cls.status,
            func.count(cls.id).label('count')
        ).filter(cls.created_at >= start_date)
        
        if user_id:
            exports_by_status = exports_by_status.filter(cls.user_id == user_id)
        
        if branch_id:
            exports_by_status = exports_by_status.filter(cls.branch_id == branch_id)
        
        exports_by_status = exports_by_status.group_by(cls.status).all()
        
        # Average processing time
        avg_processing_time = db.session.query(
            func.avg(cls.processing_time_ms)
        ).filter(
            and_(
                cls.created_at >= start_date,
                cls.processing_time_ms.isnot(None)
            )
        )
        
        if user_id:
            avg_processing_time = avg_processing_time.filter(cls.user_id == user_id)
        
        if branch_id:
            avg_processing_time = avg_processing_time.filter(cls.branch_id == branch_id)
        
        avg_time_result = avg_processing_time.scalar()
        
        # Total file size
        total_file_size = db.session.query(
            func.sum(cls.file_size)
        ).filter(cls.created_at >= start_date)
        
        if user_id:
            total_file_size = total_file_size.filter(cls.user_id == user_id)
        
        if branch_id:
            total_file_size = total_file_size.filter(cls.branch_id == branch_id)
        
        total_size_result = total_file_size.scalar()
        
        return {
            'period': {
                'days': days,
                'start_date': start_date.isoformat(),
                'end_date': datetime.utcnow().isoformat()
            },
            'total_exports': total_exports,
            'exports_by_type': [
                {
                    'export_type': export_type,
                    'count': count
                }
                for export_type, count in exports_by_type
            ],
            'exports_by_status': [
                {
                    'status': status,
                    'count': count
                }
                for status, count in exports_by_status
            ],
            'avg_processing_time_ms': round(avg_time_result, 2) if avg_time_result else 0,
            'total_file_size_bytes': total_size_result or 0,
            'total_file_size_mb': round((total_size_result or 0) / (1024 * 1024), 2)
        }
    
    @classmethod
    def get_recent_exports(cls, limit=50, user_id=None, branch_id=None):
        """Get recent export history"""
        query = cls.query.order_by(cls.created_at.desc())
        
        if user_id:
            query = query.filter(cls.user_id == user_id)
        
        if branch_id:
            query = query.filter(cls.branch_id == branch_id)
        
        return query.limit(limit).all()
    
    @classmethod
    def get_failed_exports(cls, days=7, user_id=None, branch_id=None):
        """Get failed exports for troubleshooting"""
        from datetime import timedelta
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = cls.query.filter(
            and_(
                cls.created_at >= start_date,
                cls.status == 'failed'
            )
        )
        
        if user_id:
            query = query.filter(cls.user_id == user_id)
        
        if branch_id:
            query = query.filter(cls.branch_id == branch_id)
        
        return query.order_by(cls.created_at.desc()).all()
    
    @classmethod
    def validate_export_integrity(cls, export_id):
        """Validate export file integrity"""
        export = cls.query.get(export_id)
        if not export:
            return None
        
        validation_errors = []
        
        # Check file size
        if export.file_size and export.file_size > 100 * 1024 * 1024:  # 100MB limit
            validation_errors.append({
                'type': 'file_size_warning',
                'message': f'Large file size: {export.file_size / (1024*1024):.2f}MB'
            })
        
        # Check processing time
        if export.processing_time_ms and export.processing_time_ms > 60000:  # 60 seconds
            validation_errors.append({
                'type': 'processing_time_warning',
                'message': f'Long processing time: {export.processing_time_ms / 1000:.2f} seconds'
            })
        
        # Check record count
        if export.record_count and export.record_count > 100000:  # 100k records
            validation_errors.append({
                'type': 'record_count_warning',
                'message': f'Large dataset: {export.record_count} records'
            })
        
        # Update validation status
        if validation_errors:
            export.validation_status = 'warning'
            export.validation_errors = str(validation_errors)
        else:
            export.validation_status = 'passed'
            export.validation_errors = None
        
        db.session.commit()
        
        return {
            'export_id': export_id,
            'validation_status': export.validation_status,
            'validation_errors': validation_errors
        }
    
    @classmethod
    def cleanup_old_exports(cls, days=90):
        """Clean up old export records"""
        from datetime import timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        deleted_count = cls.query.filter(cls.created_at < cutoff_date).delete()
        db.session.commit()
        
        return deleted_count
