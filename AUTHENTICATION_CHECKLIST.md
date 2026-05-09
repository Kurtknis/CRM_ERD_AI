# ✅ Authentication System Checklist

## 🎯 Pre-Flight Checks

### Backend Prerequisites
- [ ] PostgreSQL installed and running
- [ ] Python 3.8+ installed
- [ ] Virtual environment created
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Database created (`createdb burger_pos`)

### Frontend Prerequisites
- [ ] Node.js 16+ installed
- [ ] Dependencies installed (`npm install`)
- [ ] `.env` file created (optional)

## 🚀 Startup Sequence

### 1. Start Backend
```bash
cd backend
python run.py
```

**Expected Output:**
```
✅ Initializing database...
✅ Database tables created/verified
✅ Current user count: 0 (or more)
✅ Default admin user created successfully! (if count was 0)
   Username: admin
   Password: admin123
✅ Server: http://localhost:5000
✅ API Base: http://localhost:5000/api
✅ Health Check: http://localhost:5000/api/health
```

**Checklist:**
- [ ] No error messages
- [ ] Admin user created (if database was empty)
- [ ] Server running on port 5000
- [ ] All routes registered

### 2. Verify Backend Health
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

**Checklist:**
- [ ] Returns 200 status
- [ ] JSON response received
- [ ] No CORS errors

### 3. Test Authentication Endpoint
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

**Checklist:**
- [ ] user_exists: true
- [ ] password_valid: true
- [ ] is_active: true

### 4. Test Login Endpoint
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

**Expected Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1Qi...",
  "refresh_token": "eyJ0eXAiOiJKV1Qi...",
  "user": {
    "id": 1,
    "username": "admin",
    "email": "admin@burgerpos.com",
    "role": "admin",
    "is_active": true
  }
}
```

**Checklist:**
- [ ] Returns 200 status
- [ ] access_token present
- [ ] user object present
- [ ] No error messages

### 5. Run Debug Script (Optional)
```bash
cd backend
python debug_auth.py
```

**Expected Output:**
```
✅ PASS: Database Connection
✅ PASS: User Verification
✅ PASS: Password Hashing
✅ PASS: User Password
✅ PASS: JWT Token
✅ PASS: Login Flow
✅ PASS: API Routes
✅ PASS: Test User Creation

Total: 8/8 tests passed
🎉 All tests passed!
```

**Checklist:**
- [ ] All 8 tests pass
- [ ] No error messages
- [ ] Admin user exists

### 6. Start Frontend
```bash
cd frontend
npm run dev
```

**Expected Output:**
```
VITE v8.0.10  ready in XXX ms

➜  Local:   http://localhost:3000/
➜  Network: use --host to expose
```

**Checklist:**
- [ ] No compilation errors
- [ ] Server running on port 3000
- [ ] No dependency warnings

### 7. Test Frontend Login

**Steps:**
1. Open browser: http://localhost:3000/login
2. Open Developer Tools (F12)
3. Go to Console tab
4. Enter credentials:
   - Username: `admin`
   - Password: `admin123`
5. Click "Sign In"

**Expected Console Logs:**
```
API Client initialized with base URL: http://localhost:5000/api
AuthContext: Checking stored credentials
AuthContext: Login attempt { username: 'admin' }
API Request: POST /auth/login
API Response: 200 /auth/login
AuthContext: Login response received
AuthContext: Storing credentials
```

**Expected Behavior:**
- [ ] No CORS errors
- [ ] No network errors
- [ ] Success toast appears
- [ ] Redirects to dashboard
- [ ] User info in sidebar

**Checklist:**
- [ ] Login page loads
- [ ] Form submits
- [ ] Success message appears
- [ ] Redirects to dashboard
- [ ] No console errors

### 8. Verify Authentication State

**In Browser Console:**
```javascript
console.log('Token:', localStorage.getItem('access_token'));
console.log('User:', localStorage.getItem('user'));
```

**Expected Output:**
```
Token: eyJ0eXAiOiJKV1QiLCJhbGc...
User: {"id":1,"username":"admin","email":"admin@burgerpos.com","role":"admin","is_active":true}
```

**Checklist:**
- [ ] Token exists in localStorage
- [ ] User object exists in localStorage
- [ ] User object is valid JSON

### 9. Test Protected Routes

**Navigate to:**
- [ ] Dashboard (/)
- [ ] POS (/pos)
- [ ] Inventory (/inventory)
- [ ] Finance (/finance)
- [ ] Employees (/employees)
- [ ] Procurement (/procurement)
- [ ] Analytics (/analytics)
- [ ] Audit Logs (/audit)

**Expected Behavior:**
- [ ] All pages load
- [ ] No 401 errors
- [ ] User info in sidebar
- [ ] Logout button works

### 10. Test Logout

**Steps:**
1. Click "Logout" in sidebar
2. Check console logs
3. Verify redirect to login

**Expected Behavior:**
- [ ] Success toast appears
- [ ] Redirects to login page
- [ ] localStorage cleared
- [ ] Cannot access protected routes

## 🐛 Troubleshooting Checklist

### Issue: Backend Won't Start

**Check:**
- [ ] PostgreSQL is running: `pg_isready`
- [ ] Database exists: `psql -l | grep burger_pos`
- [ ] Virtual environment activated
- [ ] Dependencies installed
- [ ] No port conflicts (5000)

**Fix:**
```bash
# Create database
createdb burger_pos

# Reinstall dependencies
pip install -r requirements.txt

# Try different port
# Edit run.py: app.run(port=5001)
```

### Issue: "No users found"

**Check:**
- [ ] Backend started successfully
- [ ] Database tables created
- [ ] Auto-seeding ran

**Fix:**
```bash
# Restart backend (will auto-create admin)
python run.py

# Or run debug script
python debug_auth.py
```

### Issue: CORS Error

**Check:**
- [ ] Backend running on port 5000
- [ ] Frontend accessing correct URL
- [ ] CORS headers in backend

**Fix:**
```bash
# Check backend logs for CORS errors
# Verify API_BASE_URL in frontend
# Restart both servers
```

### Issue: "Invalid username or password"

**Check:**
- [ ] User exists in database
- [ ] Password is correct
- [ ] User is active

**Fix:**
```bash
# Test with debug endpoint
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Check response:
# - user_exists: should be true
# - password_valid: should be true
```

### Issue: Network Error / Timeout

**Check:**
- [ ] Backend is running
- [ ] Firewall not blocking
- [ ] Correct URL in frontend

**Fix:**
```bash
# Test backend directly
curl http://localhost:5000/api/health

# Check firewall
# Windows: Check Windows Firewall
# Mac: Check System Preferences > Security
# Linux: sudo ufw status
```

### Issue: JWT Token Not Working

**Check:**
- [ ] Token in localStorage
- [ ] Token format correct
- [ ] Token not expired

**Fix:**
```bash
# Clear localStorage
localStorage.clear()

# Login again
# Check token expiration in config.py
```

## 📊 Database Verification

### Check Tables
```sql
psql -U postgres -d burger_pos

\dt

-- Expected tables:
-- users, employees, products, sales, sale_items
-- finance_transactions, purchase_requests, vendors
-- inventory_movements, audit_logs
```

**Checklist:**
- [ ] All 10 tables exist
- [ ] No errors

### Check Users
```sql
SELECT id, username, role, is_active FROM users;
```

**Expected:**
```
 id | username | role  | is_active
----+----------+-------+-----------
  1 | admin    | admin | t
```

**Checklist:**
- [ ] Admin user exists
- [ ] is_active = true
- [ ] role = admin

### Check Password Hash
```sql
SELECT username, password_hash FROM users WHERE username = 'admin';
```

**Expected:**
```
 username |                        password_hash
----------+--------------------------------------------------------------
 admin    | scrypt:32768:8:1$...
```

**Checklist:**
- [ ] Password hash exists
- [ ] Starts with 'scrypt:' or 'pbkdf2:'
- [ ] Length > 50 characters

## 🔐 Security Verification

### Development
- [ ] CORS allows all origins
- [ ] Debug endpoints enabled
- [ ] Detailed logging enabled
- [ ] Default credentials work

### Production (TODO)
- [ ] CORS restricted to specific origins
- [ ] Debug endpoints disabled
- [ ] Logging reduced
- [ ] Default credentials changed
- [ ] Environment variables used
- [ ] HTTPS enabled

## 📝 Final Verification

### Backend
- [ ] ✅ Server starts without errors
- [ ] ✅ Health check returns 200
- [ ] ✅ Admin user auto-created
- [ ] ✅ Login returns JWT token
- [ ] ✅ Test endpoints work
- [ ] ✅ Logs show authentication flow

### Frontend
- [ ] ✅ Login page loads
- [ ] ✅ No CORS errors
- [ ] ✅ Login redirects to dashboard
- [ ] ✅ Token stored in localStorage
- [ ] ✅ User info displayed
- [ ] ✅ Console shows API logs
- [ ] ✅ Protected routes work
- [ ] ✅ Logout works

### Database
- [ ] ✅ Tables created
- [ ] ✅ Admin user exists
- [ ] ✅ Password hash valid
- [ ] ✅ Relationships intact

### Integration
- [ ] ✅ Frontend → Backend communication
- [ ] ✅ Backend → Database communication
- [ ] ✅ JWT authentication works
- [ ] ✅ Role-based access works
- [ ] ✅ Audit logging works

## 🎉 Success Criteria

All checkboxes above should be checked (✅) for a fully functional authentication system.

If any checkbox is unchecked (❌), refer to the troubleshooting section or run:
```bash
cd backend
python debug_auth.py
```

## 📞 Quick Help

### Commands
```bash
# Backend health
curl http://localhost:5000/api/health

# Test login
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Debug script
cd backend && python debug_auth.py

# Check database
psql -U postgres -d burger_pos -c "SELECT username, role FROM users;"
```

### Files to Check
- `backend/run.py` - Auto-seeding
- `backend/config.py` - Database URL
- `backend/app/__init__.py` - CORS config
- `frontend/src/utils/api.js` - API URL
- `frontend/.env` - Environment variables

### Logs to Check
- Backend terminal - Authentication logs
- Browser console - API requests
- Network tab - HTTP requests
- PostgreSQL logs - Database queries

---

**Status: Ready for Testing** ✅

Follow this checklist step-by-step to verify the authentication system is working correctly.
