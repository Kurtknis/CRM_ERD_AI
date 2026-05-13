"""
Multi-Branch Validation Tests
Tests for branch isolation, data separation, and cross-branch functionality
"""

import pytest
import unittest
from datetime import datetime, timedelta
from app import create_app, db
from app.models.branch import Branch
from app.models.user import User
from app.models.employee import Employee
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.models.inventory_movement import InventoryMovement
from app.models import PurchaseRequest
from app.models.stock_transfer import StockTransfer
from app.models.finance import FinanceTransaction

class BranchIsolationTests(unittest.TestCase):
    """Test suite for multi-branch data isolation and validation"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = create_app('testing')
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app_context = self.app.app_context()
        self.app_context.push()
        
        db.create_all()
        
        # Create test branches
        self.branch1 = Branch(
            name='Branch 1',
            code='BR001',
            address='Address 1',
            phone='123-456-7890',
            is_main_branch=True
        )
        self.branch2 = Branch(
            name='Branch 2', 
            code='BR002',
            address='Address 2',
            phone='098-765-4321',
            is_main_branch=False
        )
        
        db.session.add(self.branch1)
        db.session.add(self.branch2)
        db.session.commit()
        
        # Create test users
        self.user1 = User(
            username='user1',
            email='user1@test.com',
            role='admin',
            is_active=True
        )
        self.user2 = User(
            username='user2',
            email='user2@test.com',
            role='manager',
            is_active=True
        )
        
        self.user1.set_password('password')
        self.user2.set_password('password')
        
        db.session.add(self.user1)
        db.session.add(self.user2)
        db.session.commit()
        
        # Create test employees
        self.employee1 = Employee(
            user_id=self.user1.id,
            branch_id=self.branch1.id,
            first_name='Test',
            last_name='User1',
            position='Manager',
            department='Operations'
        )
        self.employee2 = Employee(
            user_id=self.user2.id,
            branch_id=self.branch2.id,
            first_name='Test',
            last_name='User2',
            position='Manager',
            department='Operations'
        )
        
        db.session.add(self.employee1)
        db.session.add(self.employee2)
        db.session.commit()
        
        # Create test products for each branch
        self.product1 = Product(
            name='Product 1',
            sku='P001',
            category='Food',
            price=10000,
            cost=7000,
            stock_quantity=50,
            branch_id=self.branch1.id
        )
        self.product2 = Product(
            name='Product 2',
            sku='P002',
            category='Food',
            price=15000,
            cost=10000,
            stock_quantity=30,
            branch_id=self.branch2.id
        )
        
        db.session.add(self.product1)
        db.session.add(self.product2)
        db.session.commit()
    
    def tearDown(self):
        """Clean up test environment"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_branch_product_isolation(self):
        """Test that products are properly isolated by branch"""
        # Test that branch 1 can only see its own products
        branch1_products = Product.query.filter_by(branch_id=self.branch1.id).all()
        branch2_products = Product.query.filter_by(branch_id=self.branch2.id).all()
        
        self.assertEqual(len(branch1_products), 1)
        self.assertEqual(len(branch2_products), 1)
        self.assertEqual(branch1_products[0].id, self.product1.id)
        self.assertEqual(branch2_products[0].id, self.product2.id)
        
        # Test cross-branch access prevention
        all_products = Product.query.all()
        self.assertEqual(len(all_products), 2)
        
        # Verify branch-specific queries
        branch1_product_ids = [p.id for p in branch1_products]
        branch2_product_ids = [p.id for p in branch2_products]
        
        self.assertNotIn(self.product2.id, branch1_product_ids)
        self.assertNotIn(self.product1.id, branch2_product_ids)
    
    def test_branch_employee_isolation(self):
        """Test that employees are properly isolated by branch"""
        # Test branch-specific employee queries
        branch1_employees = Employee.query.filter_by(branch_id=self.branch1.id).all()
        branch2_employees = Employee.query.filter_by(branch_id=self.branch2.id).all()
        
        self.assertEqual(len(branch1_employees), 1)
        self.assertEqual(len(branch2_employees), 1)
        self.assertEqual(branch1_employees[0].id, self.employee1.id)
        self.assertEqual(branch2_employees[0].id, self.employee2.id)
    
    def test_branch_sales_isolation(self):
        """Test that sales are properly isolated by branch"""
        # Create sales for each branch
        sale1 = Sale(
            invoice_number='INV001',
            branch_id=self.branch1.id,
            customer_name='Customer 1',
            subtotal=10000,
            tax_amount=1000,
            grand_total=11000,
            payment_method='cash',
            status='completed',
            cashier_id=self.user1.id
        )
        
        sale2 = Sale(
            invoice_number='INV002',
            branch_id=self.branch2.id,
            customer_name='Customer 2',
            subtotal=15000,
            tax_amount=1500,
            grand_total=16500,
            payment_method='card',
            status='completed',
            cashier_id=self.user2.id
        )
        
        db.session.add(sale1)
        db.session.add(sale2)
        db.session.commit()
        
        # Test branch-specific sales queries
        branch1_sales = Sale.query.filter_by(branch_id=self.branch1.id).all()
        branch2_sales = Sale.query.filter_by(branch_id=self.branch2.id).all()
        
        self.assertEqual(len(branch1_sales), 1)
        self.assertEqual(len(branch2_sales), 1)
        self.assertEqual(branch1_sales[0].invoice_number, 'INV001')
        self.assertEqual(branch2_sales[0].invoice_number, 'INV002')
    
    def test_branch_inventory_isolation(self):
        """Test that inventory movements are properly isolated by branch"""
        # Create inventory movements for each branch
        movement1 = InventoryMovement(
            branch_id=self.branch1.id,
            product_id=self.product1.id,
            movement_type='adjustment',
            quantity=10,
            previous_quantity=50,
            new_quantity=60,
            unit_cost=7000,
            notes='Test adjustment branch 1'
        )
        
        movement2 = InventoryMovement(
            branch_id=self.branch2.id,
            product_id=self.product2.id,
            movement_type='adjustment',
            quantity=-5,
            previous_quantity=30,
            new_quantity=25,
            unit_cost=10000,
            notes='Test adjustment branch 2'
        )
        
        db.session.add(movement1)
        db.session.add(movement2)
        db.session.commit()
        
        # Test branch-specific inventory queries
        branch1_movements = InventoryMovement.query.filter_by(branch_id=self.branch1.id).all()
        branch2_movements = InventoryMovement.query.filter_by(branch_id=self.branch2.id).all()
        
        self.assertEqual(len(branch1_movements), 1)
        self.assertEqual(len(branch2_movements), 1)
        self.assertEqual(branch1_movements[0].quantity, 10)
        self.assertEqual(branch2_movements[0].quantity, -5)
    
    def test_branch_procurement_isolation(self):
        """Test that procurement requests are properly isolated by branch"""
        # Create procurement requests for each branch
        pr1 = PurchaseRequest(
            pr_number='PR001',
            branch_id=self.branch1.id,
            title='Procurement Request 1',
            status='pending',
            requested_by=self.user1.id,
            estimated_total=100000
        )
        
        pr2 = PurchaseRequest(
            pr_number='PR002',
            branch_id=self.branch2.id,
            title='Procurement Request 2',
            status='pending',
            requested_by=self.user2.id,
            estimated_total=150000
        )
        
        db.session.add(pr1)
        db.session.add(pr2)
        db.session.commit()
        
        # Test branch-specific procurement queries
        branch1_prs = PurchaseRequest.query.filter_by(branch_id=self.branch1.id).all()
        branch2_prs = PurchaseRequest.query.filter_by(branch_id=self.branch2.id).all()
        
        self.assertEqual(len(branch1_prs), 1)
        self.assertEqual(len(branch2_prs), 1)
        self.assertEqual(branch1_prs[0].pr_number, 'PR001')
        self.assertEqual(branch2_prs[0].pr_number, 'PR002')
    
    def test_branch_finance_isolation(self):
        """Test that finance transactions are properly isolated by branch"""
        # Create finance transactions for each branch
        transaction1 = FinanceTransaction(
            branch_id=self.branch1.id,
            transaction_type='expense',
            category='utilities',
            amount=50000,
            description='Utilities payment branch 1',
            transaction_date=datetime.utcnow()
        )
        
        transaction2 = FinanceTransaction(
            branch_id=self.branch2.id,
            transaction_type='expense',
            category='rent',
            amount=100000,
            description='Rent payment branch 2',
            transaction_date=datetime.utcnow()
        )
        
        db.session.add(transaction1)
        db.session.add(transaction2)
        db.session.commit()
        
        # Test branch-specific finance queries
        branch1_transactions = FinanceTransaction.query.filter_by(branch_id=self.branch1.id).all()
        branch2_transactions = FinanceTransaction.query.filter_by(branch_id=self.branch2.id).all()
        
        self.assertEqual(len(branch1_transactions), 1)
        self.assertEqual(len(branch2_transactions), 1)
        self.assertEqual(branch1_transactions[0].category, 'utilities')
        self.assertEqual(branch2_transactions[0].category, 'rent')
    
    def test_stock_transfer_workflow(self):
        """Test stock transfer workflow between branches"""
        # Create stock transfer
        transfer = StockTransfer(
            transfer_number='ST001',
            from_branch_id=self.branch1.id,
            to_branch_id=self.branch2.id,
            status='pending',
            requested_by=self.user1.id,
            notes='Test transfer from branch 1 to branch 2'
        )
        
        db.session.add(transfer)
        db.session.commit()
        
        # Verify transfer creation
        self.assertEqual(transfer.from_branch_id, self.branch1.id)
        self.assertEqual(transfer.to_branch_id, self.branch2.id)
        self.assertEqual(transfer.status, 'pending')
        
        # Test transfer approval
        transfer.status = 'approved'
        transfer.approved_by = self.user1.id
        transfer.approved_at = datetime.utcnow()
        
        db.session.commit()
        
        # Test transfer completion
        transfer.status = 'completed'
        transfer.received_by = self.user2.id
        transfer.received_at = datetime.utcnow()
        
        db.session.commit()
        
        # Verify final state
        updated_transfer = StockTransfer.query.get(transfer.id)
        self.assertEqual(updated_transfer.status, 'completed')
        self.assertEqual(updated_transfer.approved_by, self.user1.id)
        self.assertEqual(updated_transfer.received_by, self.user2.id)
    
    def test_branch_analytics_isolation(self):
        """Test that analytics are properly isolated by branch"""
        # Create test data for analytics
        # Sales data
        for i in range(5):
            sale = Sale(
                invoice_number=f'INV{i:03d}',
                branch_id=self.branch1.id,
                customer_name=f'Customer {i}',
                subtotal=10000 * (i + 1),
                tax_amount=1000 * (i + 1),
                grand_total=11000 * (i + 1),
                payment_method='cash',
                status='completed',
                cashier_id=self.user1.id,
                created_at=datetime.utcnow() - timedelta(days=i)
            )
            db.session.add(sale)
        
        for i in range(3):
            sale = Sale(
                invoice_number=f'INV2{i:03d}',
                branch_id=self.branch2.id,
                customer_name=f'Customer {i}',
                subtotal=15000 * (i + 1),
                tax_amount=1500 * (i + 1),
                grand_total=16500 * (i + 1),
                payment_method='card',
                status='completed',
                cashier_id=self.user2.id,
                created_at=datetime.utcnow() - timedelta(days=i)
            )
            db.session.add(sale)
        
        db.session.commit()
        
        # Test branch-specific analytics
        branch1_sales = Sale.query.filter_by(branch_id=self.branch1.id).all()
        branch2_sales = Sale.query.filter_by(branch_id=self.branch2.id).all()
        
        branch1_total = sum(sale.grand_total for sale in branch1_sales)
        branch2_total = sum(sale.grand_total for sale in branch2_sales)
        
        # Verify analytics isolation
        self.assertEqual(len(branch1_sales), 5)
        self.assertEqual(len(branch2_sales), 3)
        self.assertNotEqual(branch1_total, branch2_total)
        
        # Test that each branch only sees its own data
        branch1_revenue = db.session.query(
            db.func.sum(Sale.grand_total)
        ).filter_by(branch_id=self.branch1.id).scalar()
        branch2_revenue = db.session.query(
            db.func.sum(Sale.grand_total)
        ).filter_by(branch_id=self.branch2.id).scalar()
        
        self.assertEqual(branch1_revenue, branch1_total)
        self.assertEqual(branch2_revenue, branch2_total)
    
    def test_cross_branch_data_leak_prevention(self):
        """Test that cross-branch data leaks are prevented"""
        # Test that a user from branch 1 cannot access branch 2 data
        # This simulates the access control logic
        
        # Create additional test data
        branch2_only_product = Product(
            name='Branch 2 Only Product',
            sku='B2_ONLY',
            category='Food',
            price=20000,
            cost=15000,
            stock_quantity=20,
            branch_id=self.branch2.id
        )
        db.session.add(branch2_only_product)
        db.session.commit()
        
        # Test that branch 1 queries don't return branch 2 data
        branch1_products = Product.query.filter_by(branch_id=self.branch1.id).all()
        branch1_product_names = [p.name for p in branch1_products]
        
        self.assertNotIn('Branch 2 Only Product', branch1_product_names)
        self.assertEqual(len(branch1_products), 1)  # Only the original product
        
        # Test that branch 2 queries don't return branch 1 data
        branch2_products = Product.query.filter_by(branch_id=self.branch2.id).all()
        branch2_product_names = [p.name for p in branch2_products]
        
        self.assertNotIn('Product 1', branch2_product_names)
        self.assertEqual(len(branch2_products), 2)  # Original + new product

class BranchWorkflowTests(unittest.TestCase):
    """Test suite for branch-specific workflows"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = create_app('testing')
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app_context = self.app.app_context()
        self.app_context.push()
        
        db.create_all()
        
        # Create test branches
        self.branch1 = Branch(
            name='Main Branch',
            code='MAIN',
            address='Main Address',
            phone='123-456-7890',
            is_main_branch=True
        )
        self.branch2 = Branch(
            name='Secondary Branch',
            code='SECOND',
            address='Secondary Address',
            phone='098-765-4321',
            is_main_branch=False
        )
        
        db.session.add(self.branch1)
        db.session.add(self.branch2)
        db.session.commit()
    
    def tearDown(self):
        """Clean up test environment"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_branch_hierarchy(self):
        """Test branch hierarchy and main branch logic"""
        # Test main branch identification
        main_branches = Branch.query.filter_by(is_main_branch=True).all()
        secondary_branches = Branch.query.filter_by(is_main_branch=False).all()
        
        self.assertEqual(len(main_branches), 1)
        self.assertEqual(len(secondary_branches), 1)
        self.assertEqual(main_branches[0].code, 'MAIN')
        self.assertEqual(secondary_branches[0].code, 'SECOND')
    
    def test_branch_transfer_permissions(self):
        """Test that only authorized users can create transfers"""
        # This would typically involve testing the permission logic
        # For now, we test the data model constraints
        
        # Test that transfers must have different from and to branches
        with self.assertRaises(Exception):
            invalid_transfer = StockTransfer(
                transfer_number='INVALID',
                from_branch_id=self.branch1.id,
                to_branch_id=self.branch1.id,  # Same branch - should be invalid
                status='pending',
                requested_by=1
            )
            db.session.add(invalid_transfer)
            db.session.commit()
    
    def test_branch_financial_separation(self):
        """Test that financial data is properly separated by branch"""
        # Create finance transactions for each branch
        transaction1 = FinanceTransaction(
            branch_id=self.branch1.id,
            transaction_type='expense',
            category='utilities',
            amount=50000,
            description='Branch 1 utilities',
            transaction_date=datetime.utcnow()
        )
        
        transaction2 = FinanceTransaction(
            branch_id=self.branch2.id,
            transaction_type='revenue',
            category='sales',
            amount=100000,
            description='Branch 2 sales',
            transaction_date=datetime.utcnow()
        )
        
        db.session.add(transaction1)
        db.session.add(transaction2)
        db.session.commit()
        
        # Test financial separation
        branch1_expenses = FinanceTransaction.query.filter_by(
            branch_id=self.branch1.id,
            transaction_type='expense'
        ).all()
        
        branch2_revenue = FinanceTransaction.query.filter_by(
            branch_id=self.branch2.id,
            transaction_type='revenue'
        ).all()
        
        self.assertEqual(len(branch1_expenses), 1)
        self.assertEqual(len(branch2_revenue), 1)
        self.assertEqual(branch1_expenses[0].amount, 50000)
        self.assertEqual(branch2_revenue[0].amount, 100000)

if __name__ == '__main__':
    unittest.main()
