from app import db
from app.models import FinanceTransaction, Sale
from datetime import datetime, timedelta
from sqlalchemy import func, extract
from decimal import Decimal

class FinanceService:
    """Finance service layer"""
    
    @staticmethod
    def create_expense(category, amount, description, user_id, reference_type=None, reference_id=None):
        """Create expense transaction"""
        transaction = FinanceTransaction(
            transaction_type='expense',
            category=category,
            amount=amount,
            description=description,
            reference_type=reference_type,
            reference_id=reference_id,
            created_by=user_id
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        return transaction.to_dict(), None
    
    @staticmethod
    def get_transactions(transaction_type=None, start_date=None, end_date=None, page=1, per_page=20):
        """Get finance transactions with filters"""
        query = FinanceTransaction.query
        
        if transaction_type:
            query = query.filter_by(transaction_type=transaction_type)
        if start_date:
            query = query.filter(FinanceTransaction.transaction_date >= start_date)
        if end_date:
            query = query.filter(FinanceTransaction.transaction_date <= end_date)
        
        query = query.order_by(FinanceTransaction.transaction_date.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'transactions': [t.to_dict() for t in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }, None
    
    @staticmethod
    def get_financial_summary(start_date=None, end_date=None):
        """Get financial summary with revenue, expenses, and profit"""
        query = FinanceTransaction.query
        
        if start_date:
            query = query.filter(FinanceTransaction.transaction_date >= start_date)
        if end_date:
            query = query.filter(FinanceTransaction.transaction_date <= end_date)
        
        transactions = query.all()
        
        total_revenue = sum(
            t.amount for t in transactions 
            if t.transaction_type == 'revenue' and t.category != 'profit'
        )
        total_expenses = sum(
            t.amount for t in transactions 
            if t.transaction_type == 'expense'
        )
        total_profit = sum(
            t.amount for t in transactions 
            if t.transaction_type == 'revenue' and t.category == 'profit'
        )
        
        net_profit = total_revenue - total_expenses
        
        return {
            'total_revenue': float(total_revenue),
            'total_expenses': float(total_expenses),
            'gross_profit': float(total_profit),
            'net_profit': float(net_profit),
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': end_date.isoformat() if end_date else None
        }, None
    
    @staticmethod
    def get_monthly_analytics(year=None, month=None):
        """Get monthly financial analytics"""
        if not year:
            year = datetime.utcnow().year
        if not month:
            month = datetime.utcnow().month
        
        # Get transactions for the month
        transactions = FinanceTransaction.query.filter(
            extract('year', FinanceTransaction.transaction_date) == year,
            extract('month', FinanceTransaction.transaction_date) == month
        ).all()
        
        # Calculate metrics
        revenue = sum(t.amount for t in transactions if t.transaction_type == 'revenue' and t.category != 'profit')
        expenses = sum(t.amount for t in transactions if t.transaction_type == 'expense')
        profit = sum(t.amount for t in transactions if t.transaction_type == 'revenue' and t.category == 'profit')
        
        # Get daily breakdown
        daily_data = db.session.query(
            func.date(FinanceTransaction.transaction_date).label('date'),
            func.sum(FinanceTransaction.amount).label('amount')
        ).filter(
            extract('year', FinanceTransaction.transaction_date) == year,
            extract('month', FinanceTransaction.transaction_date) == month,
            FinanceTransaction.transaction_type == 'revenue',
            FinanceTransaction.category != 'profit'
        ).group_by(func.date(FinanceTransaction.transaction_date)).all()
        
        return {
            'year': year,
            'month': month,
            'total_revenue': float(revenue),
            'total_expenses': float(expenses),
            'gross_profit': float(profit),
            'net_profit': float(revenue - expenses),
            'daily_revenue': [{'date': str(d.date), 'amount': float(d.amount)} for d in daily_data]
        }, None
    
    @staticmethod
    def get_expense_by_category(start_date=None, end_date=None):
        """Get expenses grouped by category"""
        query = db.session.query(
            FinanceTransaction.category,
            func.sum(FinanceTransaction.amount).label('total')
        ).filter(
            FinanceTransaction.transaction_type == 'expense'
        )
        
        if start_date:
            query = query.filter(FinanceTransaction.transaction_date >= start_date)
        if end_date:
            query = query.filter(FinanceTransaction.transaction_date <= end_date)
        
        results = query.group_by(FinanceTransaction.category).all()
        
        return [
            {'category': r.category, 'total': float(r.total)}
            for r in results
        ], None
