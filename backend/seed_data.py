"""Seed database with initial data"""
from app import create_app, db
from app.models import User, Employee, Product, Vendor
from datetime import datetime, date

def seed_database():
    """Seed the database with initial data"""
    app = create_app('development')
    
    with app.app_context():
        # Clear existing data
        print("Clearing existing data...")
        db.drop_all()
        db.create_all()
        
        # Create users
        print("Creating users...")
        admin_user = User(username='admin', email='admin@burgerpos.com', role='admin', is_active=True)
        admin_user.set_password('admin123')
        
        cashier_user = User(username='cashier1', email='cashier1@burgerpos.com', role='cashier', is_active=True)
        cashier_user.set_password('cashier123')
        
        finance_user = User(username='finance1', email='finance1@burgerpos.com', role='finance', is_active=True)
        finance_user.set_password('finance123')
        
        procurement_user = User(username='procurement1', email='procurement1@burgerpos.com', role='procurement', is_active=True)
        procurement_user.set_password('procurement123')
        
        db.session.add_all([admin_user, cashier_user, finance_user, procurement_user])
        db.session.commit()
        
        # Create employees
        print("Creating employees...")
        admin_employee = Employee(
            user_id=admin_user.id,
            first_name='John',
            last_name='Admin',
            phone='555-0001',
            position='System Administrator',
            department='IT',
            salary=75000,
            hire_date=date(2023, 1, 1),
            status='active'
        )
        
        cashier_employee = Employee(
            user_id=cashier_user.id,
            first_name='Sarah',
            last_name='Johnson',
            phone='555-0002',
            position='Cashier',
            department='Sales',
            salary=35000,
            hire_date=date(2023, 6, 15),
            status='active'
        )
        
        finance_employee = Employee(
            user_id=finance_user.id,
            first_name='Michael',
            last_name='Chen',
            phone='555-0003',
            position='Finance Manager',
            department='Finance',
            salary=65000,
            hire_date=date(2023, 3, 1),
            status='active'
        )
        
        procurement_employee = Employee(
            user_id=procurement_user.id,
            first_name='Emily',
            last_name='Rodriguez',
            phone='555-0004',
            position='Procurement Officer',
            department='Procurement',
            salary=50000,
            hire_date=date(2023, 4, 10),
            status='active'
        )
        
        db.session.add_all([admin_employee, cashier_employee, finance_employee, procurement_employee])
        db.session.commit()
        
        # Create products
        print("Creating products...")
        products = [
            # Burgers
            Product(name='Classic Burger', description='Beef patty with lettuce, tomato, onion', 
                   category='burger', sku='BRG-001', price=8.99, cost=3.50, stock_quantity=50, low_stock_threshold=10),
            Product(name='Cheese Burger', description='Classic burger with cheese', 
                   category='burger', sku='BRG-002', price=9.99, cost=4.00, stock_quantity=45, low_stock_threshold=10),
            Product(name='Double Burger', description='Two beef patties with all toppings', 
                   category='burger', sku='BRG-003', price=12.99, cost=5.50, stock_quantity=40, low_stock_threshold=10),
            Product(name='Bacon Burger', description='Burger with crispy bacon', 
                   category='burger', sku='BRG-004', price=11.99, cost=5.00, stock_quantity=35, low_stock_threshold=10),
            Product(name='Veggie Burger', description='Plant-based patty with veggies', 
                   category='burger', sku='BRG-005', price=9.99, cost=4.50, stock_quantity=30, low_stock_threshold=10),
            
            # Drinks
            Product(name='Coca Cola', description='Classic Coke 16oz', 
                   category='drink', sku='DRK-001', price=2.49, cost=0.80, stock_quantity=100, low_stock_threshold=20),
            Product(name='Sprite', description='Lemon-lime soda 16oz', 
                   category='drink', sku='DRK-002', price=2.49, cost=0.80, stock_quantity=100, low_stock_threshold=20),
            Product(name='Orange Juice', description='Fresh orange juice 12oz', 
                   category='drink', sku='DRK-003', price=3.49, cost=1.20, stock_quantity=60, low_stock_threshold=15),
            Product(name='Iced Tea', description='Sweet iced tea 16oz', 
                   category='drink', sku='DRK-004', price=2.99, cost=0.90, stock_quantity=80, low_stock_threshold=20),
            Product(name='Milkshake', description='Vanilla milkshake 16oz', 
                   category='drink', sku='DRK-005', price=4.99, cost=1.80, stock_quantity=40, low_stock_threshold=10),
            
            # Sides
            Product(name='French Fries', description='Crispy golden fries', 
                   category='side', sku='SID-001', price=3.99, cost=1.20, stock_quantity=70, low_stock_threshold=15),
            Product(name='Onion Rings', description='Breaded onion rings', 
                   category='side', sku='SID-002', price=4.49, cost=1.50, stock_quantity=50, low_stock_threshold=15),
            Product(name='Chicken Nuggets', description='6 piece chicken nuggets', 
                   category='side', sku='SID-003', price=5.99, cost=2.20, stock_quantity=60, low_stock_threshold=15),
            Product(name='Mozzarella Sticks', description='5 piece mozzarella sticks', 
                   category='side', sku='SID-004', price=5.49, cost=2.00, stock_quantity=45, low_stock_threshold=10),
            
            # Desserts
            Product(name='Apple Pie', description='Warm apple pie', 
                   category='dessert', sku='DST-001', price=3.49, cost=1.30, stock_quantity=40, low_stock_threshold=10),
            Product(name='Ice Cream Sundae', description='Vanilla ice cream with toppings', 
                   category='dessert', sku='DST-002', price=4.49, cost=1.60, stock_quantity=35, low_stock_threshold=10),
            Product(name='Chocolate Brownie', description='Fudge brownie', 
                   category='dessert', sku='DST-003', price=3.99, cost=1.40, stock_quantity=30, low_stock_threshold=10),
        ]
        
        db.session.add_all(products)
        db.session.commit()
        
        # Create vendors
        print("Creating vendors...")
        vendors = [
            Vendor(name='Fresh Foods Supplier', contact_person='David Smith', 
                  email='david@freshfoods.com', phone='555-1001', 
                  address='123 Supply St, Food City'),
            Vendor(name='Beverage Distributors Inc', contact_person='Lisa Wong', 
                  email='lisa@beveragedist.com', phone='555-1002', 
                  address='456 Drink Ave, Beverage Town'),
            Vendor(name='Quality Meats Co', contact_person='Robert Brown', 
                  email='robert@qualitymeats.com', phone='555-1003', 
                  address='789 Meat Rd, Butcher City'),
        ]
        
        db.session.add_all(vendors)
        db.session.commit()
        
        print("✅ Database seeded successfully!")
        print("\n=== Login Credentials ===")
        print("Admin: username=admin, password=admin123")
        print("Cashier: username=cashier1, password=cashier123")
        print("Finance: username=finance1, password=finance123")
        print("Procurement: username=procurement1, password=procurement123")

if __name__ == '__main__':
    seed_database()
