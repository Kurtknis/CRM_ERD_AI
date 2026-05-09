# 🍔 BurgerPOS - Enterprise POS + CRM + Finance Management System

A full-stack enterprise-grade Point of Sale, CRM, and Finance Management System built with modern technologies and clean architecture principles.

## 🏗️ Architecture

### Backend (Flask)
- **Clean Architecture** with Service Layer Pattern
- **Modular Blueprint Pattern** for scalability
- **PostgreSQL** with SQLAlchemy ORM
- **JWT Authentication** with role-based access control
- **Flask Migrate** for database migrations

### Frontend (React + Vite)
- **React 19** with modern hooks
- **TailwindCSS** for styling
- **Axios** for API communication
- **React Router DOM** for navigation
- **Recharts** for data visualization
- **React Hot Toast** for notifications

## 🚀 Features

### 1. Authentication & Authorization
- JWT-based authentication
- Role-based access control (Admin, Cashier, Finance, Procurement)
- Secure password hashing
- Session management

### 2. Dashboard Analytics
- Real-time business metrics
- Revenue and sales tracking
- Inventory status overview
- Financial summaries
- Interactive charts

### 3. POS / Sales Module
- Multi-item cart system
- Automatic calculations (subtotal, tax, grand total)
- Stock validation
- Invoice generation
- Payment method selection
- Transaction history

### 4. Inventory Management
- Product CRUD operations
- Stock tracking with automatic reduction
- Low stock warnings
- Inventory movement logs
- Category-based filtering
- SKU management

### 5. Finance Management
- Revenue tracking
- Expense management
- Profit calculations (gross & net)
- Transaction logs
- Monthly analytics
- Category-based expense tracking

### 6. Employee Management
- Employee profiles
- Role assignment
- Department tracking
- Status management
- Contact information

### 7. Procurement Management
- Purchase request system
- Vendor management
- Approval workflow
- Automatic stock updates
- Expense tracking integration

### 8. Audit Logs
- Complete activity tracking
- User action logging
- Entity change history
- IP address tracking
- Timestamp records

### 9. Analytics & Reports
- Top selling products
- Sales trends
- Category breakdown
- Revenue charts
- Performance metrics

## 📋 Prerequisites

- Python 3.8+
- Node.js 16+
- PostgreSQL 12+
- npm or yarn

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd burger-pos
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env with your database credentials
# DATABASE_URL=postgresql://username:password@localhost:5432/burger_pos

# Initialize database and run migrations
flask db init
flask db migrate -m "Initial migration"
flask db upgrade

# Seed database with sample data
python seed_data.py

# Run the server
python run.py
```

Backend will run on `http://localhost:5000`

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env file
cp .env.example .env

# Run development server
npm run dev
```

Frontend will run on `http://localhost:3000`

## 👤 Default Login Credentials

After running `seed_data.py`, use these credentials:

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | admin123 |
| Cashier | cashier1 | cashier123 |
| Finance | finance1 | finance123 |
| Procurement | procurement1 | procurement123 |

## 📁 Project Structure

```
burger-pos/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── models/          # SQLAlchemy models
│   │   │   ├── user.py
│   │   │   ├── employee.py
│   │   │   ├── product.py
│   │   │   ├── sale.py
│   │   │   ├── finance.py
│   │   │   ├── procurement.py
│   │   │   ├── audit_log.py
│   │   │   └── inventory_movement.py
│   │   ├── services/        # Business logic layer
│   │   │   ├── auth_service.py
│   │   │   ├── sales_service.py
│   │   │   ├── inventory_service.py
│   │   │   ├── finance_service.py
│   │   │   ├── employee_service.py
│   │   │   └── procurement_service.py
│   │   └── routes/          # API endpoints
│   │       ├── auth_routes.py
│   │       ├── dashboard_routes.py
│   │       ├── sales_routes.py
│   │       ├── inventory_routes.py
│   │       ├── finance_routes.py
│   │       ├── employee_routes.py
│   │       ├── procurement_routes.py
│   │       ├── analytics_routes.py
│   │       └── audit_routes.py
│   ├── config.py
│   ├── run.py
│   ├── seed_data.py
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── Layout.jsx
    │   │   └── ProductModal.jsx
    │   ├── context/
    │   │   └── AuthContext.jsx
    │   ├── pages/
    │   │   ├── Login.jsx
    │   │   ├── Dashboard.jsx
    │   │   ├── POSPage.jsx
    │   │   ├── InventoryPage.jsx
    │   │   ├── FinancePage.jsx
    │   │   ├── EmployeesPage.jsx
    │   │   ├── ProcurementPage.jsx
    │   │   ├── AnalyticsPage.jsx
    │   │   └── AuditLogsPage.jsx
    │   ├── utils/
    │   │   └── api.js
    │   ├── App.jsx
    │   ├── main.jsx
    │   └── index.css
    ├── package.json
    ├── tailwind.config.js
    └── vite.config.js
```

## 🔄 Business Logic Flow

### Sale Transaction Flow:
1. Cashier adds items to cart
2. System validates stock availability
3. Calculate subtotal, tax (10%), and grand total
4. Process checkout
5. Reduce inventory automatically
6. Create finance transaction (revenue)
7. Calculate and record profit
8. Generate invoice
9. Log audit trail

### Procurement Flow:
1. Create purchase request
2. Admin/Procurement reviews
3. Approve/Reject decision
4. If approved:
   - Add stock to inventory
   - Create expense transaction
   - Update inventory movements
   - Log audit trail

## 🎨 UI Features

- Modern glassmorphism design
- Responsive layout
- Dark mode support
- Toast notifications
- Modal interactions
- Loading states
- Error handling
- Professional color scheme

## 🔐 Security Features

- JWT token authentication
- Password hashing with Werkzeug
- Role-based access control
- SQL injection prevention (SQLAlchemy ORM)
- CORS configuration
- Input validation
- Audit logging

## 📊 Database Schema

### Core Tables:
- **users** - Authentication and user accounts
- **employees** - Employee profiles
- **products** - Product catalog
- **sales** - Sales transactions (parent)
- **sale_items** - Individual sale items (child)
- **finance_transactions** - Financial records
- **purchase_requests** - Procurement requests
- **vendors** - Supplier information
- **inventory_movements** - Stock change history
- **audit_logs** - System activity logs

## 🚀 Production Deployment

### Backend:
1. Set environment variables
2. Use production database
3. Set `FLASK_ENV=production`
4. Use Gunicorn or uWSGI
5. Configure reverse proxy (Nginx)
6. Enable HTTPS

### Frontend:
1. Build production bundle: `npm run build`
2. Serve static files
3. Configure environment variables
4. Enable CDN (optional)

## 📝 API Documentation

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration
- `POST /api/auth/logout` - User logout
- `GET /api/auth/me` - Get current user

### Sales
- `POST /api/sales/` - Create sale
- `GET /api/sales/` - Get all sales
- `GET /api/sales/:id` - Get sale by ID
- `GET /api/sales/daily-summary` - Daily summary

### Inventory
- `GET /api/inventory/products` - Get all products
- `POST /api/inventory/products` - Create product
- `PUT /api/inventory/products/:id` - Update product
- `DELETE /api/inventory/products/:id` - Delete product
- `GET /api/inventory/low-stock` - Get low stock items

### Finance
- `POST /api/finance/expenses` - Create expense
- `GET /api/finance/transactions` - Get transactions
- `GET /api/finance/summary` - Financial summary
- `GET /api/finance/monthly-analytics` - Monthly analytics

### Procurement
- `GET /api/procurement/vendors` - Get vendors
- `POST /api/procurement/vendors` - Create vendor
- `GET /api/procurement/purchase-requests` - Get PRs
- `POST /api/procurement/purchase-requests` - Create PR
- `POST /api/procurement/purchase-requests/:id/approve` - Approve PR
- `POST /api/procurement/purchase-requests/:id/reject` - Reject PR

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Create Pull Request

## 📄 License

MIT License

## 👨‍💻 Author

Built with ❤️ using Clean Architecture principles

## 🐛 Known Issues

None at the moment. Please report issues on GitHub.

## 🔮 Future Enhancements

- [ ] Real-time notifications
- [ ] Advanced reporting
- [ ] Multi-location support
- [ ] Mobile app
- [ ] Barcode scanning
- [ ] Customer loyalty program
- [ ] Email notifications
- [ ] Export to PDF/Excel
- [ ] Advanced analytics with ML
- [ ] Multi-currency support
