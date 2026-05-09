# 🧪 Testing Guide - BurgerPOS System

## Quick Test Scenarios

### 1. Authentication Flow

**Test Login:**
```
1. Navigate to http://localhost:3000/login
2. Enter credentials:
   - Username: admin
   - Password: admin123
3. Click "Sign In"
4. Should redirect to Dashboard
5. Verify user info in sidebar (Admin role)
```

**Test Role-Based Access:**
```
Login as different roles and verify menu access:

Admin (admin/admin123):
✅ Dashboard, POS, Inventory, Finance, Employees, Procurement, Analytics, Audit

Cashier (cashier1/cashier123):
✅ Dashboard, POS, Inventory
❌ Finance, Employees, Procurement, Analytics, Audit

Finance (finance1/finance123):
✅ Dashboard, Finance, Analytics
❌ POS, Inventory, Employees, Procurement, Audit

Procurement (procurement1/procurement123):
✅ Dashboard, Inventory, Procurement
❌ POS, Finance, Employees, Analytics, Audit
```

### 2. POS / Sales Flow

**Complete a Sale:**
```
1. Login as cashier1/cashier123
2. Navigate to "POS / Sales"
3. Select category (e.g., "burger")
4. Click on "Classic Burger" (adds to cart)
5. Click on "Coca Cola" (adds to cart)
6. Verify cart shows:
   - Classic Burger: $8.99 × 1
   - Coca Cola: $2.49 × 1
   - Subtotal: $11.48
   - Tax (10%): $1.15
   - Total: $12.63
7. Enter customer name (optional): "John Doe"
8. Select payment method: "Cash"
9. Click "Complete Sale"
10. Should see success toast with invoice number
11. Cart should clear
12. Product stock should decrease
```

**Test Stock Validation:**
```
1. Try to add more items than available stock
2. Should see error: "Only X available in stock"
3. Cannot checkout with insufficient stock
```

**Test Empty Cart:**
```
1. Click "Complete Sale" with empty cart
2. Should see error: "Cart is empty"
```

### 3. Inventory Management

**Add New Product:**
```
1. Login as admin/admin123
2. Navigate to "Inventory"
3. Click "Add Product"
4. Fill form:
   - Name: "Spicy Burger"
   - Category: "burger"
   - SKU: "BRG-006"
   - Price: 10.99
   - Cost: 4.50
   - Stock Quantity: 30
   - Low Stock Threshold: 10
   - Description: "Spicy chicken burger"
5. Click "Create Product"
6. Should see success message
7. Product appears in table
```

**Edit Product:**
```
1. Click edit icon on any product
2. Change price to 11.99
3. Click "Update Product"
4. Should see success message
5. Price updated in table
```

**Low Stock Warning:**
```
1. Find product with stock ≤ threshold
2. Should have "Low Stock" badge
3. Should appear in Dashboard low stock alert
```

### 4. Finance Management

**Add Expense:**
```
1. Login as finance1/finance123
2. Navigate to "Finance"
3. Click "Add Expense"
4. Fill form:
   - Category: "Utilities"
   - Amount: 500.00
   - Description: "Monthly electricity bill"
5. Click "Add Expense"
6. Should see success message
7. Expense appears in transactions table
8. Summary cards update
```

**Verify Financial Summary:**
```
1. Check summary cards show:
   - Total Revenue (from sales)
   - Total Expenses (manual + procurement)
   - Gross Profit (from sales)
   - Net Profit (revenue - expenses)
2. All calculations should be accurate
```

**View Transactions:**
```
1. Transactions table shows:
   - Revenue entries (green) from sales
   - Expense entries (red) from manual expenses
   - Expense entries (red) from procurement
2. Each with date, category, description, amount
```

### 5. Procurement Flow

**Create Purchase Request:**
```
1. Login as procurement1/procurement123
2. Navigate to "Procurement"
3. Click "Create PR" (if button exists)
4. Or use API directly:
   POST /api/procurement/purchase-requests
   {
     "vendor_id": 1,
     "product_id": 1,
     "quantity": 50,
     "unit_cost": 3.00,
     "notes": "Restock classic burgers"
   }
5. PR appears with status "pending"
```

**Approve Purchase Request:**
```
1. Login as admin/admin123
2. Navigate to "Procurement"
3. Find pending PR
4. Click "Approve"
5. Should see success message
6. PR status changes to "approved"
7. Product stock increases by quantity
8. Expense transaction created
9. Inventory movement logged
```

**Reject Purchase Request:**
```
1. Find pending PR
2. Click "Reject"
3. Enter rejection reason
4. PR status changes to "rejected"
5. No stock or finance changes
```

### 6. Employee Management

**View Employees:**
```
1. Login as admin/admin123
2. Navigate to "Employees"
3. Should see list of all employees:
   - John Admin (Admin, IT)
   - Sarah Johnson (Cashier, Sales)
   - Michael Chen (Finance Manager, Finance)
   - Emily Rodriguez (Procurement Officer, Procurement)
4. Each with status badge (active/inactive)
```

### 7. Analytics & Reports

**View Top Products:**
```
1. Login as admin/admin123
2. Navigate to "Analytics"
3. Bar chart shows top selling products
4. Sorted by quantity sold
```

**View Category Breakdown:**
```
1. Pie chart shows sales by category
2. Each category with revenue amount
3. Colors: burger (red), drink (blue), side (green), dessert (orange)
```

### 8. Dashboard Overview

**Verify Dashboard Stats:**
```
1. Login as any user
2. Dashboard shows:
   - Today's Revenue & Transactions
   - Monthly Revenue & Transactions
   - Total Products & Low Stock Count
   - Active Employees
3. Sales Trend Chart (last 7 days)
4. Financial Summary (this month)
5. Low Stock Alert (if any)
```

### 9. Audit Logs

**View System Activity:**
```
1. Login as admin/admin123
2. Navigate to "Audit Logs"
3. Should see all system activities:
   - User logins/logouts
   - Sale creations
   - Product changes
   - PR approvals
4. Each with timestamp, user, action, entity, description
```

## API Testing with cURL

### Login
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### Create Sale
```bash
curl -X POST http://localhost:5000/api/sales/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "items": [
      {"product_id": 1, "quantity": 2},
      {"product_id": 6, "quantity": 1}
    ],
    "customer_name": "Test Customer",
    "payment_method": "cash"
  }'
```

### Get Products
```bash
curl -X GET http://localhost:5000/api/inventory/products \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Dashboard Stats
```bash
curl -X GET http://localhost:5000/api/dashboard/stats \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Database Verification

### Check Sale Created
```sql
SELECT * FROM sales ORDER BY created_at DESC LIMIT 1;
SELECT * FROM sale_items WHERE sale_id = (SELECT id FROM sales ORDER BY created_at DESC LIMIT 1);
```

### Check Stock Reduced
```sql
SELECT name, stock_quantity FROM products WHERE id = 1;
```

### Check Finance Transaction
```sql
SELECT * FROM finance_transactions ORDER BY created_at DESC LIMIT 5;
```

### Check Inventory Movement
```sql
SELECT * FROM inventory_movements ORDER BY created_at DESC LIMIT 5;
```

### Check Audit Log
```sql
SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 10;
```

## Expected Behaviors

### Sale Transaction
1. ✅ Invoice number generated (INV-YYYYMMDD-####)
2. ✅ Stock reduced for all items
3. ✅ Revenue transaction created
4. ✅ Profit transaction created
5. ✅ Inventory movements logged
6. ✅ Audit log entry created
7. ✅ All in single database transaction

### Procurement Approval
1. ✅ PR status updated to "approved"
2. ✅ Stock increased by quantity
3. ✅ Expense transaction created
4. ✅ Inventory movement logged
5. ✅ Audit log entry created
6. ✅ All in single database transaction

### Stock Validation
1. ✅ Cannot sell more than available
2. ✅ Low stock warning when ≤ threshold
3. ✅ Stock updates are atomic

### Financial Calculations
1. ✅ Subtotal = Σ(price × quantity)
2. ✅ Tax = Subtotal × 0.10
3. ✅ Grand Total = Subtotal + Tax
4. ✅ Profit = Subtotal - Σ(cost × quantity)
5. ✅ All calculations server-side

## Common Issues & Solutions

### Issue: "Database connection failed"
**Solution:**
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env
- Verify database exists: `CREATE DATABASE burger_pos;`

### Issue: "401 Unauthorized"
**Solution:**
- Token expired, login again
- Check Authorization header format: `Bearer TOKEN`

### Issue: "Product not found"
**Solution:**
- Run seed_data.py to populate database
- Check product ID exists

### Issue: "Insufficient stock"
**Solution:**
- This is expected behavior
- Add stock via procurement or update product

### Issue: "Port already in use"
**Solution:**
- Backend: Change port in run.py
- Frontend: Change port in vite.config.js

## Performance Testing

### Load Test Scenarios
```
1. Create 100 sales simultaneously
2. Query 1000 products
3. Generate monthly report with 10,000 transactions
4. Bulk import 500 products
```

### Expected Response Times
- Login: < 500ms
- Create Sale: < 1s
- Get Products: < 300ms
- Dashboard Stats: < 800ms
- Analytics: < 1s

## Security Testing

### Test Cases
1. ✅ Cannot access protected routes without token
2. ✅ Cannot access routes without proper role
3. ✅ SQL injection prevented (use SQLAlchemy)
4. ✅ XSS prevented (React escapes by default)
5. ✅ CSRF not applicable (stateless JWT)
6. ✅ Password hashing (Werkzeug)

## Integration Testing

### End-to-End Scenarios
1. **Complete Business Day:**
   - Login as cashier
   - Process 10 sales
   - Check inventory reduced
   - Login as finance
   - Verify revenue recorded
   - Login as admin
   - Check audit logs

2. **Procurement Cycle:**
   - Login as procurement
   - Create purchase request
   - Login as admin
   - Approve request
   - Verify stock increased
   - Verify expense recorded

3. **Multi-User Scenario:**
   - Multiple cashiers selling simultaneously
   - Finance adding expenses
   - Procurement creating requests
   - Admin monitoring dashboard

## Automated Testing (Future)

### Backend Tests (pytest)
```python
def test_create_sale():
    # Test sale creation
    pass

def test_stock_reduction():
    # Test inventory reduction
    pass

def test_financial_calculations():
    # Test profit calculations
    pass
```

### Frontend Tests (Jest + React Testing Library)
```javascript
test('renders login page', () => {
  // Test component rendering
});

test('adds item to cart', () => {
  // Test cart functionality
});
```

## Success Criteria

✅ All user roles can login
✅ Sales process completes successfully
✅ Stock updates automatically
✅ Financial calculations are accurate
✅ Procurement workflow functions
✅ Analytics display correctly
✅ Audit logs capture all actions
✅ No console errors
✅ Responsive UI works on mobile
✅ All API endpoints return correct data

## Test Checklist

- [ ] Authentication works for all roles
- [ ] POS completes sales successfully
- [ ] Inventory updates automatically
- [ ] Finance tracks revenue/expenses
- [ ] Procurement approval workflow
- [ ] Employee management CRUD
- [ ] Analytics charts display
- [ ] Audit logs record actions
- [ ] Dashboard shows accurate stats
- [ ] Low stock warnings appear
- [ ] Invoice numbers generate correctly
- [ ] Role-based access enforced
- [ ] Error messages display properly
- [ ] Loading states show correctly
- [ ] Mobile responsive design works
