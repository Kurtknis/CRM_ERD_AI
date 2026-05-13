"""
Export Service for Reports and Documents
Handles PDF generation, Excel exports, and printable documents
"""

import os
import io
from datetime import datetime, date
from flask import send_file, request
from app import db
from app.models.export_history import ExportHistory
from app.services.logging_service import enterprise_logger
from app.utils.api_errors import ApiError
import logging

# Safe optional imports
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    pd = None
    HAS_PANDAS = False

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

logger = logging.getLogger(__name__)

class ExportService:
    """Comprehensive export service for reports and documents"""
    
    @staticmethod
    def export_inventory_to_excel(branch_id, start_date=None, end_date=None, user_id=None):
        """Export inventory data to Excel format with tracking"""
        export_record = None
        try:
            # Check dependencies
            if not HAS_PANDAS:
                raise ApiError(
                    "Pandas is not installed. Please install pandas>=2.2.3",
                    code="PANDAS_MISSING",
                    status_code=500
                )
            
            from app.models.product import Product
            from flask_jwt_extended import get_jwt_identity
            
            # Get user ID if not provided
            if not user_id:
                try:
                    user_id = get_jwt_identity()
                except:
                    user_id = 1  # Default system user
            
            # Create export record
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'inventory_report_{timestamp}.xlsx'
            
            export_record = ExportHistory.create_export_record(
                export_type='inventory_excel',
                file_name=filename,
                user_id=user_id,
                branch_id=branch_id,
                parameters={'start_date': start_date.isoformat() if start_date else None, 
                           'end_date': end_date.isoformat() if end_date else None},
                ip_address=request.remote_addr if request else None,
                user_agent=request.headers.get('User-Agent') if request else None
            )
            
            # Get inventory data
            query = Product.query.filter_by(branch_id=branch_id, is_active=True)
            products = query.all()
            
            # Prepare data for Excel
            data = []
            for product in products:
                data.append({
                    'Product ID': product.id,
                    'Name': product.name,
                    'SKU': product.sku,
                    'Category': product.category,
                    'Current Stock': product.stock_quantity,
                    'Min Stock Level': product.min_stock_level,
                    'Max Stock Level': product.max_stock_level,
                    'Reorder Point': product.reorder_point,
                    'Reorder Quantity': product.reorder_quantity,
                    'Unit Price': float(product.price),
                    'Unit Cost': float(product.cost),
                    'Profit Margin (%)': product.profit_margin,
                    'Inventory Value': float(product.stock_quantity * product.cost),
                    'Days Since Last Sale': product.days_since_last_sale,
                    'Turnover Rate': float(product.turnover_rate or 0),
                    'Status': 'Active' if product.is_active else 'Inactive',
                    'Low Stock': 'Yes' if product.is_low_stock else 'No',
                    'Dead Stock': 'Yes' if product.is_dead_stock else 'No',
                    'Fast Moving': 'Yes' if product.is_fast_moving else 'No',
                    'Slow Moving': 'Yes' if product.is_slow_moving else 'No'
                })
            
            # Create DataFrame
            df = pd.DataFrame(data)
            
            # Create Excel file in memory
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                # Main inventory sheet
                df.to_excel(writer, sheet_name='Inventory', index=False)
                
                # Summary sheet
                summary_data = {
                    'Metric': [
                        'Total Products',
                        'Total Inventory Value',
                        'Low Stock Products',
                        'Out of Stock Products',
                        'Dead Stock Products',
                        'Fast Moving Products',
                        'Average Profit Margin'
                    ],
                    'Value': [
                        len(products),
                        sum(p.stock_quantity * float(p.cost) for p in products),
                        len([p for p in products if p.is_low_stock]),
                        len([p for p in products if p.stock_quantity == 0]),
                        len([p for p in products if p.is_dead_stock]),
                        len([p for p in products if p.is_fast_moving]),
                        sum(p.profit_margin for p in products) / len(products) if products else 0
                    ]
                }
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                
                # Get workbook and worksheet for formatting
                workbook = writer.book
                worksheet = writer.sheets['Inventory']
                
                # Add formatting
                header_format = workbook.add_format({
                    'bold': True,
                    'text_wrap': True,
                    'valign': 'top',
                    'fg_color': '#D7E4BD',
                    'border': 1
                })
                
                # Apply header format
                for col_num, value in enumerate(df.columns.values):
                    worksheet.write(0, col_num, value, header_format)
                
                # Adjust column widths
                column_widths = {
                    'A': 10, 'B': 25, 'C': 15, 'D': 15, 'E': 12, 'F': 15,
                    'G': 15, 'H': 12, 'I': 15, 'J': 12, 'K': 12, 'L': 15,
                    'M': 20, 'N': 12, 'O': 12, 'P': 10, 'Q': 10, 'R': 10, 'S': 12
                }
                
                for col, width in column_widths.items():
                    worksheet.set_column(f'{col}:{col}', width)
            
            output.seek(0)
            file_size = output.getbuffer().nbytes
            
            # Update export record with success
            if export_record:
                export_record.mark_completed(
                    record_count=len(products),
                    validation_status='passed'
                )
                export_record.file_size = file_size
                db.session.commit()
            
            # Log export event
            enterprise_logger.log_export(
                export_type='inventory_excel',
                user_id=user_id,
                branch_id=branch_id,
                file_size=file_size,
                details={'record_count': len(products), 'file_name': filename}
            )
            
            return output, filename, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            
        except Exception as e:
            logger.error(f"Excel export error: {str(e)}")
            
            # Update export record with failure
            if export_record:
                export_record.mark_failed(str(e))
                db.session.commit()
            
            return None, None, None
    
    @staticmethod
    def export_sales_to_excel(branch_id, start_date=None, end_date=None):
        """Export sales data to Excel format"""
        try:
            from app.models.sale import Sale, SaleItem
            from sqlalchemy import and_
            
            # Parse dates
            if start_date:
                start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            if end_date:
                end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            
            # Get sales data
            query = Sale.query.filter_by(branch_id=branch_id, status='completed')
            if start_date:
                query = query.filter(Sale.created_at >= start_date)
            if end_date:
                query = query.filter(Sale.created_at <= end_date)
            
            sales = query.order_by(Sale.created_at.desc()).all()
            
            # Prepare sales data
            sales_data = []
            for sale in sales:
                sales_data.append({
                    'Invoice Number': sale.invoice_number,
                    'Date': sale.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'Cashier': sale.cashier.username if sale.cashier else 'Unknown',
                    'Customer Name': sale.customer_name or 'Walk-in',
                    'Subtotal': float(sale.subtotal),
                    'Tax Amount': float(sale.tax_amount),
                    'Discount Amount': float(sale.discount_amount),
                    'Grand Total': float(sale.grand_total),
                    'Payment Method': sale.payment_method,
                    'Payment Status': sale.payment_status,
                    'Order Type': sale.order_type,
                    'Table Number': sale.table_number,
                    'Service Charge': float(sale.service_charge),
                    'Status': sale.status
                })
            
            # Prepare sales items data
            items_data = []
            for sale in sales:
                for item in sale.items:
                    items_data.append({
                        'Invoice Number': sale.invoice_number,
                        'Date': sale.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                        'Product ID': item.product_id,
                        'Product Name': item.product_name,
                        'SKU': item.product.sku if item.product else 'N/A',
                        'Category': item.product.category if item.product else 'N/A',
                        'Quantity': item.quantity,
                        'Unit Price': float(item.unit_price),
                        'Unit Cost': float(item.unit_cost),
                        'Subtotal': float(item.subtotal),
                        'Profit': float(item.unit_price - item.unit_cost) * item.quantity,
                        'Profit Margin (%)': ((item.unit_price - item.unit_cost) / item.unit_price * 100) if item.unit_price > 0 else 0
                    })
            
            # Create Excel file in memory
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                # Sales summary sheet
                sales_df = pd.DataFrame(sales_data)
                sales_df.to_excel(writer, sheet_name='Sales Summary', index=False)
                
                # Sales items sheet
                items_df = pd.DataFrame(items_data)
                items_df.to_excel(writer, sheet_name='Sales Items', index=False)
                
                # Summary statistics
                summary_data = {
                    'Metric': [
                        'Total Sales',
                        'Total Revenue',
                        'Total Tax',
                        'Total Discount',
                        'Average Order Value',
                        'Total Items Sold',
                        'Total Profit',
                        'Average Profit Margin',
                        'Payment Methods',
                        'Top Selling Day'
                    ],
                    'Value': [
                        len(sales),
                        sum(sale.grand_total for sale in sales),
                        sum(sale.tax_amount for sale in sales),
                        sum(sale.discount_amount for sale in sales),
                        sum(sale.grand_total for sale in sales) / len(sales) if sales else 0,
                        sum(item.quantity for sale in sales for item in sale.items),
                        sum((item.unit_price - item.unit_cost) * item.quantity for sale in sales for item in sale.items),
                        sum(((item.unit_price - item.unit_cost) / item.unit_price * 100) for sale in sales for item in sale.items if item.unit_price > 0) / len([item for sale in sales for item in sale.items if item.unit_price > 0]) if sales else 0,
                        len(set(sale.payment_method for sale in sales)),
                        max(set(sale.created_at.date() for sale in sales), key=lambda d: sum(sale.grand_total for sale in sales if sale.created_at.date() == d)).strftime('%Y-%m-%d') if sales else 'N/A'
                    ]
                }
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                
                # Format sheets
                workbook = writer.book
                
                # Format sales summary
                sales_worksheet = writer.sheets['Sales Summary']
                header_format = workbook.add_format({
                    'bold': True,
                    'text_wrap': True,
                    'valign': 'top',
                    'fg_color': '#D7E4BD',
                    'border': 1
                })
                
                for col_num, value in enumerate(sales_df.columns.values):
                    sales_worksheet.write(0, col_num, value, header_format)
                
                # Adjust column widths
                sales_worksheet.set_column('A:A', 15)
                sales_worksheet.set_column('B:B', 20)
                sales_worksheet.set_column('C:C', 15)
                sales_worksheet.set_column('D:D', 20)
                sales_worksheet.set_column('E:L', 12)
            
            output.seek(0)
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'sales_report_{timestamp}.xlsx'
            
            return output, filename, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            
        except Exception as e:
            logger.error(f"Sales Excel export error: {str(e)}")
            return None, None, None
    
    @staticmethod
    def generate_inventory_pdf_report(branch_id, start_date=None, end_date=None):
        """Generate inventory report in PDF format"""
        try:
            from app.models.product import Product
            
            # Get inventory data
            products = Product.query.filter_by(branch_id=branch_id, is_active=True).all()
            
            # Create PDF in memory
            output = io.BytesIO()
            doc = SimpleDocTemplate(output, pagesize=A4)
            story = []
            
            # Get styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                spaceAfter=30,
                alignment=TA_CENTER
            )
            
            # Title
            story.append(Paragraph("Inventory Report", title_style))
            story.append(Spacer(1, 12))
            
            # Report info
            report_date = datetime.now().strftime('%B %d, %Y')
            story.append(Paragraph(f"<b>Generated on:</b> {report_date}", styles['Normal']))
            story.append(Paragraph(f"<b>Branch ID:</b> {branch_id}", styles['Normal']))
            story.append(Spacer(1, 12))
            
            # Summary statistics
            total_products = len(products)
            total_value = sum(p.stock_quantity * float(p.cost) for p in products)
            low_stock_count = len([p for p in products if p.is_low_stock])
            out_of_stock_count = len([p for p in products if p.stock_quantity == 0])
            
            summary_data = [
                ['Metric', 'Value'],
                ['Total Products', str(total_products)],
                ['Total Inventory Value', f'Rp {total_value:,.0f}'],
                ['Low Stock Products', str(low_stock_count)],
                ['Out of Stock Products', str(out_of_stock_count)]
            ]
            
            summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(summary_table)
            story.append(Spacer(1, 20))
            
            # Detailed inventory table
            story.append(Paragraph("Detailed Inventory", styles['Heading2']))
            story.append(Spacer(1, 12))
            
            # Prepare table data
            table_data = [['Product', 'SKU', 'Stock', 'Min Stock', 'Unit Price', 'Total Value', 'Status']]
            
            for product in products[:20]:  # Limit to first 20 products for PDF
                status = 'Low Stock' if product.is_low_stock else 'OK'
                if product.stock_quantity == 0:
                    status = 'Out of Stock'
                
                table_data.append([
                    product.name[:20],  # Truncate long names
                    product.sku,
                    str(product.stock_quantity),
                    str(product.min_stock_level),
                    f'Rp {float(product.price):,.0f}',
                    f'Rp {product.stock_quantity * float(product.cost):,.0f}',
                    status
                ])
            
            # Create table
            inventory_table = Table(table_data, colWidths=[2*inch, 1*inch, 0.8*inch, 0.8*inch, 0.8*inch, 1*inch, 0.8*inch])
            inventory_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8)
            ]))
            
            story.append(inventory_table)
            
            # Build PDF
            doc.build(story)
            output.seek(0)
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'inventory_report_{timestamp}.pdf'
            
            return output, filename, 'application/pdf'
            
        except Exception as e:
            logger.error(f"PDF export error: {str(e)}")
            return None, None, None
    
    @staticmethod
    def generate_sales_receipt_pdf(sale_id):
        """Generate printable sales receipt"""
        try:
            from app.models.sale import Sale
            
            sale = Sale.query.get_or_404(sale_id)
            
            # Create PDF in memory
            output = io.BytesIO()
            doc = SimpleDocTemplate(output, pagesize=A4, topMargin=0.5*inch)
            story = []
            
            # Get styles
            styles = getSampleStyleSheet()
            
            # Company header
            story.append(Paragraph("BurgerPOS Enterprise", styles['Heading1']))
            story.append(Paragraph("Multi-Branch Restaurant Management", styles['Normal']))
            story.append(Paragraph(f"Branch: {sale.branch.name if sale.branch else 'Main Branch'}", styles['Normal']))
            story.append(Spacer(1, 12))
            
            # Receipt header
            story.append(Paragraph("SALES RECEIPT", styles['Heading2']))
            story.append(Spacer(1, 12))
            
            # Receipt details
            receipt_data = [
                ['Invoice Number:', sale.invoice_number],
                ['Date:', sale.created_at.strftime('%Y-%m-%d %H:%M:%S')],
                ['Cashier:', sale.cashier.username if sale.cashier else 'Unknown'],
                ['Customer:', sale.customer_name or 'Walk-in'],
                ['Payment Method:', sale.payment_method],
                ['Order Type:', sale.order_type]
            ]
            
            for label, value in receipt_data:
                story.append(Paragraph(f"<b>{label}</b> {value}", styles['Normal']))
            
            story.append(Spacer(1, 20))
            
            # Line separator
            story.append(Paragraph("=" * 50, styles['Normal']))
            story.append(Spacer(1, 12))
            
            # Items table
            items_data = [['Item', 'Qty', 'Price', 'Total']]
            
            for item in sale.items:
                items_data.append([
                    item.product_name[:25],  # Truncate long names
                    str(item.quantity),
                    f'Rp {float(item.unit_price):,.0f}',
                    f'Rp {float(item.subtotal):,.0f}'
                ])
            
            items_table = Table(items_data, colWidths=[2.5*inch, 0.5*inch, 1*inch, 1*inch])
            items_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(items_table)
            story.append(Spacer(1, 20))
            
            # Totals
            story.append(Paragraph("=" * 50, styles['Normal']))
            
            totals_data = [
                ['Subtotal:', f'Rp {float(sale.subtotal):,.0f}'],
                ['Tax:', f'Rp {float(sale.tax_amount):,.0f}'],
                ['Discount:', f'Rp {float(sale.discount_amount):,.0f}'],
                ['GRAND TOTAL:', f'Rp {float(sale.grand_total):,.0f}']
            ]
            
            for label, value in totals_data:
                if 'GRAND TOTAL' in label:
                    story.append(Paragraph(f"<b>{label}</b> {value}", styles['Heading3']))
                else:
                    story.append(Paragraph(f"{label} {value}", styles['Normal']))
            
            story.append(Spacer(1, 20))
            
            # Payment details
            if sale.cash_received:
                story.append(Paragraph(f"Cash Received: Rp {float(sale.cash_received):,.0f}", styles['Normal']))
                story.append(Paragraph(f"Change: Rp {float(sale.change_amount):,.0f}", styles['Normal']))
            
            story.append(Spacer(1, 20))
            story.append(Paragraph("=" * 50, styles['Normal']))
            story.append(Spacer(1, 12))
            
            # Footer
            story.append(Paragraph("Thank you for your business!", styles['Normal']))
            story.append(Paragraph("Please come again", styles['Normal']))
            
            # Build PDF
            doc.build(story)
            output.seek(0)
            
            # Generate filename
            timestamp = sale.created_at.strftime('%Y%m%d_%H%M%S')
            filename = f'receipt_{sale.invoice_number}_{timestamp}.pdf'
            
            return output, filename, 'application/pdf'
            
        except Exception as e:
            logger.error(f"Receipt PDF generation error: {str(e)}")
            return None, None, None
    
    @staticmethod
    def export_financial_report_to_excel(branch_id, start_date=None, end_date=None):
        """Export comprehensive financial report to Excel"""
        try:
            from app.services.financial_intelligence import FinancialIntelligenceService
            
            # Get financial data
            report = FinancialIntelligenceService.generate_financial_report(branch_id, start_date, end_date)
            
            if not report:
                return None, None, None
            
            # Create Excel file in memory
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                # SKU Profitability sheet
                if report.get('sku_profitability'):
                    sku_df = pd.DataFrame(report['sku_profitability'])
                    sku_df.to_excel(writer, sheet_name='SKU Profitability', index=False)
                
                # COGS Analysis sheet
                if report.get('cogs_analysis'):
                    cogs_data = report['cogs_analysis']
                    cogs_summary = pd.DataFrame([
                        ['Total COGS', cogs_data['total_cogs']],
                        ['Sales COGS', cogs_data['sales_cogs']],
                        ['Adjustment COGS', cogs_data['adjustment_cogs']],
                        ['Procurement COGS', cogs_data['procurement_cogs']]
                    ], columns=['Cost Type', 'Amount'])
                    cogs_summary.to_excel(writer, sheet_name='COGS Summary', index=False)
                    
                    # COGS by category
                    if cogs_data.get('cogs_by_category'):
                        category_df = pd.DataFrame(cogs_data['cogs_by_category'])
                        category_df.to_excel(writer, sheet_name='COGS by Category', index=False)
                
                # Cashflow Projections sheet
                if report.get('cashflow_projection'):
                    projections = report['cashflow_projection']['projections']
                    cashflow_df = pd.DataFrame(projections)
                    cashflow_df.to_excel(writer, sheet_name='Cashflow Projections', index=False)
                
                # Expense Ratios sheet
                if report.get('expense_ratios'):
                    expenses = report['expense_ratios']['expenses_by_category']
                    expense_df = pd.DataFrame(expenses)
                    expense_df.to_excel(writer, sheet_name='Expense Ratios', index=False)
                
                # Operating Costs sheet
                if report.get('operating_costs'):
                    costs = report['operating_costs']['cost_breakdown']
                    cost_data = []
                    for cost_type, data in costs.items():
                        cost_data.append([cost_type.title(), data['amount'], data['percentage']])
                    cost_df = pd.DataFrame(cost_data, columns=['Cost Type', 'Amount', 'Percentage'])
                    cost_df.to_excel(writer, sheet_name='Operating Costs', index=False)
                
                # Summary sheet
                summary_data = {
                    'Metric': [
                        'Total Products Analyzed',
                        'Profitable Products',
                        'Profitability Rate (%)',
                        'Total Revenue',
                        'Total Expenses',
                        'Net Profit',
                        'Profit Margin (%)',
                        'Operating Margin (%)'
                    ],
                    'Value': [
                        report['summary']['total_products_analyzed'],
                        report['summary']['profitable_products'],
                        report['summary']['profitability_rate'],
                        report.get('expense_ratios', {}).get('revenue', 0),
                        report.get('expense_ratios', {}).get('total_expenses', 0),
                        report.get('expense_ratios', {}).get('net_profit', 0),
                        report.get('expense_ratios', {}).get('profit_margin', 0),
                        report.get('operating_costs', {}).get('operating_margin', 0)
                    ]
                }
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Executive Summary', index=False)
            
            output.seek(0)
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'financial_report_{timestamp}.xlsx'
            
            return output, filename, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            
        except Exception as e:
            logger.error(f"Financial Excel export error: {str(e)}")
            return None, None, None
    
    @staticmethod
    def create_export_file(export_type, branch_id, **kwargs):
        """Main export function that routes to appropriate export method"""
        export_methods = {
            'inventory_excel': ExportService.export_inventory_to_excel,
            'sales_excel': ExportService.export_sales_to_excel,
            'inventory_pdf': ExportService.generate_inventory_pdf_report,
            'financial_excel': ExportService.export_financial_report_to_excel,
            'sales_receipt_pdf': ExportService.generate_sales_receipt_pdf
        }
        
        method = export_methods.get(export_type)
        if not method:
            logger.error(f"Unknown export type: {export_type}")
            return None, None, None
        
        if export_type == 'sales_receipt_pdf':
            return method(kwargs.get('sale_id'))
        else:
            return method(branch_id, kwargs.get('start_date'), kwargs.get('end_date'))
