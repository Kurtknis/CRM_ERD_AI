# JWT Authentication Flow - Complete Setup Guide

## Overview
This document outlines the complete JWT authentication implementation between the React frontend and Flask backend for the BurgerPOS CRM system.

---

## Frontend Setup

### 1. **Token Storage (localStorage)**
- **Access Token**: `localStorage.setItem('access_token', token)`
- **Refresh Token**: `localStorage.setItem('refresh_token', token)` (optional)
- **User Data**: `localStorage.setItem('user', JSON.stringify(userData))`

### 2. **Auth Utility Functions** (`src/utils/auth.js`)
Created reusable utility functions for token management:
- `saveToken(token)` - Save access token
- `getToken()` - Retrieve access token
- `saveUser(user)` - Save user data
- `getUser()` - Retrieve user data
- `removeToken()` - Clear all auth data
- `isAuthenticated()` - Check if user is logged in
- `getAuthHeader()` - Get Authorization header value
- `getUserRole()` - Get current user's role
- `hasRole(role)` - Check if user has specific role
- `hasAnyRole(roles)` - Check if user has any role from array

### 3. **Axios API Interceptor** (`src/utils/api.js`)
#### Request Interceptor
- Automatically injects `Authorization: Bearer <token>` header
- Only injects token for protected endpoints
- Logs all API requests with token info

#### Response Interceptor
- Handles 401 Unauthorized (expired/invalid token)
  - Clears localStorage
  - Shows error toast
  - Redirects to login
- Handles 403 Forbidden (insufficient permissions)
- Handles network errors with retry logic (2 retries)
- Proper error logging for debugging

### 4. **Authentication Context** (`src/context/AuthContext.jsx`)
Provides React hook `useAuth()` with:
- `user` - Current user object
- `loading` - Loading state
- `isAuthenticated` - Boolean authentication status
- `login(username, password)` - Login method
- `logout()` - Logout method
- `hasRole(role)` - Role checking
- `canAccess(module, action)` - Permission checking

#### Session Validation
- On app mount, validates stored token via `/auth/me`
- Restores user session if token is valid
- Clears credentials if token is invalid/expired

### 5. **Protected Route Component** (`src/components/auth/ProtectedRoute.jsx`)
- Checks authentication before rendering
- Shows loading state while checking auth
- Redirects unauthorized users to login
- Supports role-based access control (RBAC)

### 6. **Login Page** (`src/pages/Login.jsx`)
- Username/password form
- Calls `login()` from AuthContext
- Redirects to dashboard on success
- Shows error toast on failure
- Includes demo credentials

### 7. **Dashboard Integration** (`src/pages/Dashboard.jsx`)
- Protected route wrapping
- Automatic token injection via interceptor
- Proper loading states
- Error handling and fallbacks

### 8. **Environment Configuration** (`.env`)
```
VITE_API_URL=http://localhost:5000/api
```

---

## Backend Setup

### 1. **JWT Configuration** (`config.py`)
```python
JWT_SECRET_KEY = 'jwt-secret-key-change-in-production'
JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
```

### 2. **JWT Error Handlers** (`app/__init__.py`)
Implemented all Flask-JWT-Extended error handlers:
- `@jwt.expired_token_loader` - Token has expired (401)
- `@jwt.invalid_token_loader` - Invalid/malformed token (401)
- `@jwt.unauthorized_loader` - Missing token (401)
- `@jwt.needs_fresh_token_loader` - Non-fresh token required (401)
- `@jwt.revoked_token_loader` - Token has been revoked (401)

All handlers return consistent error response format:
```json
{
  "error": "Human readable error",
  "code": "ERROR_CODE",
  "message": "Optional details"
}
```

### 3. **CORS Configuration** (`app/__init__.py`)
```python
CORS(app,
     resources={
         r"/api/*": {
             "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
             "supports_credentials": True,
             "allow_headers": ["Content-Type", "Authorization", "Accept"],
             "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
             "expose_headers": ["Content-Type", "Authorization"]
         }
     })
```

### 4. **Login Endpoint** (`app/routes/auth_routes.py`)
- `POST /api/auth/login`
- Input: `{ "username": "...", "password": "..." }`
- Output: `{ "access_token": "...", "refresh_token": "...", "user": {...} }`
- Returns 200 on success, 401 on invalid credentials

### 5. **Current User Endpoint** (`app/routes/auth_routes.py`)
- `GET /api/auth/me` (requires JWT)
- Validates token and returns current user data
- Returns 401 if token is missing/invalid

### 6. **Logout Endpoint** (`app/routes/auth_routes.py`)
- `POST /api/auth/logout` (requires JWT)
- Clears session on backend (if tracking)

### 7. **Protected Routes Decorator**
All protected endpoints use:
```python
@auth_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    user_id = get_jwt_identity()
    # ... endpoint logic ...
```

### 8. **Authentication Service** (`app/services/auth_service.py`)
- `AuthService.login(username, password, ip_address, user_agent)`
- Creates JWT tokens with user identity and claims
- Returns: `{ access_token, refresh_token, user }`
- Logs authentication attempt to audit_logs

---

## Complete Authentication Flow

### 1. **User Login**
```
Frontend                          Backend
   |                                |
   |-- POST /auth/login ---------->|
   |     { username, password }    |
   |                                |-- Validate credentials
   |                                |-- Create JWT tokens
   |<-- 200 OK {tokens, user} -----|
   |
   |-- Save tokens to localStorage |
   |-- Save user data              |
   |-- Redirect to dashboard       |
```

### 2. **Authenticated Request**
```
Frontend                          Backend
   |                                |
   |-- GET /dashboard/stats ------>|
   |     Authorization: Bearer xxx |
   |                                |-- Validate JWT
   |                                |-- Extract user_id from token
   |                                |-- Fetch stats
   |<-- 200 OK {stats} ------------|
```

### 3. **Token Expiration**
```
Frontend                          Backend
   |                                |
   |-- GET /protected endpoint ---->|
   |     Authorization: Bearer xxx |
   |                                |-- JWT expired
   |<-- 401 Unauthorized {error} --|
   |
   |-- Clear localStorage
   |-- Redirect to login
```

---

## Testing the Authentication Flow

### 1. **Start Both Servers**
```bash
# Backend (port 5000)
cd backend
python run.py

# Frontend (port 3000)
cd frontend
npm run dev
```

### 2. **Test Login**
```bash
# Using curl
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Response:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin",
    ...
  }
}
```

### 3. **Test Protected Endpoint**
```bash
# With token
curl -X GET http://localhost:5000/api/dashboard/stats \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."

# Response: 200 OK with dashboard stats

# Without token
curl -X GET http://localhost:5000/api/dashboard/stats

# Response: 401 Unauthorized
{
  "error": "Authorization required",
  "code": "TOKEN_MISSING",
  "message": "Missing Authorization Header"
}
```

### 4. **Test Frontend Login**
1. Navigate to http://localhost:3000
2. Use demo credentials:
   - **Admin**: username: `admin`, password: `admin123`
   - **Cashier**: username: `cashier1`, password: `cashier123`
3. After login, verify:
   - Redirects to dashboard
   - localStorage contains `access_token` and `user`
   - Dashboard loads stats (no 401 errors)
   - Browser DevTools Network tab shows `Authorization: Bearer ...` header

### 5. **Test Token Expiration**
```javascript
// In browser console
localStorage.setItem('access_token', 'invalid_token');
// Try to fetch dashboard - should get 401 and redirect to login
```

### 6. **Test Logout**
1. Click logout button
2. Verify localStorage is cleared
3. Redirected to login page
4. Cannot access protected routes

---

## API Endpoints

### Auth Endpoints
| Method | Endpoint | Auth | Purpose |
|--------|----------|------|---------|
| POST | `/api/auth/login` | No | Login and get tokens |
| GET | `/api/auth/me` | Yes | Get current user |
| POST | `/api/auth/logout` | Yes | Logout |
| POST | `/api/auth/register` | No | Register new user |

### Protected Endpoints (require JWT)
| Method | Endpoint | Role |
|--------|----------|------|
| GET | `/api/dashboard/stats` | Any authenticated |
| GET | `/api/analytics/kpi-summary` | finance, admin |
| GET | `/api/procurement/purchase-requests` | procurement, admin |
| POST | `/api/sales/checkout` | cashier, admin |
| And many more... | ... | ... |

---

## Debugging

### 1. **No Authorization Header Sent**
- Check: `localStorage.getItem('access_token')` exists
- Check: Axios interceptor is running (browser DevTools)
- Check: API_BASE_URL is correct in .env
- Solution: Login again, clear localStorage

### 2. **401 Unauthorized Errors**
- Check: Token format is correct `Bearer <token>`
- Check: Token hasn't expired (24 hours by default)
- Check: Backend JWT_SECRET_KEY matches frontend
- Solution: Login again

### 3. **CORS Errors**
- Check: Backend CORS allows frontend origin (localhost:3000)
- Check: Request has `Authorization` header in allow_headers
- Solution: Verify CORS config in `app/__init__.py`

### 4. **404 Not Found on `/auth/me`**
- Check: Backend has `/auth/me` endpoint implemented
- Check: Endpoint has `@jwt_required()` decorator
- Check: Endpoint is registered in blueprint

### 5. **Token Not Persisting**
- Check: localStorage is not disabled
- Check: Private/Incognito mode doesn't clear it
- Solution: Use localStorage for persistent storage

---

## Security Best Practices

1. **JWT Secret** - Change in production
   - Store in environment variable
   - Use strong, random secret
   - Rotate periodically

2. **Token Expiration** - Set reasonable timeouts
   - Access: 24 hours (default)
   - Refresh: 30 days (default)

3. **HTTPS Only** - Use in production
   - Add `Secure` flag to cookies
   - Add `httpOnly` flag for cookies (if used)

4. **CORS Origins** - Whitelist explicitly
   - Don't use wildcard (*) with credentials
   - Specify exact allowed origins

5. **Token Storage** - localStorage vs sessionStorage
   - localStorage: Persists across sessions (current approach)
   - sessionStorage: Cleared when tab closes

6. **Refresh Token Rotation** - Implement in production
   - Current setup uses fixed 30-day expiration
   - Implement token refresh endpoint for better security

---

## Recent Changes

### Files Created
- `/frontend/src/utils/auth.js` - Auth utility functions

### Files Modified
- `/frontend/.env` - Added VITE_API_URL
- `/frontend/src/utils/api.js` - Enhanced interceptors with logging

### Backend Existing (No Changes Needed)
- `/backend/app/__init__.py` - JWT handlers already implemented
- `/backend/app/routes/auth_routes.py` - Login/Me endpoints already implemented
- `/backend/config.py` - JWT config already set

---

## Next Steps

1. **Test the Flow**: Follow testing guide above
2. **Monitor Logs**: Check browser console and server logs for issues
3. **Handle Edge Cases**: Token refresh, expired sessions, network errors
4. **Production Setup**: Update JWT_SECRET_KEY, set HTTPS, configure CORS
5. **User Session Management**: Implement "Remember Me", automatic logout
6. **Token Refresh**: Implement refresh token endpoint for better UX

---

## Troubleshooting Checklist

- [ ] Backend server running on port 5000
- [ ] Frontend server running on port 3000
- [ ] VITE_API_URL set in frontend .env
- [ ] CORS configured in backend __init__.py
- [ ] JWT handlers implemented in backend
- [ ] Login endpoint returns access_token
- [ ] Dashboard endpoint has @jwt_required() decorator
- [ ] Axios interceptor injects Authorization header
- [ ] localStorage stores access_token after login
- [ ] Protected routes check isAuthenticated
- [ ] 401 errors redirect to login page

---

## Summary

This authentication setup provides:
✅ Secure JWT token-based authentication  
✅ Persistent session management via localStorage  
✅ Automatic token injection in API requests  
✅ Protected routes with role-based access control  
✅ Proper error handling and user feedback  
✅ Complete CORS configuration  
✅ JWT expiration and invalid token handling  
✅ Comprehensive logging for debugging  
