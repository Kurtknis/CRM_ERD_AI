# 🚀 Quick Setup Instructions

## Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL 12+

## Step 1: Database Setup

Create PostgreSQL database:
```sql
CREATE DATABASE burger_pos;
```

## Step 2: Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Create .env file
echo DATABASE_URL=postgresql://postgres:postgres@localhost:5432/burger_pos > .env
echo SECRET_KEY=your-secret-key-here >> .env
echo JWT_SECRET_KEY=your-jwt-secret-key-here >> .env

# Seed database
python seed_data.py

# Run server
python run.py
```

Backend runs on: http://localhost:5000

## Step 3: Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env file
echo VITE_API_URL=http://localhost:5000/api > .env

# Run development server
npm run dev
```

Frontend runs on: http://localhost:3000

## Step 4: Login

Use these credentials:
- **Admin**: username=`admin`, password=`admin123`
- **Cashier**: username=`cashier1`, password=`cashier123`
- **Finance**: username=`finance1`, password=`finance123`
- **Procurement**: username=`procurement1`, password=`procurement123`

## 🎉 Done!

Your BurgerPOS system is now running!

## Troubleshooting

### Database Connection Error
- Ensure PostgreSQL is running
- Check DATABASE_URL in backend/.env
- Verify database exists

### Port Already in Use
- Backend: Change port in backend/run.py
- Frontend: Change port in frontend/vite.config.js

### Module Not Found
- Backend: Ensure virtual environment is activated
- Frontend: Run `npm install` again
