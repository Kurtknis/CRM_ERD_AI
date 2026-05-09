import os
from app import create_app, db
from app.models import User, Employee
from datetime import date

app = create_app(os.getenv('FLASK_ENV', 'development'))

def init_database():
    """Initialize database and create default admin user if needed"""
    with app.app_context():
        app.logger.info("Initializing database...")
        
        # Create all tables
        db.create_all()
        app.logger.info("Database tables created/verified")
        
        # Check if any users exist
        user_count = User.query.count()
        app.logger.info(f"Current user count: {user_count}")
        
        if user_count == 0:
            app.logger.info("No users found. Creating default admin user...")
            
            try:
                # Create default admin user
                admin_user = User(
                    username='admin',
                    email='admin@burgerpos.com',
                    role='admin',
                    is_active=True
                )
                admin_user.set_password('admin123')
                db.session.add(admin_user)
                db.session.flush()
                
                # Create admin employee profile
                admin_employee = Employee(
                    user_id=admin_user.id,
                    first_name='System',
                    last_name='Administrator',
                    phone='555-0000',
                    position='System Administrator',
                    department='IT',
                    salary=75000,
                    hire_date=date.today(),
                    status='active'
                )
                db.session.add(admin_employee)
                
                db.session.commit()
                app.logger.info("✅ Default admin user created successfully!")
                app.logger.info("   Username: admin")
                app.logger.info("   Password: admin123")
                
            except Exception as e:
                app.logger.error(f"Error creating default user: {str(e)}")
                db.session.rollback()
        else:
            app.logger.info(f"Database already has {user_count} user(s)")
            
            # List all users for debugging
            users = User.query.all()
            app.logger.info("Existing users:")
            for user in users:
                app.logger.info(f"  - {user.username} ({user.role}) - Active: {user.is_active}")

if __name__ == '__main__':
    # Initialize database before starting server
    init_database()
    
    app.logger.info("=" * 60)
    app.logger.info("🍔 BurgerPOS Backend Server Starting...")
    app.logger.info("=" * 60)
    app.logger.info(f"Server: http://localhost:5000")
    app.logger.info(f"API Base: http://localhost:5000/api")
    app.logger.info(f"Health Check: http://localhost:5000/api/health")
    app.logger.info("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True)
