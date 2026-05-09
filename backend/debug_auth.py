#!/usr/bin/env python3
"""
Authentication System Debugging Script
Run this to diagnose authentication issues
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User, Employee
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
import traceback

def print_section(title):
    """Print section header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def test_database_connection():
    """Test database connection"""
    print_section("1. DATABASE CONNECTION TEST")
    try:
        app = create_app('development')
        with app.app_context():
            db_uri = app.config['SQLALCHEMY_DATABASE_URI']
            print(f"✅ Database URI: {db_uri}")
            
            # Try to query
            user_count = User.query.count()
            print(f"✅ Connection successful!")
            print(f"✅ Users in database: {user_count}")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_users():
    """Test users in database"""
    print_section("2. USER VERIFICATION TEST")
    try:
        app = create_app('development')
        with app.app_context():
            users = User.query.all()
            
            if not users:
                print("⚠️  No users found in database!")
                print("   Run 'python run.py' to auto-create admin user")
                return False
            
            print(f"✅ Found {len(users)} user(s):")
            for user in users:
                print(f"\n   User ID: {user.id}")
                print(f"   Username: {user.username}")
                print(f"   Email: {user.email}")
                print(f"   Role: {user.role}")
                print(f"   Active: {user.is_active}")
                print(f"   Password Hash: {user.password_hash[:50]}...")
            
            return True
    except Exception as e:
        print(f"❌ User verification failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_password_hashing():
    """Test password hashing"""
    print_section("3. PASSWORD HASHING TEST")
    try:
        test_password = "admin123"
        
        # Test hashing
        hashed = generate_password_hash(test_password)
        print(f"✅ Password hashing works")
        print(f"   Original: {test_password}")
        print(f"   Hashed: {hashed[:50]}...")
        
        # Test verification
        is_valid = check_password_hash(hashed, test_password)
        print(f"✅ Password verification: {is_valid}")
        
        # Test wrong password
        is_invalid = check_password_hash(hashed, "wrongpassword")
        print(f"✅ Wrong password rejected: {not is_invalid}")
        
        return True
    except Exception as e:
        print(f"❌ Password hashing test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_user_password():
    """Test actual user password"""
    print_section("4. USER PASSWORD VERIFICATION TEST")
    try:
        app = create_app('development')
        with app.app_context():
            # Test admin user
            admin = User.query.filter_by(username='admin').first()
            
            if not admin:
                print("⚠️  Admin user not found!")
                print("   Run 'python run.py' to create admin user")
                return False
            
            print(f"✅ Admin user found: {admin.username}")
            
            # Test password
            test_passwords = ['admin123', 'wrongpassword']
            for pwd in test_passwords:
                is_valid = admin.check_password(pwd)
                status = "✅" if is_valid else "❌"
                print(f"{status} Password '{pwd}': {is_valid}")
            
            return True
    except Exception as e:
        print(f"❌ User password test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_jwt_token():
    """Test JWT token generation"""
    print_section("5. JWT TOKEN GENERATION TEST")
    try:
        app = create_app('development')
        with app.app_context():
            # Create test token
            token = create_access_token(
                identity=1,
                additional_claims={'role': 'admin', 'username': 'admin'}
            )
            
            print(f"✅ JWT token generated successfully")
            print(f"   Token: {token[:50]}...")
            print(f"   Length: {len(token)} characters")
            
            return True
    except Exception as e:
        print(f"❌ JWT token generation failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_login_flow():
    """Test complete login flow"""
    print_section("6. COMPLETE LOGIN FLOW TEST")
    try:
        app = create_app('development')
        with app.app_context():
            from app.services.auth_service import AuthService
            
            # Test login
            print("Testing login with admin/admin123...")
            result, error = AuthService.login('admin', 'admin123')
            
            if error:
                print(f"❌ Login failed: {error}")
                return False
            
            print(f"✅ Login successful!")
            print(f"   Access Token: {result['access_token'][:50]}...")
            print(f"   User: {result['user']['username']}")
            print(f"   Role: {result['user']['role']}")
            
            # Test wrong password
            print("\nTesting login with wrong password...")
            result, error = AuthService.login('admin', 'wrongpassword')
            
            if error:
                print(f"✅ Wrong password correctly rejected: {error}")
            else:
                print(f"❌ Wrong password was accepted!")
                return False
            
            return True
    except Exception as e:
        print(f"❌ Login flow test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_api_routes():
    """Test API routes"""
    print_section("7. API ROUTES TEST")
    try:
        app = create_app('development')
        
        print("Registered routes:")
        auth_routes = []
        for rule in app.url_map.iter_rules():
            if '/auth/' in rule.rule:
                auth_routes.append(f"   {rule.rule} [{', '.join(rule.methods - {'HEAD', 'OPTIONS'})}]")
        
        for route in sorted(auth_routes):
            print(f"✅ {route}")
        
        return True
    except Exception as e:
        print(f"❌ API routes test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def create_test_user():
    """Create test user if needed"""
    print_section("8. CREATE TEST USER (IF NEEDED)")
    try:
        app = create_app('development')
        with app.app_context():
            # Check if admin exists
            admin = User.query.filter_by(username='admin').first()
            
            if admin:
                print("✅ Admin user already exists")
                return True
            
            print("⚠️  Admin user not found. Creating...")
            
            # Create admin user
            admin = User(
                username='admin',
                email='admin@burgerpos.com',
                role='admin',
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.flush()
            
            # Create employee profile
            from datetime import date
            employee = Employee(
                user_id=admin.id,
                first_name='System',
                last_name='Administrator',
                phone='555-0000',
                position='System Administrator',
                department='IT',
                salary=75000,
                hire_date=date.today(),
                status='active'
            )
            db.session.add(employee)
            
            db.session.commit()
            
            print("✅ Admin user created successfully!")
            print("   Username: admin")
            print("   Password: admin123")
            
            return True
    except Exception as e:
        print(f"❌ Create test user failed: {str(e)}")
        print(traceback.format_exc())
        db.session.rollback()
        return False

def main():
    """Run all tests"""
    print("\n" + "🔍" * 30)
    print("  AUTHENTICATION SYSTEM DIAGNOSTIC")
    print("🔍" * 30)
    
    tests = [
        ("Database Connection", test_database_connection),
        ("User Verification", test_users),
        ("Password Hashing", test_password_hashing),
        ("User Password", test_user_password),
        ("JWT Token", test_jwt_token),
        ("Login Flow", test_login_flow),
        ("API Routes", test_api_routes),
        ("Test User Creation", create_test_user),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ Test '{name}' crashed: {str(e)}")
            results.append((name, False))
    
    # Summary
    print_section("SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Authentication system is working correctly.")
        print("\nYou can now:")
        print("1. Start backend: python run.py")
        print("2. Start frontend: cd frontend && npm run dev")
        print("3. Login with: admin / admin123")
    else:
        print("\n⚠️  Some tests failed. Please review the errors above.")
        print("\nCommon fixes:")
        print("1. Ensure PostgreSQL is running")
        print("2. Check database credentials in config.py")
        print("3. Run: python run.py (will auto-create admin user)")
        print("4. Check for error messages in the output above")

if __name__ == '__main__':
    main()
