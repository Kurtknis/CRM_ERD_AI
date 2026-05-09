# 🏗️ BurgerPOS - Complete Project Structure

## 📊 System Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (React + Vite)                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Pages: Login, Dashboard, POS, Inventory, Finance,   │  │
│  │         Employees, Procurement, Analytics, Audit     │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Components: Layout, Modals, Forms                   │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Context: AuthContext (JWT + Role Management)        │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Utils: API Client (Axios with Interceptors)         │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↕ HTTP/REST API
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND (Flask + SQLAlchemy)              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Routes (API Endpoints)                              │  │
│  │  - auth_routes, dashboard_routes, sales_routes       │  │
│  │  - inventory_routes, finance_routes, employee_routes │  │
│  │  - procurement_routes, analytics_routes, audit_routes│  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Services (Business Logic Layer)                     │  │
│  │  - AuthService, SalesService, InventoryService       │  │
│  │  - FinanceService, EmployeeService, ProcurementService│ │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Models (SQLAlchemy ORM)                             │  │
│  │  - User, Employee, Product, Sale, SaleItem           │  │
│  │  - FinanceTransaction, PurchaseRequest, Vendor       │  │
│  │  - AuditLog, InventoryMovement                       │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↕ SQL
┌─────────────────────────────────────────────────────────────┐
│                    DATABASE (PostgreSQL)                     │
│  Tables: users, employees, products, sales, sale_items,     │
│          finance_transactions, purchase_requests, vendors,  │
│          inventory_movements, audit_logs                    │
└─────────────────────────────────────────────────────────────┘
```

## 📂 Complete File Structure

```
burger-pos/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py                 # Flask app factory
│   │   │
│   │   ├── models/                     # Database Models (SQLAlchemy)
│   │   │   ├── __init__.py
│   │   │   ├── user.py                 # User authentication model
│   │   │   ├── employee.py             # Employee profile model
│   │   │   ├── product.py              # Product/inventory model
│   │   │   ├── sale.py                 # Sales & sale items models
│   │   │   ├── finance.py              # Finance transaction model
│   │   │   ├── procurement.py          # Purchase requests & vendors
│   │   │   ├── audit_log.py            # System audit logging
│   │   │   └── inventory_movement.py   # Stock movement tracking
│   │   │
│   │   ├── services/                   # Business Logic Layer
│   │   │   ├── auth_service.py         # Login, register, JWT
│   │   │   ├── sales_service.py        # Sale processing, invoice gen
│   │   │   ├── inventory_service.py    # Stock management
│   │   │   ├── finance_service.py      # Revenue, expenses, profit
│   │   │   ├── employee_service.py     # Employee CRUD
│   │   │   └── procurement_service.py  # Purchase request workflow
│   │   │
│   │   └── routes/                     # API Endpoints (Blueprints)
│   │       ├── auth_routes.py          # /api/auth/*
│   │       ├── dashboard_routes.py     # /api/dashboard/*
│   │       ├── sales_routes.py         # /api/sales/*
│   │       ├── inventory_routes.py     # /api/inventory/*
│   │       ├── finance_routes.py       # /api/finance/*
│   │       ├── employee_routes.py      # /api/employees/*
│   │       ├── procurement_routes.py   # /api/procurement/*
│   │       ├── analytics_routes.py     # /api/analytics/*
│   │       └── audit_routes.py         # /api/audit/*
│   │
│   ├── config.py                       # Configuration (dev, prod, test)
│   ├── run.py                          # Application entry point
│   ├── seed_data.py                    # Database seeding script
│   ├── requirements.txt                # Python dependencies
│   ├── .env.example                    # Environment variables template
│   └── migrations/                     # Flask-Migrate files (auto-generated)
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Layout.jsx              # Main layout with sidebar
│   │   │   └── ProductModal.jsx        # Product add/edit modal
│   │   │
│   │   ├── context/
│   │   │   └── AuthContext.jsx         # Auth state management
│   │   │
│   │   ├── pages/
│   │   │   ├── Login.jsx               # Login page
│   │   │   ├── Dashboard.jsx           # Main dashboard
│   │   │   ├── POSPage.jsx             # Point of Sale
│   │   │   ├── InventoryPage.jsx       # Inventory management
│   │   │   ├── FinancePage.jsx         # Finance tracking
│   │   │   ├── EmployeesPage.jsx       # Employee management
│   │   │   ├── ProcurementPage.jsx     # Purchase requests
│   │   │   ├── AnalyticsPage.jsx       # Charts & reports
│   │   │   └── AuditLogsPage.jsx       # System logs
│   │   │
│   │   ├── utils/
│   │   │   └── api.js                  # Axios API client
│   │   │
│   │   ├── App.jsx                     # Main app component
│   │   ├── main.jsx                    # React entry point
│   │   └── index.css                   # Global styles (Tailwind)
│   │
│   ├── public/
│   │   ├── favicon.svg
│   │   └── icons.svg
│   │
│   ├── package.json                    # Node dependencies
│   ├── vite.config.js                  # Vite configuration
│   ├── tailwind.config.js              # Tailwind CSS config
│   ├── postcss.config.js               # PostCSS config
│   ├── .env.example                    # Environment variables template
│   └── index.html                      # HTML entry point
│
├── README.md                           # Main documentation
├── SETUP_INSTRUCTIONS.md               # Quick setup guide
└── PROJECT_STRUCTURE.md                # This file
```

## 🔄 Data Flow Examples

### 1. Sale Transaction Flow

```
User Action (Frontend)
    ↓
Add items to cart → Validate stock → Click "Complete Sale"
    ↓
API Call: POST /api/sales/
    ↓
SalesService.create_sale()
    ↓
1. Validate stock availability
2. Calculate subtotal, tax, grand total
3. Generate invoice number
4. Create Sale record
5. Create SaleItem records
6. InventoryService.reduce_stock() for each item
7. Create FinanceTransaction (revenue)
8. Create FinanceTransaction (profit)
9. Create AuditLog entry
10. Commit database transaction
    ↓
Return sale data with invoice
    ↓
Display success message + invoice number
```

### 2. Procurement Approval Flow

```
User Action (Frontend)
    ↓
Create Purchase Request
    ↓
API Call: POST /api/procurement/purchase-requests
    ↓
ProcurementService.create_purchase_request()
    ↓
1. Generate PR number
2. Create PurchaseRequest record
3. Create AuditLog entry
4. Status = "pending"
    ↓
Admin Reviews → Click "Approve"
    ↓
API Call: POST /api/procurement/purchase-requests/:id/approve
    ↓
ProcurementService.approve_purchase_request()
    ↓
1. Update PR status to "approved"
2. InventoryService.add_stock()
3. Create FinanceTransaction (expense)
4. Create InventoryMovement record
5. Create AuditLog entry
6. Commit database transaction
    ↓
Stock updated, expense recorded
```

## 🗄️ Database Schema

### Core Tables

**users**
- id (PK)
- username (unique)
- email (unique)
- password_hash
- role (admin, cashier, finance, procurement)
- is_active
- created_at, updated_at

**employees**
- id (PK)
- user_id (FK → users.id)
- first_name, last_name
- phone, address
- position, department
- salary, hire_date
- status (active, inactive, on_leave)
- created_at, updated_at

**products**
- id (PK)
- name, description
- category (burger, drink, side, dessert)
- sku (unique)
- price, cost
- stock_quantity
- low_stock_threshold
- is_active
- created_at, updated_at

**sales** (Parent)
- id (PK)
- invoice_number (unique)
- cashier_id (FK → users.id)
- customer_name
- subtotal, tax_amount, discount_amount, grand_total
- payment_method, payment_status
- created_at, updated_at

**sale_items** (Child)
- id (PK)
- sale_id (FK → sales.id)
- product_id (FK → products.id)
- product_name (snapshot)
- quantity
- unit_price, unit_cost (snapshots)
- subtotal
- created_at

**finance_transactions**
- id (PK)
- transaction_type (revenue, expense)
- category (sales, procurement, salary, etc.)
- amount
- description
- reference_type, reference_id
- created_by (FK → users.id)
- transaction_date
- created_at, updated_at

**purchase_requests**
- id (PK)
- pr_number (unique)
- vendor_id (FK → vendors.id)
- product_id (FK → products.id)
- quantity, unit_cost, total_cost
- status (pending, approved, rejected)
- requested_by (FK → users.id)
- approved_by (FK → users.id)
- request_date, approval_date
- notes
- created_at, updated_at

**vendors**
- id (PK)
- name, contact_person
- email, phone, address
- is_active
- created_at, updated_at

**inventory_movements**
- id (PK)
- product_id (FK → products.id)
- movement_type (sale, purchase, adjustment)
- quantity (+ or -)
- previous_quantity, new_quantity
- reference_type, reference_id
- notes
- created_by (FK → users.id)
- created_at

**audit_logs**
- id (PK)
- user_id (FK → users.id)
- action (create, update, delete, login, logout)
- entity_type (sale, product, employee, etc.)
- entity_id
- description
- ip_address, user_agent
- created_at

## 🔐 Role-Based Access Control

| Feature | Admin | Cashier | Finance | Procurement |
|---------|-------|---------|---------|-------------|
| Dashboard | ✅ | ✅ | ✅ | ✅ |
| POS/Sales | ✅ | ✅ | ❌ | ❌ |
| Inventory | ✅ | ✅ | ❌ | ✅ |
| Finance | ✅ | ❌ | ✅ | ❌ |
| Employees | ✅ | ❌ | ❌ | ❌ |
| Procurement | ✅ | ❌ | ❌ | ✅ |
| Analytics | ✅ | ❌ | ✅ | ❌ |
| Audit Logs | ✅ | ❌ | ❌ | ❌ |

## 🎯 Key Features Implementation

### 1. Automatic Calculations (POS)
- **Location**: `backend/app/services/sales_service.py`
- **Logic**: 
  - Subtotal = Σ(price × quantity)
  - Tax = Subtotal × 0.10
  - Grand Total = Subtotal + Tax
  - Profit = Subtotal - Σ(cost × quantity)

### 2. Stock Management
- **Location**: `backend/app/services/inventory_service.py`
- **Features**:
  - Automatic reduction on sale
  - Automatic addition on procurement approval
  - Low stock warnings
  - Movement history tracking

### 3. Invoice Generation
- **Location**: `backend/app/services/sales_service.py`
- **Format**: `INV-YYYYMMDD-####`
- **Example**: `INV-20260508-0001`

### 4. Audit Trail
- **Location**: `backend/app/models/audit_log.py`
- **Tracks**: All CRUD operations, logins, approvals
- **Includes**: User, timestamp, IP, action, entity

## 🚀 Technology Stack

### Backend
- **Framework**: Flask 3.1.3
- **ORM**: SQLAlchemy 2.0.49
- **Database**: PostgreSQL (psycopg2-binary)
- **Auth**: Flask-JWT-Extended 4.7.1
- **Migrations**: Flask-Migrate 4.1.0
- **CORS**: Flask-CORS 6.0.2
- **Password**: Werkzeug (built-in)

### Frontend
- **Framework**: React 19.2.5
- **Build Tool**: Vite 8.0.10
- **Styling**: TailwindCSS 3.4.1
- **HTTP Client**: Axios 1.6.7
- **Routing**: React Router DOM 6.22.0
- **Charts**: Recharts 2.12.0
- **Notifications**: React Hot Toast 2.6.0
- **Icons**: Heroicons React 2.1.1

## 📊 API Endpoints Summary

### Authentication
- POST `/api/auth/login` - Login
- POST `/api/auth/register` - Register
- POST `/api/auth/logout` - Logout
- GET `/api/auth/me` - Current user

### Dashboard
- GET `/api/dashboard/stats` - Dashboard statistics

### Sales
- POST `/api/sales/` - Create sale
- GET `/api/sales/` - List sales
- GET `/api/sales/:id` - Get sale
- GET `/api/sales/daily-summary` - Daily summary

### Inventory
- GET `/api/inventory/products` - List products
- POST `/api/inventory/products` - Create product
- GET `/api/inventory/products/:id` - Get product
- PUT `/api/inventory/products/:id` - Update product
- DELETE `/api/inventory/products/:id` - Delete product
- GET `/api/inventory/low-stock` - Low stock items
- GET `/api/inventory/movements` - Movement history

### Finance
- POST `/api/finance/expenses` - Create expense
- GET `/api/finance/transactions` - List transactions
- GET `/api/finance/summary` - Financial summary
- GET `/api/finance/monthly-analytics` - Monthly analytics
- GET `/api/finance/expenses-by-category` - Expense breakdown

### Employees
- GET `/api/employees/` - List employees
- POST `/api/employees/` - Create employee
- GET `/api/employees/:id` - Get employee
- PUT `/api/employees/:id` - Update employee
- DELETE `/api/employees/:id` - Delete employee

### Procurement
- GET `/api/procurement/vendors` - List vendors
- POST `/api/procurement/vendors` - Create vendor
- GET `/api/procurement/purchase-requests` - List PRs
- POST `/api/procurement/purchase-requests` - Create PR
- POST `/api/procurement/purchase-requests/:id/approve` - Approve PR
- POST `/api/procurement/purchase-requests/:id/reject` - Reject PR

### Analytics
- GET `/api/analytics/top-products` - Top selling products
- GET `/api/analytics/sales-chart` - Sales trend data
- GET `/api/analytics/category-breakdown` - Category sales

### Audit
- GET `/api/audit/logs` - Audit logs

## 🎨 UI Components

### Pages
1. **Login** - Authentication page
2. **Dashboard** - Overview with KPIs and charts
3. **POS** - Point of sale with cart
4. **Inventory** - Product management table
5. **Finance** - Transaction tracking
6. **Employees** - Team management
7. **Procurement** - Purchase requests
8. **Analytics** - Charts and reports
9. **Audit Logs** - Activity tracking

### Reusable Components
- **Layout** - Sidebar navigation
- **ProductModal** - Add/edit products
- **Toast Notifications** - Success/error messages

## 🔒 Security Features

1. **JWT Authentication** - Secure token-based auth
2. **Password Hashing** - Werkzeug secure hashing
3. **Role-Based Access** - Granular permissions
4. **SQL Injection Prevention** - SQLAlchemy ORM
5. **CORS Configuration** - Controlled API access
6. **Input Validation** - Server-side validation
7. **Audit Logging** - Complete activity tracking

## 📈 Scalability Considerations

1. **Service Layer Pattern** - Business logic separation
2. **Blueprint Pattern** - Modular route organization
3. **Database Indexing** - Optimized queries
4. **Pagination** - Large dataset handling
5. **Transaction Management** - ACID compliance
6. **Error Handling** - Graceful failure recovery

## 🎯 Production Readiness

### Backend
- ✅ Environment configuration
- ✅ Database migrations
- ✅ Error handling
- ✅ Logging
- ✅ CORS setup
- ⚠️ Needs: Gunicorn, Nginx, HTTPS

### Frontend
- ✅ Production build
- ✅ Environment variables
- ✅ Error boundaries
- ✅ Loading states
- ⚠️ Needs: CDN, Compression, Caching

## 📝 Notes

- All business logic is in the service layer (backend)
- Frontend only handles UI and API calls
- Database relationships are properly defined
- Audit trail captures all important actions
- Stock management is automatic and transactional
- Financial calculations are server-side only
