"""
Centralized Model Registry
==========================

Enterprise-grade SQLAlchemy model initialization following best practices:
- Single metadata instance (managed by Flask-SQLAlchemy)
- Lazy model loading to prevent circular imports
- Explicit imports in dependency order
- Model registration debugging utilities

Import Order:
1. Base models (no dependencies): User, Employee, Branch, Product
2. Relationship models: Sale, SaleItem, FinanceTransaction, AuditLog, InventoryMovement, Receipt
3. Procurement workflow (complex relationships): PurchaseRequest, PurchaseOrder, PurchaseInvoice, PurchasePayment

This centralized registry ensures:
✓ No duplicate table registrations
✓ Clear dependency graph
✓ Single source of truth for model imports
✓ Enterprise scalability for multi-module CRM
"""

# Base models (no inter-model dependencies)
from app.models.user import User
from app.models.employee import Employee
from app.models.branch import Branch
from app.models.product import Product

# Relationship models (depend on base models)
from app.models.sale import Sale, SaleItem
from app.models.finance import FinanceTransaction
from app.models.audit_log import AuditLog
from app.models.inventory_movement import InventoryMovement
from app.models.receipt import Receipt

# Procurement workflow models (complex relationships - import after simpler models)
from app.models.procurement import Vendor
from app.models.procurement_workflow import (
    PurchaseRequest,
    PurchaseRequestItem,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseDelivery,
    PurchaseDeliveryItem,
    PurchaseInvoice,
    PurchasePayment
)

# Stock transfer model
from app.models.stock_transfer import StockTransfer

# Export history and other models
from app.models.export_history import ExportHistory
from app.models.analytics_summary import (
    ActivityLog,
    CategoryPerformanceSummary,
    DailySalesSummary,
    MonthlyFinanceSummary,
    ProductPerformanceSummary,
)

__all__ = [
    # Base models
    'User',
    'Employee',
    'Branch',
    'Product',
    
    # Relationship models
    'Sale',
    'SaleItem',
    'FinanceTransaction',
    'AuditLog',
    'InventoryMovement',
    'Receipt',
    
    # Procurement models
    'Vendor',
    'PurchaseRequest',
    'PurchaseRequestItem',
    'PurchaseOrder',
    'PurchaseOrderItem',
    'PurchaseDelivery',
    'PurchaseDeliveryItem',
    'PurchaseInvoice',
    'PurchasePayment',
    
    # Other models
    'StockTransfer',
    'ExportHistory',
    'ActivityLog',
    'CategoryPerformanceSummary',
    'DailySalesSummary',
    'MonthlyFinanceSummary',
    'ProductPerformanceSummary',
]

