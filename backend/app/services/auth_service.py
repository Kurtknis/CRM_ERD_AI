from app import db
from app.models import User, Employee, AuditLog
from flask_jwt_extended import create_access_token, create_refresh_token
from flask import current_app
from datetime import datetime
import traceback

class AuthService:
    """Authentication service layer with enhanced error handling"""
    
    @staticmethod
    def login(username, password, ip_address=None, user_agent=None):
        """Authenticate user and return tokens"""
        try:
            current_app.logger.info(f"AuthService.login called for username: {username}")
            
            # Query user
            user = User.query.filter_by(username=username).first()
            
            if not user:
                current_app.logger.warning(f"User not found: {username}")
                return None, "Invalid username or password"
            
            current_app.logger.info(f"User found: {user.username}, checking password...")
            
            # Check password
            if not user.check_password(password):
                current_app.logger.warning(f"Invalid password for user: {username}")
                return None, "Invalid username or password"
            
            current_app.logger.info(f"Password valid for user: {username}")
            
            # Check if active
            if not user.is_active:
                current_app.logger.warning(f"Inactive account: {username}")
                return None, "Account is inactive"
            
            # Create tokens - identity MUST be a string for Flask-JWT-Extended 4.x stability
            current_app.logger.info(f"Creating JWT tokens for user: {username} (id={user.id})")
            identity_str = str(user.id)
            access_token = create_access_token(
                identity=identity_str,
                additional_claims={'role': user.role, 'username': user.username}
            )
            refresh_token = create_refresh_token(identity=identity_str)
            
            # Log authentication (try-catch to prevent login failure if audit fails)
            try:
                audit_log = AuditLog(
                    user_id=user.id,
                    action='login',
                    module='auth',
                    entity_type='auth',
                    description=f"User {user.username} logged in",
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                db.session.add(audit_log)
                db.session.commit()
                current_app.logger.info(f"Audit log created for user: {username}")
            except Exception as audit_error:
                current_app.logger.error(f"Audit log failed but continuing: {str(audit_error)}")
                db.session.rollback()
            
            result = {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': user.to_dict()
            }
            
            current_app.logger.info(f"Login successful for user: {username}")
            return result, None
            
        except Exception as e:
            current_app.logger.error(f"Login error: {str(e)}")
            current_app.logger.error(traceback.format_exc())
            db.session.rollback()
            return None, f"Login failed: {str(e)}"
    
    @staticmethod
    def register(username, email, password, role='cashier'):
        """Register new user"""
        try:
            # Check if user exists
            if User.query.filter_by(username=username).first():
                return None, "Username already exists"
            
            if User.query.filter_by(email=email).first():
                return None, "Email already exists"
            
            # Create user
            user = User(username=username, email=email, role=role)
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            current_app.logger.info(f"User registered: {username}")
            return user.to_dict(), None
            
        except Exception as e:
            current_app.logger.error(f"Register error: {str(e)}")
            db.session.rollback()
            return None, str(e)
    
    @staticmethod
    def logout(user_id, ip_address=None, user_agent=None):
        """Log user logout"""
        try:
            user = User.query.get(user_id)
            if user:
                audit_log = AuditLog(
                    user_id=user_id,
                    action='logout',
                    module='auth',
                    entity_type='auth',
                    description=f"User {user.username} logged out",
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                db.session.add(audit_log)
                db.session.commit()
            
            return True, None
            
        except Exception as e:
            current_app.logger.error(f"Logout error: {str(e)}")
            db.session.rollback()
            return True, None  # Don't fail logout even if audit fails
