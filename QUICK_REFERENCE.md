# 🚀 Quick Reference Card - BurgerPOS

## 📦 Installation (5 Minutes)

### 1. Database
```bash
# Create database
createdb burger_pos
```

### 2. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
python seed_data.py
python run.py
```
**Runs on:** http://localhost:5000

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
**Runs on:** http://localhost:3000

## 🔑 Login Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | admin123 |
| Cashier | cashier1 | cashier123 |
| Finance | finance1 | finance123 |
| Procurement | procurement1 | procurement123 |

## 📱 Main Features

### 1. POS (Cashier)
- Add items to cart
- Automatic calculations
- Complete checkout
- Generate invoice

### 2. Inventory (Admin/Cashier)
- Add/Edit products
- Track stock levels
- Low stock alerts
- Movement history

### 3. Finance (Finance)
- Track revenue
- Add expenses
- View profit
- Monthly reports

### 4. Procurement (Procurement)
- Create purchase requests
- Admin approves
- Auto stock update
- Expense tracking

### 5. Analytics (Admin/Finance)
- Top products chart
- Category breakdown
- Sales trends
- KPI dashboard

## 🔄 Quick Workflows

### Complete a Sale
```
1. Login as cashier
2. Go to POS
3. Click products to add
4. Enter customer name (optional)
5. Select payment method
6. Click "Complete Sale"
✅ Invoice generated, stock reduced, revenue recorded
```

### Add Product
```
1. Login as admin
2. Go to Inventory
3. Click "Add Product"
4. Fill form (name, SKU, price, cost, stock)
5. Click "Create Product"
✅ Product added to inventory
```

### Approve Purchase Request
```
1. Login as admin
2. Go to Procurement
3. Find pending PR
4. Click "Approve"
✅ Stock increased, expense recorded
```

## 🗄️ Database Tables

- **users** - Authentication
- **employees** - Profiles
- **products** - Inventory
- **sales** - Transactions
- **sale_items** - Line items
- **finance_transactions** - Money tracking
- **purchase_requests** - Procurement
- **vendors** - Suppliers
- **inventory_movements** - Stock history
- **audit_logs** - Activity tracking

## 🌐 Key API Endpoints

```
POST   /api/auth/login
GET    /api/dashboard/stats
POST   /api/sales/
GET    /api/inventory/products
POST   /api/inventory/products
GET    /api/finance/summary
POST   /api/finance/expenses
GET    /api/employees/
POST   /api/procurement/purchase-requests
POST   /api/procurement/purchase-requests/:id/approve
GET    /api/analytics/top-products
GET    /api/audit/logs
```

## 🎯 Role Permissions

| Feature | Admin | Cashier | Finance | Procurement |
|---------|-------|---------|---------|-------------|
| Dashboard | ✅ | ✅ | ✅ | ✅ |
| POS | ✅ | ✅ | ❌ | ❌ |
| Inventory | ✅ | ✅ | ❌ | ✅ |
| Finance | ✅ | ❌ | ✅ | ❌ |
| Employees | ✅ | ❌ | ❌ | ❌ |
| Procurement | ✅ | ❌ | ❌ | ✅ |
| Analytics | ✅ | ❌ | ✅ | ❌ |
| Audit | ✅ | ❌ | ❌ | ❌ |

## 💡 Key Concepts

### Automatic Calculations
- **Subtotal** = Σ(price × quantity)
- **Tax** = Subtotal × 0.10
- **Grand Total** = Subtotal + Tax
- **Profit** = Subtotal - Σ(cost × quantity)

### Invoice Format
- **Pattern**: INV-YYYYMMDD-####
- **Example**: INV-20260508-0001

### PR Number Format
- **Pattern**: PR-YYYYMMDD-####
- **Example**: PR-20260508-0001

## 🔧 Troubleshooting

### Database Error
```bash
# Check PostgreSQL is running
# Verify DATABASE_URL in backend/.env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/burger_pos
```

### Port in Use
```bash
# Backend: Change port in backend/run.py
app.run(port=5001)

# Frontend: Change port in frontend/vite.config.js
server: { port: 3001 }
```

### Module Not Found
```bash
# Backend
cd backend
venv\Scripts\activate
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

## 📊 Sample Data

After running `seed_data.py`:
- **4 Users** (admin, cashier, finance, procurement)
- **4 Employees** (profiles for each user)
- **17 Products** (burgers, drinks, sides, desserts)
- **3 Vendors** (suppliers)

## 🎨 UI Components

### Pages
1. Login
2. Dashboard
3. POS
4. Inventory
5. Finance
6. Employees
7. Procurement
8. Analytics
9. Audit Logs

### Features
- Sidebar navigation
- Modal dialogs
- Toast notifications
- Loading spinners
- Data tables
- Charts (Line, Bar, Pie)
- Form validation
- Responsive design

## 📁 Project Structure

```
burger-pos/
├── backend/
│   ├── app/
│   │   ├── models/      # Database models
│   │   ├── services/    # Business logic
│   │   └── routes/      # API endpoints
│   ├── config.py
│   ├── run.py
│   └── seed_data.py
│
└── frontend/
    ├── src/
    │   ├── components/  # Reusable components
    │   ├── context/     # State management
    │   ├── pages/       # Page components
    │   └── utils/       # API client
    └── package.json
```

## 🚀 Tech Stack

**Backend:**
- Flask 3.1.3
- SQLAlchemy 2.0.49
- PostgreSQL
- JWT

**Frontend:**
- React 19
- Vite 8
- TailwindCSS 3.4
- Axios
- Recharts

## 📚 Documentation Files

- **README.md** - Main documentation
- **SETUP_INSTRUCTIONS.md** - Installation guide
- **PROJECT_STRUCTURE.md** - Architecture details
- **TESTING_GUIDE.md** - Test scenarios
- **IMPLEMENTATION_SUMMARY.md** - Feature checklist
- **QUICK_REFERENCE.md** - This file

## ⚡ Quick Commands

```bash
# Backend
cd backend
venv\Scripts\activate
python run.py

# Frontend
cd frontend
npm run dev

# Database
python seed_data.py

# Build Frontend
npm run build
```

## 🎯 Success Checklist

- [ ] PostgreSQL running
- [ ] Backend running on :5000
- [ ] Frontend running on :3000
- [ ] Can login as admin
- [ ] Can complete a sale
- [ ] Can add product
- [ ] Dashboard shows data
- [ ] Charts display correctly

## 📞 Support

Check documentation files for detailed information:
- Installation issues → SETUP_INSTRUCTIONS.md
- Testing → TESTING_GUIDE.md
- Architecture → PROJECT_STRUCTURE.md
- Features → IMPLEMENTATION_SUMMARY.md

---

**🎉 You're ready to go! Login and start exploring!**
