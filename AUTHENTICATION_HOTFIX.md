# 🔧 Authentication System Hotfix - Complete Guide

## ✅ What Was Fixed

### Backend Fixes

1. **Enhanced CORS Configuration**
   - Added explicit CORS headers for Authorization
   - Enabled credentials support
   - Allowed all origins for development
   - Added OPTIONS method support

2. **Automatic User Seeding**
   - Auto-creates admin user if database is empty
   - Username: `admin`
   - Password: `admin123`
   - Prevents "no users" error

3. **Enhanced Error Handling**
   - Try-catch blocks in all auth methods
   - Detailed logging for debugging
   - Graceful audit log failures
   - Proper error messages returned to frontend

4. **Debug Logging**
   - Request/response logging
   - Password verification logging
   - JWT token creation logging
   - Database query logging

5. **New Endpoints**
   - `GET /api/health` - Health check
   - `POST /api/auth/test-login` - Debug endpoint

6. **Password Hashing**
   - Verified `generate_password_hash()` usage
   - Verified `check_password_hash()` usage
   - Proper Werkzeug integration

### Frontend Fixes

1. **Enhanced Error Handling**
   - Console logging for all API calls
   - Detailed error messages
   - Network error detection
   - CORS error detection

2. **Better User Feedback**
   - Loading states
   - Success/error toasts
   - Detailed error messages
   - Console debugging

3. **API Client Improvements**
   - Request/response logging
   - Timeout configuration (10s)
   - Better error handling
   - CORS-friendly configuration

4. **Auth Context Improvements**
   - localStorage persistence
   - Error recovery
   - Better state management
   - Debug logging

## 🚀 Quick Start

### 1. Start Backend

```bash
cd backend
python run.py
```

**Expected Output:**
```
Initializing database...
Database tables created/verified
Current user count: 0
No users found. Creating default admin user...
✅ Default admin user created successfully!
   Username: admin
   Password: admin123
Database already has 1 user(s)
Existing users:
  - admin (admin) - Active: True
============================================================
🍔 BurgerPOS Backend Server Starting...
============================================================
Server: http://localhost:5000
API Base: http://localhost:5000/api
Health Check: http://localhost:5000/api/health
============================================================
```

### 2. Test Backend Health

```bash
curl http://localhost:5000/api/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "message": "BurgerPOS API is running"
}
```

### 3. Test Login Endpoint

```bash
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

**Expected Response:**
```json
{
  "user_exists": true,
  "username": "admin",
  "role": "admin",
  "is_active": true,
  "password_valid": true
}
```

### 4. Test Actual Login

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

**Expected Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 1,
    "username": "admin",
    "email": "admin@burgerpos.com",
    "role": "admin",
    "is_active": true,
    "created_at": "2026-05-09T..."
  }
}
```

### 5. Start Frontend

```bash
cd frontend
npm run dev
```

### 6. Test Frontend Login

1. Open http://localhost:3000/login
2. Enter credentials:
   - Username: `admin`
   - Password: `admin123`
3. Click "Sign In"
4. Should redirect to dashboard

## 🔍 Debugging Checklist

### Backend Debugging

#### 1. Check Database Connection
```bash
# In backend directory
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); print('DB URI:', app.config['SQLALCHEMY_DATABASE_URI'])"
```

#### 2. Check Users in Database
```bash
python -c "from app import create_app, db; from app.models import User; app = create_app(); app.app_context().push(); users = User.query.all(); print(f'Users: {len(users)}'); [print(f'  - {u.username} ({u.role})') for u in users]"
```

#### 3. Test Password Hash
```bash
python -c "from werkzeug.security import generate_password_hash, check_password_hash; h = generate_password_hash('admin123'); print('Hash:', h); print('Valid:', check_password_hash(h, 'admin123'))"
```

#### 4. Check Flask Routes
```bash
python -c "from app import create_app; app = create_app(); [print(f'{rule.endpoint}: {rule.rule}') for rule in app.url_map.iter_rules()]"
```

#### 5. Check Backend Logs
Look for these in terminal:
- `=== LOGIN REQUEST RECEIVED ===`
- `Login attempt for username: admin`
- `User found: admin, checking password...`
- `Password valid for user: admin`
- `Login successful for user: admin`

### Frontend Debugging

#### 1. Open Browser Console
Press F12 and check Console tab

#### 2. Look for These Logs
- `API Client initialized with base URL: http://localhost:5000/api`
- `AuthContext: Checking stored credentials`
- `AuthContext: Login attempt { username: 'admin' }`
- `API Request: POST /auth/login`
- `API Response: 200 /auth/login`
- `AuthContext: Login response received`
- `AuthContext: Storing credentials`

#### 3. Check Network Tab
- Look for POST request to `/api/auth/login`
- Status should be 200
- Response should contain `access_token` and `user`

#### 4. Check localStorage
In Console:
```javascript
console.log('Token:', localStorage.getItem('access_token'));
console.log('User:', localStorage.getItem('user'));
```

## 🐛 Common Issues & Solutions

### Issue 1: "No users found" / Login fails

**Cause:** Database is empty

**Solution:**
```bash
cd backend
python run.py  # Will auto-create admin user
```

### Issue 2: CORS Error

**Symptoms:**
- Console shows: `Access to XMLHttpRequest blocked by CORS policy`
- Network tab shows failed request

**Solution:**
Backend already has enhanced CORS. Check:
1. Backend is running on port 5000
2. Frontend is accessing correct URL
3. No firewall blocking

### Issue 3: "Invalid username or password"

**Debug Steps:**
```bash
# Test if user exists
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Check response:
# - user_exists: should be true
# - password_valid: should be true
```

### Issue 4: Network Error / Timeout

**Symptoms:**
- Console shows: `Error: timeout of 10000ms exceeded`
- Or: `Error: Network Error`

**Solution:**
1. Check backend is running: `curl http://localhost:5000/api/health`
2. Check firewall settings
3. Try different port if 5000 is blocked

### Issue 5: JWT Token Not Working

**Debug:**
```bash
# Test with token
TOKEN="your_token_here"
curl -X GET http://localhost:5000/api/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

### Issue 6: Database Connection Failed

**Symptoms:**
- Backend shows: `sqlalchemy.exc.OperationalError`

**Solution:**
1. Check PostgreSQL is running
2. Verify credentials in `backend/config.py`
3. Create database: `createdb burger_pos`

## 📊 Database Schema Verification

### Check Tables Exist
```sql
-- Connect to database
psql -U postgres -d burger_pos

-- List tables
\dt

-- Expected tables:
-- users
-- employees
-- products
-- sales
-- sale_items
-- finance_transactions
-- purchase_requests
-- vendors
-- inventory_movements
-- audit_logs
```

### Check Users Table
```sql
SELECT id, username, role, is_active FROM users;
```

**Expected:**
```
 id | username | role  | is_active
----+----------+-------+-----------
  1 | admin    | admin | t
```

## 🔐 Security Checklist

- ✅ Passwords hashed with Werkzeug
- ✅ JWT tokens with expiration
- ✅ CORS configured for development
- ✅ SQL injection prevented (SQLAlchemy ORM)
- ✅ Input validation on all endpoints
- ✅ Audit logging enabled
- ⚠️ Change SECRET_KEY in production
- ⚠️ Change JWT_SECRET_KEY in production
- ⚠️ Restrict CORS origins in production

## 📝 Environment Configuration

### Backend `.env`
```env
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key-here
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/burger_pos
```

### Frontend `.env`
```env
VITE_API_URL=http://localhost:5000/api
```

## 🧪 Testing Endpoints

### 1. Health Check
```bash
curl http://localhost:5000/api/health
```

### 2. Test Login (Debug)
```bash
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### 3. Login
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### 4. Get Current User
```bash
TOKEN="your_token_here"
curl -X GET http://localhost:5000/api/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

### 5. Logout
```bash
TOKEN="your_token_here"
curl -X POST http://localhost:5000/api/auth/logout \
  -H "Authorization: Bearer $TOKEN"
```

## 📈 Success Indicators

### Backend
- ✅ Server starts without errors
- ✅ Health check returns 200
- ✅ Admin user auto-created
- ✅ Login returns JWT token
- ✅ Logs show successful authentication

### Frontend
- ✅ Login page loads
- ✅ No CORS errors in console
- ✅ Login redirects to dashboard
- ✅ Token stored in localStorage
- ✅ User info displayed in sidebar

## 🎯 Next Steps

1. **Test with seed data:**
   ```bash
   cd backend
   python seed_data.py
   ```

2. **Test all user roles:**
   - admin / admin123
   - cashier1 / cashier123
   - finance1 / finance123
   - procurement1 / procurement123

3. **Test protected routes:**
   - Navigate to different pages
   - Verify role-based access
   - Test logout functionality

4. **Production deployment:**
   - Change SECRET_KEY
   - Change JWT_SECRET_KEY
   - Restrict CORS origins
   - Use production database
   - Enable HTTPS

## 📞 Support

If issues persist:

1. Check backend logs in terminal
2. Check browser console (F12)
3. Check network tab for failed requests
4. Run test endpoints with curl
5. Verify database connection
6. Check PostgreSQL is running

## 🎉 Verification

Run this complete test:

```bash
# 1. Backend health
curl http://localhost:5000/api/health

# 2. Test login endpoint
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 3. Actual login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 4. Frontend (in browser)
# - Open http://localhost:3000/login
# - Login with admin/admin123
# - Should redirect to dashboard
```

All tests should pass! ✅
