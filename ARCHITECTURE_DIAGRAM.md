# 🏗️ BurgerPOS Architecture Diagrams

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                          CLIENT BROWSER                              │
│                     http://localhost:3000                            │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  │ HTTP/HTTPS
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      REACT FRONTEND (Vite)                           │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  Presentation Layer                                             │ │
│  │  - Login Page                                                   │ │
│  │  - Dashboard (KPIs, Charts)                                     │ │
│  │  - POS (Cart, Checkout)                                         │ │
│  │  - Inventory (Product Management)                               │ │
│  │  - Finance (Revenue/Expense Tracking)                           │ │
│  │  - Employees (Team Management)                                  │ │
│  │  - Procurement (Purchase Requests)                              │ │
│  │  - Analytics (Reports & Charts)                                 │ │
│  │  - Audit Logs (Activity Tracking)                               │ │
│  └────────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  State Management                                               │ │
│  │  - AuthContext (JWT, User, Roles)                              │ │
│  │  - React Router (Navigation)                                    │ │
│  └────────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  API Client (Axios)                                             │ │
│  │  - Request Interceptor (Add JWT Token)                         │ │
│  │  - Response Interceptor (Handle 401)                           │ │
│  │  - API Functions (authAPI, salesAPI, etc.)                     │ │
│  └────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  │ REST API (JSON)
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      FLASK BACKEND (Python)                          │
│                     http://localhost:5000                            │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  API Layer (Flask Blueprints)                                   │ │
│  │  ┌──────────────────────────────────────────────────────────┐  │ │
│  │  │ /api/auth/*        - Login, Register, Logout             │  │ │
│  │  │ /api/dashboard/*   - Dashboard Stats                      │  │ │
│  │  │ /api/sales/*       - Create Sale, Get Sales               │  │ │
│  │  │ /api/inventory/*   - Product CRUD, Low Stock              │  │ │
│  │  │ /api/finance/*     - Transactions, Summary                │  │ │
│  │  │ /api/employees/*   - Employee CRUD                        │  │ │
│  │  │ /api/procurement/* - Purchase Requests, Vendors           │  │ │
│  │  │ /api/analytics/*   - Top Products, Charts                 │  │ │
│  │  │ /api/audit/*       - Audit Logs                           │  │ │
│  │  └──────────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  Middleware                                                      │ │
│  │  - JWT Authentication (@jwt_required)                           │ │
│  │  - CORS (Flask-CORS)                                            │ │
│  │  - Error Handling                                               │ │
│  └────────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  Business Logic Layer (Services)                                │ │
│  │  ┌──────────────────────────────────────────────────────────┐  │ │
│  │  │ AuthService                                               │  │ │
│  │  │  - login(), register(), logout()                          │  │ │
│  │  │                                                            │  │ │
│  │  │ SalesService                                              │  │ │
│  │  │  - create_sale() [Validates, Calculates, Reduces Stock]  │  │ │
│  │  │  - generate_invoice_number()                              │  │ │
│  │  │                                                            │  │ │
│  │  │ InventoryService                                          │  │ │
│  │  │  - reduce_stock() [Called by SalesService]                │  │ │
│  │  │  - add_stock() [Called by ProcurementService]             │  │ │
│  │  │  - get_low_stock_products()                               │  │ │
│  │  │                                                            │  │ │
│  │  │ FinanceService                                            │  │ │
│  │  │  - create_expense()                                       │  │ │
│  │  │  - get_financial_summary()                                │  │ │
│  │  │  - get_monthly_analytics()                                │  │ │
│  │  │                                                            │  │ │
│  │  │ EmployeeService                                           │  │ │
│  │  │  - create_employee(), update_employee()                   │  │ │
│  │  │                                                            │  │ │
│  │  │ ProcurementService                                        │  │ │
│  │  │  - create_purchase_request()                              │  │ │
│  │  │  - approve_purchase_request() [Adds Stock, Creates Exp]  │  │ │
│  │  └──────────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  Data Access Layer (SQLAlchemy ORM)                             │ │
│  │  ┌──────────────────────────────────────────────────────────┐  │ │
│  │  │ Models:                                                   │  │ │
│  │  │  - User (auth, roles)                                     │  │ │
│  │  │  - Employee (profiles)                                    │  │ │
│  │  │  - Product (inventory)                                    │  │ │
│  │  │  - Sale, SaleItem (transactions)                          │  │ │
│  │  │  - FinanceTransaction (money tracking)                    │  │ │
│  │  │  - PurchaseRequest, Vendor (procurement)                  │  │ │
│  │  │  - InventoryMovement (stock history)                      │  │ │
│  │  │  - AuditLog (activity tracking)                           │  │ │
│  │  └──────────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  │ SQL Queries
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      POSTGRESQL DATABASE                             │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  Tables:                                                         │ │
│  │  - users (authentication)                                        │ │
│  │  - employees (profiles)                                          │ │
│  │  - products (inventory)                                          │ │
│  │  - sales (transactions - parent)                                 │ │
│  │  - sale_items (line items - child)                               │ │
│  │  - finance_transactions (revenue/expenses)                       │ │
│  │  - purchase_requests (procurement)                               │ │
│  │  - vendors (suppliers)                                           │ │
│  │  - inventory_movements (stock history)                           │ │
│  │  - audit_logs (activity tracking)                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

## Sale Transaction Flow Diagram

```
┌─────────────┐
│   CASHIER   │
│  (Frontend) │
└──────┬──────┘
       │ 1. Add items to cart
       │ 2. Click "Complete Sale"
       ▼
┌─────────────────────────────────────────┐
│  POST /api/sales/                       │
│  {                                      │
│    items: [                             │
│      {product_id: 1, quantity: 2},      │
│      {product_id: 6, quantity: 1}       │
│    ],                                   │
│    customer_name: "John Doe",           │
│    payment_method: "cash"               │
│  }                                      │
└──────┬──────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────┐
│  SalesService.create_sale()             │
│  ┌───────────────────────────────────┐ │
│  │ Step 1: Validate Stock            │ │
│  │  - Check each product availability│ │
│  │  - Return error if insufficient   │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 2: Calculate Totals          │ │
│  │  - Subtotal = Σ(price × qty)      │ │
│  │  - Tax = Subtotal × 0.10          │ │
│  │  - Grand Total = Subtotal + Tax   │ │
│  │  - Profit = Subtotal - Σ(cost×qty)│ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 3: Generate Invoice          │ │
│  │  - Format: INV-YYYYMMDD-####      │ │
│  │  - Example: INV-20260508-0001     │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 4: Create Sale Record        │ │
│  │  - Insert into sales table        │ │
│  │  - Get sale.id                    │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 5: Create Sale Items         │ │
│  │  - Insert into sale_items table   │ │
│  │  - Link to sale.id                │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 6: Reduce Inventory          │ │
│  │  - InventoryService.reduce_stock()│ │
│  │  - Update products.stock_quantity │ │
│  │  - Log inventory_movements        │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 7: Create Revenue Transaction│ │
│  │  - Insert into finance_transactions│ │
│  │  - type: "revenue"                │ │
│  │  - amount: grand_total            │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 8: Create Profit Transaction │ │
│  │  - Insert into finance_transactions│ │
│  │  - type: "revenue"                │ │
│  │  - category: "profit"             │ │
│  │  - amount: calculated_profit      │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 9: Log Audit Trail           │ │
│  │  - Insert into audit_logs         │ │
│  │  - action: "create"               │ │
│  │  - entity_type: "sale"            │ │
│  └───────────────────────────────────┘ │
│  ┌───────────────────────────────────┐ │
│  │ Step 10: Commit Transaction       │ │
│  │  - db.session.commit()            │ │
│  │  - All or nothing (ACID)          │ │
│  └───────────────────────────────────┘ │
└──────┬──────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────┐
│  Response:                              │
│  {                                      │
│    id: 1,                               │
│    invoice_number: "INV-20260508-0001", │
│    grand_total: 12.63,                  │
│    items: [...],                        │
│    ...                                  │
│  }                                      │
└──────┬──────────────────────────────────┘
       │
       ▼
┌─────────────┐
│  Frontend   │
│  - Show success toast                   │
│  - Display invoice number               │
│  - Clear cart                           │
│  - Refresh product list                 │
└─────────────┘
```

## Database Relationships Diagram

```
┌──────────────┐
│    users     │
│──────────────│
│ id (PK)      │◄─────────┐
│ username     │          │
│ email        │          │ 1:1
│ password_hash│          │
│ role         │          │
│ is_active    │          │
└──────┬───────┘          │
       │                  │
       │ 1:N              │
       │              ┌───┴──────────┐
       │              │  employees   │
       │              │──────────────│
       │              │ id (PK)      │
       │              │ user_id (FK) │
       │              │ first_name   │
       │              │ last_name    │
       │              │ position     │
       │              │ department   │
       │              │ salary       │
       │              └──────────────┘
       │
       │ 1:N (cashier_id)
       │
       ▼
┌──────────────┐
│    sales     │
│──────────────│
│ id (PK)      │◄─────────┐
│ invoice_num  │          │
│ cashier_id(FK)│         │ 1:N
│ subtotal     │          │
│ tax_amount   │          │
│ grand_total  │          │
│ payment_method│         │
└──────────────┘          │
                          │
                     ┌────┴─────────┐
                     │  sale_items  │
                     │──────────────│
                     │ id (PK)      │
                     │ sale_id (FK) │
                     │ product_id(FK)│◄──────┐
                     │ quantity     │        │
                     │ unit_price   │        │
                     │ subtotal     │        │
                     └──────────────┘        │
                                             │
                                             │ N:1
                                             │
┌──────────────┐                            │
│   products   │────────────────────────────┘
│──────────────│
│ id (PK)      │◄─────────┐
│ name         │          │
│ category     │          │ 1:N
│ sku          │          │
│ price        │          │
│ cost         │          │
│ stock_qty    │          │
└──────┬───────┘          │
       │                  │
       │ 1:N         ┌────┴──────────────────┐
       │             │ inventory_movements    │
       │             │────────────────────────│
       │             │ id (PK)                │
       │             │ product_id (FK)        │
       │             │ movement_type          │
       │             │ quantity (+/-)         │
       │             │ previous_quantity      │
       │             │ new_quantity           │
       │             │ reference_type         │
       │             │ reference_id           │
       │             └────────────────────────┘
       │
       │ 1:N
       │
       ▼
┌──────────────────────┐
│  purchase_requests   │
│──────────────────────│
│ id (PK)              │
│ pr_number            │
│ vendor_id (FK)       │──────┐
│ product_id (FK)      │      │ N:1
│ quantity             │      │
│ unit_cost            │      │
│ total_cost           │      │
│ status               │      │
│ requested_by (FK)    │      │
│ approved_by (FK)     │      │
└──────────────────────┘      │
                              │
                         ┌────┴────────┐
                         │   vendors   │
                         │─────────────│
                         │ id (PK)     │
                         │ name        │
                         │ email       │
                         │ phone       │
                         │ address     │
                         └─────────────┘

┌──────────────────────────┐
│  finance_transactions    │
│──────────────────────────│
│ id (PK)                  │
│ transaction_type         │ (revenue/expense)
│ category                 │ (sales/procurement/salary/etc)
│ amount                   │
│ description              │
│ reference_type           │ (sale/purchase_request/manual)
│ reference_id             │
│ created_by (FK)          │
│ transaction_date         │
└──────────────────────────┘

┌──────────────────────────┐
│      audit_logs          │
│──────────────────────────│
│ id (PK)                  │
│ user_id (FK)             │
│ action                   │ (create/update/delete/login)
│ entity_type              │ (sale/product/employee/etc)
│ entity_id                │
│ description              │
│ ip_address               │
│ user_agent               │
│ created_at               │
└──────────────────────────┘
```

## Role-Based Access Control Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      USER ROLES                              │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│     ADMIN     │    │    CASHIER    │    │    FINANCE    │
│               │    │               │    │               │
│ Full Access   │    │ Limited Access│    │ Finance Focus │
└───────┬───────┘    └───────┬───────┘    └───────┬───────┘
        │                    │                    │
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│ ✅ Dashboard  │    │ ✅ Dashboard  │    │ ✅ Dashboard  │
│ ✅ POS        │    │ ✅ POS        │    │ ❌ POS        │
│ ✅ Inventory  │    │ ✅ Inventory  │    │ ❌ Inventory  │
│ ✅ Finance    │    │ ❌ Finance    │    │ ✅ Finance    │
│ ✅ Employees  │    │ ❌ Employees  │    │ ❌ Employees  │
│ ✅ Procurement│    │ ❌ Procurement│    │ ❌ Procurement│
│ ✅ Analytics  │    │ ❌ Analytics  │    │ ✅ Analytics  │
│ ✅ Audit Logs │    │ ❌ Audit Logs │    │ ❌ Audit Logs │
└───────────────┘    └───────────────┘    └───────────────┘

        │
        ▼
┌───────────────┐
│  PROCUREMENT  │
│               │
│ Procurement   │
│ Focus         │
└───────┬───────┘
        │
        ▼
┌───────────────┐
│ ✅ Dashboard  │
│ ❌ POS        │
│ ✅ Inventory  │
│ ❌ Finance    │
│ ❌ Employees  │
│ ✅ Procurement│
│ ❌ Analytics  │
│ ❌ Audit Logs │
└───────────────┘
```

## Technology Stack Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND STACK                          │
├─────────────────────────────────────────────────────────────┤
│  React 19.2.5          - UI Framework                        │
│  Vite 8.0.10           - Build Tool                          │
│  TailwindCSS 3.4.1     - Styling                             │
│  Axios 1.6.7           - HTTP Client                         │
│  React Router DOM 6.22 - Navigation                          │
│  Recharts 2.12.0       - Charts                              │
│  React Hot Toast 2.6   - Notifications                       │
│  Heroicons 2.1.1       - Icons                               │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ REST API (JSON)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      BACKEND STACK                           │
├─────────────────────────────────────────────────────────────┤
│  Flask 3.1.3           - Web Framework                       │
│  SQLAlchemy 2.0.49     - ORM                                 │
│  Flask-Migrate 4.1.0   - Database Migrations                 │
│  Flask-JWT-Extended    - Authentication                      │
│  Flask-CORS 6.0.2      - Cross-Origin                        │
│  Werkzeug              - Password Hashing                    │
│  psycopg2-binary       - PostgreSQL Driver                   │
│  python-dotenv         - Environment Variables               │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ SQL
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      DATABASE                                │
├─────────────────────────────────────────────────────────────┤
│  PostgreSQL 12+        - Relational Database                 │
│  10 Tables             - Normalized Schema                   │
│  Foreign Keys          - Referential Integrity               │
│  Indexes               - Query Optimization                  │
└─────────────────────────────────────────────────────────────┘
```

## Deployment Architecture (Production)

```
┌─────────────────────────────────────────────────────────────┐
│                      INTERNET                                │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           │ HTTPS (443)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                      NGINX (Reverse Proxy)                   │
│  - SSL/TLS Termination                                       │
│  - Load Balancing                                            │
│  - Static File Serving                                       │
└──────────────┬───────────────────────────┬──────────────────┘
               │                           │
               │ /api/*                    │ /*
               ▼                           ▼
┌──────────────────────────┐    ┌──────────────────────────┐
│  BACKEND (Gunicorn)      │    │  FRONTEND (Static Files) │
│  - Flask App             │    │  - React Build           │
│  - Multiple Workers      │    │  - index.html            │
│  - Port 5000             │    │  - assets/               │
└──────────────┬───────────┘    └──────────────────────────┘
               │
               │ SQL
               ▼
┌─────────────────────────────────────────────────────────────┐
│                      POSTGRESQL                              │
│  - Connection Pooling                                        │
│  - Backup & Replication                                      │
│  - Port 5432                                                 │
└─────────────────────────────────────────────────────────────┘
```

---

**Legend:**
- `│` = Data Flow
- `◄─` = Foreign Key Relationship
- `1:N` = One-to-Many
- `N:1` = Many-to-One
- `1:1` = One-to-One
- `✅` = Allowed
- `❌` = Denied
