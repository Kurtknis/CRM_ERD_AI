from app import db
from app.models import PurchaseRequest, Vendor, FinanceTransaction, AuditLog
from app.services.inventory_service import InventoryService
from datetime import datetime

class ProcurementService:
    """Procurement service layer"""
    
    @staticmethod
    def generate_pr_number():
        """Generate unique purchase request number"""
        today = datetime.utcnow()
        prefix = f"PR-{today.strftime('%Y%m%d')}"
        
        last_pr = PurchaseRequest.query.filter(
            PurchaseRequest.pr_number.like(f"{prefix}%")
        ).order_by(PurchaseRequest.id.desc()).first()
        
        if last_pr:
            last_num = int(last_pr.pr_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}-{new_num:04d}"
    
    @staticmethod
    def create_purchase_request(vendor_id, product_id, quantity, unit_cost, user_id, notes=None):
        """Create new purchase request"""
        total_cost = quantity * unit_cost
        pr_number = ProcurementService.generate_pr_number()
        
        pr = PurchaseRequest(
            pr_number=pr_number,
            vendor_id=vendor_id,
            product_id=product_id,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=total_cost,
            status='pending',
            requested_by=user_id,
            notes=notes
        )
        
        db.session.add(pr)
        
        # Audit log
        audit_log = AuditLog(
            user_id=user_id,
            action='create',
            entity_type='purchase_request',
            entity_id=pr.id,
            description=f"Created purchase request {pr_number}"
        )
        db.session.add(audit_log)
        
        db.session.commit()
        
        return pr.to_dict(), None
    
    @staticmethod
    def approve_purchase_request(pr_id, approver_id):
        """
        Approve purchase request
        Flow:
        1. Update PR status
        2. Add stock to inventory
        3. Create expense transaction
        4. Log audit trail
        """
        pr = PurchaseRequest.query.get(pr_id)
        if not pr:
            return None, "Purchase request not found"
        
        if pr.status != 'pending':
            return None, f"Cannot approve PR with status: {pr.status}"
        
        # Update PR
        pr.status = 'approved'
        pr.approved_by = approver_id
        pr.approval_date = datetime.utcnow()
        
        # Add stock to inventory
        InventoryService.add_stock(
            product_id=pr.product_id,
            quantity=pr.quantity,
            reference_type='purchase_request',
            reference_id=pr.id,
            user_id=approver_id,
            notes=f"Stock added from PR {pr.pr_number}"
        )
        
        # Create expense transaction
        expense = FinanceTransaction(
            transaction_type='expense',
            category='procurement',
            amount=pr.total_cost,
            description=f"Purchase request {pr.pr_number} - {pr.product.name}",
            reference_type='purchase_request',
            reference_id=pr.id,
            created_by=approver_id
        )
        db.session.add(expense)
        
        # Audit log
        audit_log = AuditLog(
            user_id=approver_id,
            action='approve',
            entity_type='purchase_request',
            entity_id=pr.id,
            description=f"Approved purchase request {pr.pr_number}"
        )
        db.session.add(audit_log)
        
        db.session.commit()
        
        return pr.to_dict(), None
    
    @staticmethod
    def reject_purchase_request(pr_id, approver_id, notes=None):
        """Reject purchase request"""
        pr = PurchaseRequest.query.get(pr_id)
        if not pr:
            return None, "Purchase request not found"
        
        if pr.status != 'pending':
            return None, f"Cannot reject PR with status: {pr.status}"
        
        pr.status = 'rejected'
        pr.approved_by = approver_id
        pr.approval_date = datetime.utcnow()
        if notes:
            pr.notes = f"{pr.notes}\nRejection reason: {notes}" if pr.notes else f"Rejection reason: {notes}"
        
        # Audit log
        audit_log = AuditLog(
            user_id=approver_id,
            action='reject',
            entity_type='purchase_request',
            entity_id=pr.id,
            description=f"Rejected purchase request {pr.pr_number}"
        )
        db.session.add(audit_log)
        
        db.session.commit()
        
        return pr.to_dict(), None
    
    @staticmethod
    def get_purchase_requests(status=None, page=1, per_page=20):
        """Get purchase requests with filters"""
        query = PurchaseRequest.query
        
        if status:
            query = query.filter_by(status=status)
        
        query = query.order_by(PurchaseRequest.request_date.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'purchase_requests': [pr.to_dict() for pr in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }, None
    
    @staticmethod
    def create_vendor(name, contact_person=None, email=None, phone=None, address=None):
        """Create new vendor"""
        vendor = Vendor(
            name=name,
            contact_person=contact_person,
            email=email,
            phone=phone,
            address=address
        )
        
        db.session.add(vendor)
        db.session.commit()
        
        return vendor.to_dict(), None
    
    @staticmethod
    def get_vendors(is_active=True):
        """Get all vendors"""
        query = Vendor.query
        
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        
        vendors = query.order_by(Vendor.name).all()
        return [vendor.to_dict() for vendor in vendors], None
