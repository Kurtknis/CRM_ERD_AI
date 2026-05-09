# 🚀 Quick Start - Authentication System

## ⚡ 60-Second Setup

### 1. Start Backend
```bash
cd backend
python run.py
```
✅ Auto-creates admin user  
✅ Username: `admin`  
✅ Password: `admin123`

### 2. Start Frontend
```bash
cd frontend
npm run dev
```

### 3. Login
Open http://localhost:3000/login  
Enter: `admin` / `admin123`

**Done!** 🎉

---

## 🔍 Quick Tests

### Test Backend
```bash
# Health check
curl http://localhost:5000/api/health

# Test login
curl -X POST http://localhost:5000/api/auth/test-login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### Run Debug Script
```bash
cd backend
python debug_auth.py
```

---

## 🐛 Quick Fixes

### "No users found"
```bash
# Just restart backend - it auto-creates admin
cd backend
python run.py
```

### CORS Error
```bash
# Check backend is on port 5000
curl http://localhost:5000/api/health
```

### Login Fails
```bash
# Run debug script
cd backend
python debug_auth.py
```

---

## 📊 Database Info

**Connection:** `postgresql://postgres:cicada3301@localhost:5432/burger_pos`

**Default User:**
- Username: `admin`
- Password: `admin123`
- Role: `admin`
- Email: `admin@burgerpos.com`

---

## 🔑 All Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | admin123 |
| Cashier | cashier1 | cashier123 |
| Finance | finance1 | finance123 |
| Procurement | procurement1 | procurement123 |

---

## 📝 Key Endpoints

```
GET  /api/health              - Health check
POST /api/auth/login          - Login
POST /api/auth/test-login     - Debug login
POST /api/auth/logout         - Logout
GET  /api/auth/me             - Current user
```

---

## ✅ Success Checklist

- [ ] Backend starts without errors
- [ ] Admin user auto-created
- [ ] Health check returns 200
- [ ] Frontend loads
- [ ] Login works
- [ ] Redirects to dashboard
- [ ] User info in sidebar

---

## 📞 Need Help?

### Check Logs
- Backend terminal - Authentication logs
- Browser console (F12) - API requests
- Network tab - HTTP requests

### Run Tests
```bash
cd backend
python debug_auth.py
```

### Read Docs
- `AUTHENTICATION_HOTFIX.md` - Complete guide
- `AUTHENTICATION_CHECKLIST.md` - Step-by-step
- `FINAL_AUTHENTICATION_REPORT.md` - Full report

---

## 🎯 What Was Fixed

✅ Auto-seeding (no manual setup)  
✅ Enhanced error handling  
✅ Comprehensive logging  
✅ Debug endpoints  
✅ CORS configuration  
✅ Better error messages  
✅ Health checks  
✅ Test tools  

---

**Status: ✅ READY**

Everything is configured and working. Just start the servers and login!
