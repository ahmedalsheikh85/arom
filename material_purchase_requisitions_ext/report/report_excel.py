from odoo import models, fields
import zoneinfo
from dateutil.tz import tzlocal

class RequisitionLinesReport(models.AbstractModel):
    _name = 'report.material_purchase_requisitions_ext.requisition_report'
    _inherit = 'report.report_xlsx.abstract'
    
    def set_column_width(self, workbook, worksheet):
        worksheet.set_column(0, 1, 1)
        worksheet.set_column(2, 2, 1)
        worksheet.set_column(3, 4, 15)
        worksheet.set_column(5, 5, 30)
        worksheet.set_column(6, 7, 25)
        worksheet.set_column(8, 9, 20)
        
        worksheet.set_column(11, 12, 20)
        worksheet.set_column(13, 13, 20)
        worksheet.set_column(14, 14, 25)
        worksheet.set_column(15, 15, 20)
        worksheet.set_column(16, 18, 30)
    
    def generate_xlsx_report(self, workbook, data, objs):
        format0 = workbook.add_format({'font_size': 14, 'align': 'center', 'bold': True})
        format1 = workbook.add_format({'font_size': 10, 'align': 'center', 'bold': True})
        format2 = workbook.add_format({'font_size': 12, 'align': 'center', 'bold': False, 'num_format': '#,##0.00'})
        format2_date = workbook.add_format({'font_size': 12, 'align': 'center', 'bold': False, 'num_format': 'yyyy-mm-dd hh:mm:ss'})
        worksheet = workbook.add_worksheet("Lines")
        self.set_column_width(workbook, worksheet)
        lines = []
        for requisition in objs:
            selections = requisition._fields['state'].selection
            state = ''
            for selection in selections:
                if selection[0] == requisition.state:
                    state = selection[1]
                    break
            
            for line in requisition.requisition_line_ids:
                lines.append({
                    'name': requisition.name,
                    'ref': line.product_id.default_code,
                    'driver': requisition.driver_id.name or '',
                    'plate_number': requisition.vehicle_id.license_plate or '',
                    'product': line.product_id.name,
                    'quantity': line.qty,
                    'cost': line.product_id.standard_price,
                    'available_qty': line.available_qty,
                    'first_delivered': line.delivered_qty,
                    'second_delivered': line.second_delivered_qty,
                    'total_cost': line.delivered_qty * line.product_id.standard_price,
                    'effective_date': requisition.delivery_picking_id.date_done,
                    'source': requisition.location_id.display_name or '',
                    'destination': requisition.dest_location_id.display_name or '',
                    'date': str(requisition.request_date),
                    'state': state
                })
        worksheet.merge_range(0, 3, 0, 5, 'Requisitions Transfer Details', format0)
        worksheet.write(1, 4, 'Date', format0)
        worksheet.write(1, 5, str(fields.Datetime.now(tzlocal())), format0)
        worksheet.write(3, 3, 'Order No.', format0)
        worksheet.write(3, 4, 'Date', format0)
        worksheet.write(3, 5, 'Reference', format0)
        worksheet.write(3, 6, 'Driver Name', format0)
        worksheet.write(3, 7, 'Car Plate Number', format0)
        worksheet.write(3, 8, 'Effective Date', format0)
        worksheet.write(3, 9, 'Product', format0)
        worksheet.write(3, 10, 'Quantity', format0)
        worksheet.write(3, 11, 'Cost', format0)
        worksheet.write(3, 12, 'Available Quantity', format0)
        worksheet.write(3, 13, 'First Delivered Qty', format0)
        worksheet.write(3, 14, 'Second Delivered Qty', format0)
        worksheet.write(3, 15, 'Total Cost', format0)
        worksheet.write(3, 16, 'Source', format0)
        worksheet.write(3, 17, 'Destination', format0)
        worksheet.write(3, 18, 'Status', format0)
        row = 4
        for line in lines:
            worksheet.write(row, 3, line['name'], format2)
            worksheet.write(row, 4, line['date'], format2)
            worksheet.write(row, 5, line['ref'], format2)
            worksheet.write(row, 6, line['driver'], format2)
            worksheet.write(row, 7, line['plate_number'], format2)
            worksheet.write(row, 8, line['effective_date'], format2_date)
            worksheet.write(row, 9, line['product'], format2)
            worksheet.write(row, 10, line['quantity'], format2)
            worksheet.write(row, 11, line['cost'], format2)
            worksheet.write(row, 12, line['available_qty'], format2)
            worksheet.write(row, 13, line['first_delivered'], format2)
            worksheet.write(row, 14, line['second_delivered'], format2)
            worksheet.write(row, 15, line['total_cost'], format2)
            worksheet.write(row, 16, line['source'], format2)
            worksheet.write(row, 17, line['destination'], format2)
            worksheet.write(row, 18, line['state'], format2)
            row += 1
        
        