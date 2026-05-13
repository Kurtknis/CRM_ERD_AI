"""
Export Routes for Reports and Documents
Handles PDF generation, Excel exports, and printable documents
"""

from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.employee import Employee
from app.services.export_service import ExportService
from app.utils.api_response import success, fail
from app.utils.decorators import role_required
import logging

logger = logging.getLogger(__name__)

export_bp = Blueprint('export', __name__)

@export_bp.route('/inventory/excel', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def export_inventory_excel():
    """Export inventory data to Excel"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        output, filename, mimetype = ExportService.export_inventory_to_excel(
            branch_id, start_date, end_date
        )
        
        if not output:
            return fail("Failed to generate Excel export", status_code=500)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        logger.error(f"Inventory Excel export error: {str(e)}")
        return fail("Failed to export inventory to Excel", details=str(e))

@export_bp.route('/sales/excel', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def export_sales_excel():
    """Export sales data to Excel"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        output, filename, mimetype = ExportService.export_sales_to_excel(
            branch_id, start_date, end_date
        )
        
        if not output:
            return fail("Failed to generate Excel export", status_code=500)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        logger.error(f"Sales Excel export error: {str(e)}")
        return fail("Failed to export sales to Excel", details=str(e))

@export_bp.route('/inventory/pdf', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def export_inventory_pdf():
    """Export inventory report to PDF"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        output, filename, mimetype = ExportService.generate_inventory_pdf_report(
            branch_id, start_date, end_date
        )
        
        if not output:
            return fail("Failed to generate PDF report", status_code=500)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        logger.error(f"Inventory PDF export error: {str(e)}")
        return fail("Failed to export inventory to PDF", details=str(e))

@export_bp.route('/financial/excel', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def export_financial_excel():
    """Export financial report to Excel"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        output, filename, mimetype = ExportService.export_financial_report_to_excel(
            branch_id, start_date, end_date
        )
        
        if not output:
            return fail("Failed to generate financial Excel export", status_code=500)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        logger.error(f"Financial Excel export error: {str(e)}")
        return fail("Failed to export financial report to Excel", details=str(e))

@export_bp.route('/receipt/<int:sale_id>/pdf', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'cashier'])
def export_receipt_pdf(sale_id):
    """Generate printable sales receipt"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        # Check if user can access this sale
        from app.models.sale import Sale
        sale = Sale.query.get_or_404(sale_id)
        
        if not _can_access_branch(employee, sale.branch_id):
            return fail("Access denied to this sale", status_code=403)
        
        output, filename, mimetype = ExportService.generate_sales_receipt_pdf(sale_id)
        
        if not output:
            return fail("Failed to generate receipt PDF", status_code=500)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        logger.error(f"Receipt PDF export error: {str(e)}")
        return fail("Failed to generate receipt PDF", details=str(e))

@export_bp.route('/analytics/excel', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager', 'finance'])
def export_analytics_excel():
    """Export comprehensive analytics data to Excel"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get analytics data from various services
        from app.services.inventory_intelligence import InventoryIntelligenceService
        from app.services.financial_intelligence import FinancialIntelligenceService
        
        # Create comprehensive analytics export
        import pandas as pd
        import io
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            # Inventory Intelligence
            inventory_report = InventoryIntelligenceService.generate_inventory_report(branch_id)
            if inventory_report:
                # SKU analysis
                if inventory_report.get('product_analysis'):
                    sku_df = pd.DataFrame(inventory_report['product_analysis'])
                    # Flatten nested data for Excel
                    flattened_sku = []
                    for sku in sku_df.to_dict('records'):
                        flat_sku = {
                            'product_id': sku['product_id'],
                            'product_name': sku['product_name'],
                            'sku': sku['sku'],
                            'category': sku['category'],
                            'current_stock': sku['current_stock'],
                            'demand_analysis_avg_daily_demand': sku['demand_analysis'].get('avg_daily_demand', 0),
                            'demand_analysis_confidence_score': sku['demand_analysis'].get('confidence_score', 0),
                            'reorder_recommendation_should_reorder': sku['reorder_recommendation'].get('should_reorder', False),
                            'reorder_recommendation_urgency': sku['reorder_recommendation'].get('urgency', 'low')
                        }
                        flattened_sku.append(flat_sku)
                    
                    sku_flat_df = pd.DataFrame(flattened_sku)
                    sku_flat_df.to_excel(writer, sheet_name='SKU Analysis', index=False)
                
                # Reorder recommendations
                if inventory_report.get('reorder_recommendations'):
                    reorder_df = pd.DataFrame(inventory_report['reorder_recommendations'])
                    reorder_flat_df = pd.DataFrame([
                        {
                            'product_id': rec['product_id'],
                            'product_name': rec['product_name'],
                            'current_stock': rec['current_stock'],
                            'should_reorder': rec['reorder_recommendation']['should_reorder'],
                            'reorder_point': rec['reorder_recommendation']['reorder_point'],
                            'reorder_quantity': rec['reorder_recommendation']['reorder_quantity'],
                            'urgency': rec['reorder_recommendation']['urgency']
                        }
                        for rec in reorder_df.to_dict('records')
                    ])
                    reorder_flat_df.to_excel(writer, sheet_name='Reorder Recommendations', index=False)
                
                # Dead stock
                if inventory_report.get('dead_stock_products'):
                    dead_stock_df = pd.DataFrame(inventory_report['dead_stock_products'])
                    dead_stock_df.to_excel(writer, sheet_name='Dead Stock', index=False)
                
                # Fast moving
                if inventory_report.get('fast_moving_products'):
                    fast_moving_df = pd.DataFrame(inventory_report['fast_moving_products'])
                    fast_moving_df.to_excel(writer, sheet_name='Fast Moving', index=False)
            
            # Financial Intelligence
            financial_report = FinancialIntelligenceService.generate_financial_report(branch_id, start_date, end_date)
            if financial_report:
                # SKU profitability
                if financial_report.get('sku_profitability'):
                    profit_df = pd.DataFrame(financial_report['sku_profitability'])
                    profit_df.to_excel(writer, sheet_name='SKU Profitability', index=False)
                
                # COGS analysis
                if financial_report.get('cogs_analysis'):
                    cogs_data = financial_report['cogs_analysis']
                    cogs_summary = pd.DataFrame([
                        ['Total COGS', cogs_data['total_cogs']],
                        ['Sales COGS', cogs_data['sales_cogs']],
                        ['Adjustment COGS', cogs_data['adjustment_cogs']],
                        ['Procurement COGS', cogs_data['procurement_cogs']]
                    ], columns=['Cost Type', 'Amount'])
                    cogs_summary.to_excel(writer, sheet_name='COGS Summary', index=False)
                
                # Cashflow projections
                if financial_report.get('cashflow_projection'):
                    projections = financial_report['cashflow_projection']['projections']
                    cashflow_df = pd.DataFrame(projections)
                    cashflow_df.to_excel(writer, sheet_name='Cashflow Projections', index=False)
            
            # Executive Summary
            summary_data = {
                'Metric': [
                    'Total Products',
                    'Low Stock Products',
                    'Dead Stock Products',
                    'Fast Moving Products',
                    'Reorder Recommendations',
                    'Total Inventory Value',
                    'Average Profit Margin',
                    'Total COGS',
                    'Projected Monthly Cashflow'
                ],
                'Value': [
                    inventory_report['summary']['total_products'] if inventory_report else 0,
                    inventory_report['summary']['low_stock_products'] if inventory_report else 0,
                    inventory_report['summary']['dead_stock_products'] if inventory_report else 0,
                    inventory_report['summary']['fast_moving_products'] if inventory_report else 0,
                    inventory_report['summary']['reorder_recommendations'] if inventory_report else 0,
                    inventory_report['summary']['total_inventory_value'] if inventory_report else 0,
                    financial_report['summary']['profitability_rate'] if financial_report else 0,
                    financial_report.get('cogs_analysis', {}).get('total_cogs', 0) if financial_report else 0,
                    financial_report.get('cashflow_projection', {}).get('summary', {}).get('average_monthly_cashflow', 0) if financial_report else 0
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Executive Summary', index=False)
        
        output.seek(0)
        
        # Generate filename
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'analytics_report_{timestamp}.xlsx'
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        logger.error(f"Analytics Excel export error: {str(e)}")
        return fail("Failed to export analytics to Excel", details=str(e))

@export_bp.route('/procurement/excel', methods=['GET'])
@jwt_required()
@role_required(['admin', 'manager'])
def export_procurement_excel():
    """Export procurement data to Excel"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        branch_id = request.args.get('branch_id', employee.branch_id, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Check access permissions
        if not _can_access_branch(employee, branch_id):
            return fail("Access denied to this branch", status_code=403)
        
        # Get procurement data
        from app.models import PurchaseRequest, PurchaseOrder, PurchaseInvoice
        from sqlalchemy import and_
        
        # Parse dates
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        # Create comprehensive procurement export
        import pandas as pd
        import io
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            # Purchase Requests
            pr_query = PurchaseRequest.query.filter_by(branch_id=branch_id)
            if start_date:
                pr_query = pr_query.filter(PurchaseRequest.request_date >= start_date)
            if end_date:
                pr_query = pr_query.filter(PurchaseRequest.request_date <= end_date)
            
            prs = pr_query.all()
            
            pr_data = []
            for pr in prs:
                pr_data.append({
                    'PR Number': pr.pr_number,
                    'Title': pr.title,
                    'Status': pr.status,
                    'Workflow Stage': pr.workflow_stage,
                    'Priority': pr.priority,
                    'Category': pr.category,
                    'Request Date': pr.request_date.strftime('%Y-%m-%d %H:%M:%S'),
                    'Needed By': pr.needed_by_date.strftime('%Y-%m-%d') if pr.needed_by_date else '',
                    'Requested By': pr.requester.username if pr.requester else '',
                    'Approved By': pr.approver.username if pr.approver else '',
                    'Approved At': pr.approved_at.strftime('%Y-%m-%d %H:%M:%S') if pr.approved_at else '',
                    'Estimated Total': float(pr.estimated_total) if pr.estimated_total else 0,
                    'PO Number': pr.po_number or '',
                    'Notes': pr.notes or ''
                })
            
            if pr_data:
                pr_df = pd.DataFrame(pr_data)
                pr_df.to_excel(writer, sheet_name='Purchase Requests', index=False)
            
            # Purchase Orders
            po_query = PurchaseOrder.query.filter_by(branch_id=branch_id)
            if start_date:
                po_query = po_query.filter(PurchaseOrder.order_date >= start_date)
            if end_date:
                po_query = po_query.filter(PurchaseOrder.order_date <= end_date)
            
            pos = po_query.all()
            
            po_data = []
            for po in pos:
                po_data.append({
                    'PO Number': po.po_number,
                    'PR Number': po.purchase_request.pr_number if po.purchase_request else '',
                    'Vendor': po.vendor.name if po.vendor else '',
                    'Order Date': po.order_date.strftime('%Y-%m-%d %H:%M:%S'),
                    'Expected Delivery': po.expected_delivery_date.strftime('%Y-%m-%d') if po.expected_delivery_date else '',
                    'Actual Delivery': po.actual_delivery_date.strftime('%Y-%m-%d') if po.actual_delivery_date else '',
                    'Subtotal': float(po.subtotal),
                    'Tax Amount': float(po.tax_amount),
                    'Shipping Cost': float(po.shipping_cost),
                    'Total Amount': float(po.total_amount),
                    'Status': po.status,
                    'Payment Terms': po.payment_terms or '',
                    'Created By': po.creator.username if po.creator else '',
                    'Approved By': po.approver.username if po.approver else ''
                })
            
            if po_data:
                po_df = pd.DataFrame(po_data)
                po_df.to_excel(writer, sheet_name='Purchase Orders', index=False)
            
            # Invoices
            invoice_query = PurchaseInvoice.query.join(PurchaseOrder).filter(PurchaseOrder.branch_id == branch_id)
            if start_date:
                invoice_query = invoice_query.filter(PurchaseInvoice.invoice_date >= start_date.date())
            if end_date:
                invoice_query = invoice_query.filter(PurchaseInvoice.invoice_date <= end_date.date())
            
            invoices = invoice_query.all()
            
            invoice_data = []
            for invoice in invoices:
                invoice_data.append({
                    'Invoice Number': invoice.invoice_number,
                    'PO Number': invoice.purchase_order.po_number if invoice.purchase_order else '',
                    'Invoice Date': invoice.invoice_date.strftime('%Y-%m-%d'),
                    'Due Date': invoice.due_date.strftime('%Y-%m-%d') if invoice.due_date else '',
                    'Subtotal': float(invoice.subtotal),
                    'Tax Amount': float(invoice.tax_amount),
                    'Shipping Cost': float(invoice.shipping_cost),
                    'Total Amount': float(invoice.total_amount),
                    'Status': invoice.status,
                    'Payment Status': invoice.payment_status,
                    'Paid Amount': float(invoice.paid_amount),
                    'Outstanding Amount': invoice.outstanding_amount,
                    'Paid Date': invoice.paid_date.strftime('%Y-%m-%d %H:%M:%S') if invoice.paid_date else '',
                    'Payment Method': invoice.payment_method or '',
                    'Approved By': invoice.approver.username if invoice.approver else ''
                })
            
            if invoice_data:
                invoice_df = pd.DataFrame(invoice_data)
                invoice_df.to_excel(writer, sheet_name='Invoices', index=False)
            
            # Summary
            summary_data = {
                'Metric': [
                    'Total Purchase Requests',
                    'Pending Requests',
                    'Approved Requests',
                    'Total Purchase Orders',
                    'Pending Orders',
                    'Completed Orders',
                    'Total Invoices',
                    'Unpaid Invoices',
                    'Total Procurement Value',
                    'Outstanding Amount'
                ],
                'Value': [
                    len(prs),
                    len([pr for pr in prs if pr.status == 'submitted']),
                    len([pr for pr in prs if pr.status == 'approved']),
                    len(pos),
                    len([po for po in pos if po.status in ['draft', 'sent']]),
                    len([po for po in pos if po.status == 'completed']),
                    len(invoices),
                    len([inv for inv in invoices if inv.payment_status == 'unpaid']),
                    sum(po.total_amount for po in pos),
                    sum(inv.outstanding_amount for inv in invoices)
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        output.seek(0)
        
        # Generate filename
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'procurement_report_{timestamp}.xlsx'
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        logger.error(f"Procurement Excel export error: {str(e)}")
        return fail("Failed to export procurement to Excel", details=str(e))

@export_bp.route('/available-exports', methods=['GET'])
@jwt_required()
def get_available_exports():
    """Get list of available export types for user role"""
    try:
        user_id = get_jwt_identity()
        employee = Employee.query.filter_by(user_id=user_id).first()
        
        if not employee:
            return fail("Employee record not found", status_code=404)
        
        user_role = employee.user.role
        
        # Define available exports by role
        exports_by_role = {
            'admin': [
                {'type': 'inventory_excel', 'name': 'Inventory Report (Excel)', 'description': 'Complete inventory data with analysis'},
                {'type': 'inventory_pdf', 'name': 'Inventory Report (PDF)', 'description': 'Printable inventory summary'},
                {'type': 'sales_excel', 'name': 'Sales Report (Excel)', 'description': 'Detailed sales data and analytics'},
                {'type': 'financial_excel', 'name': 'Financial Report (Excel)', 'description': 'Comprehensive financial analysis'},
                {'type': 'analytics_excel', 'name': 'Analytics Report (Excel)', 'description': 'Complete business intelligence data'},
                {'type': 'procurement_excel', 'name': 'Procurement Report (Excel)', 'description': 'Purchase orders and invoices'},
                {'type': 'receipt_pdf', 'name': 'Sales Receipt (PDF)', 'description': 'Printable sales receipt'}
            ],
            'manager': [
                {'type': 'inventory_excel', 'name': 'Inventory Report (Excel)', 'description': 'Complete inventory data with analysis'},
                {'type': 'inventory_pdf', 'name': 'Inventory Report (PDF)', 'description': 'Printable inventory summary'},
                {'type': 'sales_excel', 'name': 'Sales Report (Excel)', 'description': 'Detailed sales data and analytics'},
                {'type': 'financial_excel', 'name': 'Financial Report (Excel)', 'description': 'Comprehensive financial analysis'},
                {'type': 'analytics_excel', 'name': 'Analytics Report (Excel)', 'description': 'Complete business intelligence data'},
                {'type': 'procurement_excel', 'name': 'Procurement Report (Excel)', 'description': 'Purchase orders and invoices'},
                {'type': 'receipt_pdf', 'name': 'Sales Receipt (PDF)', 'description': 'Printable sales receipt'}
            ],
            'finance': [
                {'type': 'inventory_excel', 'name': 'Inventory Report (Excel)', 'description': 'Complete inventory data with analysis'},
                {'type': 'sales_excel', 'name': 'Sales Report (Excel)', 'description': 'Detailed sales data and analytics'},
                {'type': 'financial_excel', 'name': 'Financial Report (Excel)', 'description': 'Comprehensive financial analysis'},
                {'type': 'analytics_excel', 'name': 'Analytics Report (Excel)', 'description': 'Complete business intelligence data'},
                {'type': 'receipt_pdf', 'name': 'Sales Receipt (PDF)', 'description': 'Printable sales receipt'}
            ],
            'cashier': [
                {'type': 'receipt_pdf', 'name': 'Sales Receipt (PDF)', 'description': 'Printable sales receipt'}
            ],
            'procurement': [
                {'type': 'inventory_excel', 'name': 'Inventory Report (Excel)', 'description': 'Complete inventory data with analysis'},
                {'type': 'procurement_excel', 'name': 'Procurement Report (Excel)', 'description': 'Purchase orders and invoices'},
                {'type': 'receipt_pdf', 'name': 'Sales Receipt (PDF)', 'description': 'Printable sales receipt'}
            ]
        }
        
        available_exports = exports_by_role.get(user_role, [])
        
        return success({
            'user_role': user_role,
            'available_exports': available_exports
        })
        
    except Exception as e:
        return fail("Failed to get available exports", details=str(e))

# Helper functions
def _can_access_branch(employee, branch_id):
    """Check if employee can access a branch"""
    # Admin can access all branches
    if employee.user.role == 'admin':
        return True
    
    # Manager can access their branch and managed branches
    if employee.user.role == 'manager':
        if employee.branch_id == branch_id:
            return True
        if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
            return True
    
    # Finance can access all branches for analysis
    if employee.user.role == 'finance':
        return True
    
    # Procurement can access their branch and managed branches
    if employee.user.role == 'procurement':
        if employee.branch_id == branch_id:
            return True
        if employee.is_branch_manager and branch_id in employee.managed_branch_ids:
            return True
    
    # Cashier can only access their own branch
    return employee.branch_id == branch_id
