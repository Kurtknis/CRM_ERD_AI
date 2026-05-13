# JWT Authentication - Quick Reference

## 🔐 Authentication Components

### Frontend (React)

| Component | Location | Purpose |
|-----------|----------|---------|
| Auth Utilities | `src/utils/auth.js` | Token/user management functions |
| API Client | `src/utils/api.js` | Axios + JWT interceptors |
| AuthContext | `src/context/AuthContext.jsx` | React auth state management |
| ProtectedRoute | `src/components/auth/ProtectedRoute.jsx` | Route protection & RBAC |
| Login Page | `src/pages/Login.jsx` | User login form |

### Backend (Flask)

| Component | Location | Purpose |
|-----------|----------|---------|
| JWT Config | `config.py` | Token settings |
| JWT Handlers | `app/__init__.py` | Error handlers for JWT |
| Auth Routes | `app/routes/auth_routes.py` | Login/logout/me endpoints |
| Auth Service | `app/services/auth_service.py` | Token generation logic |

---

## 📊 Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         User Login                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Login Page (username/password)                            │
│         ↓                                                   │
│  AuthContext.login()                                       │
│         ↓                                                   │
│  POST /api/auth/login (axios)                             │
│         ↓                                                   │
│  Backend validates credentials                            │
│         ↓                                                   │
│  Returns: {access_token, refresh_token, user}            │
│         ↓                                                   │
│  localStorage.setItem('access_token', token)             │
│         ↓                                                   │
│  Redirect to /dashboard                                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│              Protected API Request                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  dashboardAPI.getStats()                                  │
│         ↓                                                   │
│  axios.get('/dashboard/stats')                            │
│         ↓                                                   │
│  Request Interceptor:                                     │
│    - Get token from localStorage                          │
│    - Add: Authorization: Bearer <token>                   │
│         ↓                                                   │
│  Backend receives request:                                │
│    - Extract token from Authorization header              │
│    - Validate JWT signature & expiration                  │
│    - Extract user_id from token claims                    │
│         ↓                                                   │
│  If valid:                                                │
│    - Execute endpoint logic                               │
│    - Return 200 OK + data                                │
│  If invalid:                                              │
│    - Return 401 Unauthorized + error code                │
│         ↓                                                   │
│  Response Interceptor (Frontend):                         │
│  If 401:                                                  │
│    - Clear localStorage                                   │
│    - Redirect to /login                                   │
│  If 200:                                                  │
│    - Display data                                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Key Functions

### Auth Utilities (`src/utils/auth.js`)

```javascript
// Token Management
saveToken(token)                   // Save access token
getToken()                         // Get access token  
removeToken()                      // Clear all auth data

// User Data
saveUser(user)                     // Save user object
getUser()                          // Get user object

// Auth State
isAuthenticated()                  // Is user logged in?
hasValidToken()                    // Does token exist?

// User Info
getUserRole()                      // Get user's role
getUserId()                        // Get user's ID
getUsername()                      // Get user's username

// Permissions
hasRole(role)                      // Check specific role
hasAnyRole(['admin', 'manager'])   // Check multiple roles
```

### API Interceptor (`src/utils/api.js`)

```javascript
// Request Interceptor
- Gets token from localStorage
- Injects: Authorization: Bearer <token>
- Logs request for debugging

// Response Interceptor
- Handles 401 (expired/invalid token)
  → Clears localStorage
  → Redirects to login
- Retries network errors (2 times)
- Logs errors for debugging
```

### Auth Context (`src/context/AuthContext.jsx`)

```javascript
const { user, loading, login, logout, isAuthenticated } = useAuth();

// Properties
user                  // Current user object
loading               // Loading state
isAuthenticated       // Boolean authentication status
apiHealthy            // Backend connection status

// Methods
login(username, password)    // Login and save token
logout()                     // Logout and clear token
hasRole(role)                // Check user role
canAccess(module, action)    // Check permissions
```

### Protected Route (`src/components/auth/ProtectedRoute.jsx`)

```javascript
// Usage
<ProtectedRoute allowedRoles={['admin', 'manager']}>
  <AdminDashboard />
</ProtectedRoute>

// Behavior
- Shows loading spinner while checking auth
- Redirects to login if not authenticated
- Redirects to unauthorized if wrong role
- Renders component if authorized
```

---

## 🚀 Quick Start

### 1. Start Servers
```bash
# Terminal 1 - Backend
cd backend
python run.py
# Listening on port 5000

# Terminal 2 - Frontend
cd frontend
npm run dev
# Listening on port 3000
```

### 2. Test Login
```bash
# Browser: http://localhost:3000
# Username: admin
# Password: admin123
```

### 3. Verify Token
```javascript
// Browser DevTools Console
localStorage.getItem('access_token')
// Should return: eyJ0eXAiOiJKV1QiLCJhbGc...
```

### 4. Check Network
```
Browser DevTools → Network tab → Refresh
Filter: /api/
Look for requests with:
  Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

---

## ✅ Verification Checklist

Before considering complete:

- [ ] Backend running (port 5000)
- [ ] Frontend running (port 3000)
- [ ] Can login with admin/admin123
- [ ] Token saved to localStorage
- [ ] Dashboard loads (no 401 errors)
- [ ] Network requests have Authorization header
- [ ] Logout clears token
- [ ] Refresh page keeps session
- [ ] Wait 24 hours → token expires → redirected to login

---

## 🐛 Troubleshooting

### Problem: "Missing Authorization Header"
```javascript
// Check 1
const token = localStorage.getItem('access_token');
console.log(token); // Should show JWT string

// Check 2: Clear and login again
localStorage.clear();
// Refresh and log in

// Check 3: Check interceptor
// Open DevTools → Network tab
// Look for Authorization header in requests
```

### Problem: 401 Unauthorized on /dashboard/stats
```bash
# Check 1: Token exists
curl -i http://localhost:5000/api/dashboard/stats
# Should return 401 if no token

# Check 2: With token
curl -i -H "Authorization: Bearer <TOKEN>" \
  http://localhost:5000/api/dashboard/stats
# Should return 200
```

### Problem: CORS error
```javascript
// Check backend CORS config
// Should allow: localhost:3000
// Verify in: app/__init__.py
```

---

## 📝 API Endpoints

### Authentication
| Method | Endpoint | Auth | Returns |
|--------|----------|------|---------|
| POST | `/auth/login` | No | `{access_token, refresh_token, user}` |
| GET | `/auth/me` | Yes | `{user_data}` |
| POST | `/auth/logout` | Yes | `{message}` |

### Protected (Examples)
| Method | Endpoint | Auth | Role |
|--------|----------|------|------|
| GET | `/dashboard/stats` | Yes | Any |
| GET | `/analytics/kpi-summary` | Yes | admin, finance |
| GET | `/procurement/purchase-requests` | Yes | admin, procurement |
| POST | `/sales/checkout` | Yes | admin, cashier |

---

## 🔒 Token Structure

JWT tokens contain 3 parts separated by dots:

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9
.
eyJzdWIiOiIxIiwicm9sZSI6ImFkbWluIiwidXNlcm5hbWUiOiJhZG1pbiIsImlhdCI6MTcwMTA0MDAwMCwiZXhwIjoxNzAxMTI2NDAwfQ
.
SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
```

Parts:
1. **Header** (Base64): `{alg: "HS256", typ: "JWT"}`
2. **Payload** (Base64): `{sub: "1", role: "admin", exp: 1701126400, iat: 1701040000}`
3. **Signature** (SHA256): HMAC of header + payload

---

## 📊 Request/Response Examples

### Login Request
```bash
POST http://localhost:5000/api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "admin123"
}
```

### Login Response
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 1,
    "username": "admin",
    "email": "admin@example.com",
    "role": "admin",
    "is_active": true
  }
}
```

### Protected Request
```bash
GET http://localhost:5000/api/dashboard/stats
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
Content-Type: application/json
```

### Protected Response
```json
{
  "today": {
    "revenue": 12500.00,
    "transactions": 45
  },
  "monthly": {
    "revenue": 350000.00,
    "transactions": 1200
  },
  "inventory": {
    "total_products": 150,
    "low_stock_count": 8
  }
}
```

### Unauthorized Response
```json
{
  "error": "Authorization required",
  "code": "TOKEN_MISSING",
  "message": "Missing Authorization Header"
}
```

---

## 🎯 Testing Scenarios

### Scenario 1: Fresh Login
1. Clear localStorage
2. Go to login page
3. Enter admin/admin123
4. Verify redirect to dashboard
5. Check token in localStorage

### Scenario 2: Session Persistence
1. Login (token saved)
2. Refresh page
3. Verify dashboard still loads
4. Verify token still valid

### Scenario 3: Logout
1. Login (token saved)
2. Click logout
3. Verify redirected to login
4. Verify localStorage cleared
5. Try to access dashboard → redirect to login

### Scenario 4: Expired Token
1. Login (token saved)
2. Delete/invalidate token in localStorage
3. Try API request
4. Verify 401 error
5. Verify redirected to login

---

## 📚 Related Documentation

- [JWT_AUTHENTICATION_SETUP.md](./JWT_AUTHENTICATION_SETUP.md) - Complete setup guide
- [JWT_AUTHENTICATION_SUMMARY.md](./JWT_AUTHENTICATION_SUMMARY.md) - Implementation details
- [FINAL_AUTHENTICATION_REPORT.md](./FINAL_AUTHENTICATION_REPORT.md) - Previous auth work

---

## 🎓 Learning Resources

- JWT Explanation: https://jwt.io/introduction
- Flask-JWT-Extended: https://flask-jwt-extended.readthedocs.io/
- Axios Interceptors: https://axios-http.com/docs/interceptors
- React Context: https://react.dev/learn/passing-data-deeply-with-context

---

Last Updated: May 12, 2026
Status: ✅ Complete and Ready for Testing
