# -*- coding: utf-8 -*-


from odoo import api, fields, models, _
from odoo.exceptions import UserError
import xlwt
import base64
import pytz
from io import BytesIO
from odoo import api, fields, models, _, SUPERUSER_ID

from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError
import base64
from io import StringIO, BytesIO
import xlsxwriter
import time
from datetime import date, datetime
import pytz
import json
import datetime
import io
from odoo import api, fields, models, _
from odoo.tools import date_utils

class StockLocationQuantity(models.TransientModel):
    _name = 'stock.location.quantity.overview'
    _description = 'Stock Location Quantity Overview'


    location_id = fields.Many2one("stock.location", string="Location", required=True)
    company_id = fields.Many2one("res.company", "Company", required=True, readonly=True, default=lambda self: self.env.company)
    hierarchy = fields.Boolean('Location hierarchy')
    product_ids = fields.Many2many('product.product', string='Products')
    all_products = fields.Boolean('All Products')

    def generate_employee_excel_report(self):
        # workbook = xlwt.Workbook(encoding='utf-8')

        filename = 'Employee Excel Report'

        fp = BytesIO()
        workbook = xlsxwriter.Workbook(fp)
        sheet1 = workbook.add_worksheet('name')
        # date_format = xlwt.XFStyle()
        # date_format.num_format_str = 'yyyy/mm/dd'
        comp = self.env.user.company_id.name
        format1 = workbook.add_format(
            {'bold': True, 'font_color': 'black', 'bg_color': 'gray', 'border': 1, 'font_size': '12', })
        format2 = workbook.add_format(
            {'bold': False, 'font_color': 'black', 'bg_color': 'white', 'border': 1, 'font_size': '12', })
        format2.set_align('center')
        format1.set_align('center')
        format2.set_align('vertical center')
        format1.set_align('vertical center')
        format1.set_text_wrap()
        format2.set_text_wrap()
        format0 = workbook.add_format({'font_size': 20, 'align': 'center', 'bold': True})
        format11 = workbook.add_format({'font_size': 12, 'align': 'center', 'bold': True})
        sheet1.merge_range(1, 2, 2, 5, 'Current location Info', format0)
        sheet1.merge_range(3, 2, 3, 5, comp, format11)
        sheet1.merge_range(4, 2, 4, 5, self.location_id.name, format11)
        user = self.env['res.users'].browse(self.env.uid)
        tz = pytz.timezone(user.tz if user.tz else 'UTC')
        times = pytz.utc.localize(datetime.datetime.now()).astimezone(tz)
        sheet1.merge_range(5, 2, 5, 5, 'Report Date: ' + str(times.strftime("%Y-%m-%d %H:%M %p")), format1)
        sheet1.set_column('A:H', 20)

        # format2 = workbook.add_format({'align:center'})
        # format3 = workbook.add_format({'align:center;font_color: black, height :300,bold :True'})
        #
        # sheet1.set_column(0).width = 7000
        # sheet1.set_column(1).width = 7000
        # sheet1.set_column(2).width = 7000
        # sheet1.row(0).height = 250
        # sheet1.row(1).height = 250

        # sheet1.write(2, 2, "From", format1)
        # sheet1.write(2, 3, "To", format1)
        # sheet1.write(3, 2, self.date_from, date_format)
        # sheet1.write(3, 3, self.date_to, date_format)
        # sheet1.write(4, 3, self.location_id.name, format1)
        # if self.employee_id.name:
        #     sheet1.write(6, 3, self.employee_id.parent_id.name, )
        # else:
        #     sheet1.write(6, 3, "   ", )
        # if self.employee_id.department_id.name:
        #     sheet1.write(6, 4, self.employee_id.department_id.name, )
        # else:
        #     sheet1.write(6, 4, "   ", )
        sheet1.write(6, 2, "Internal Reference", format1)
        sheet1.write(6, 3, "Product", format1)
        sheet1.write(6, 4, "Category", format1)
        sheet1.write(6, 5, "Quantity on Han", format1)
        # sheet1.write(8, 3, "Check out", format1)
        # sheet1.write(8, 4, "Time Off", format1)
        # sheet1.write(8, 5, "Permission", format1)
        # sheet1.write(8, 6, "Penalty", format1)
        # sheet1.write(8, 7, "Penalty Status", format1)

        i = 8


        self.ensure_one()
        location_id = self.location_id.id
        if not self.product_ids and not self.all_products:
            raise UserError(_('select a product at least or set All Products indicator either'))
        if self.product_ids and self.all_products:
            raise UserError(_('select a product at least or set All Products indicator either'))
        if self.all_products:
            product_ids = self.env['product.product'].search([('type', '=', 'consu'), ('is_storable', '=', True)])
        else:
            product_ids = self.env['product.product'].search(
                [('active', '=', True), ('id', 'in', self.product_ids.ids), ('type', '=', 'consu'), ('is_storable', '=', True)])
        print(product_ids)
        quants = self.env['stock.quant'].search(
            [('location_id', '=', location_id), ('product_id', 'in', product_ids.ids)])
        for qty in quants:
            variant = qty.product_id.product_template_attribute_value_ids._get_combination_name()

            name = variant and "%s (%s)" % (qty.product_id.name, variant) or qty.product_id.name
            sheet1.write(i, 2, qty.product_id.default_code, format2)
            sheet1.write(i, 3, name, format2)
            sheet1.write(i, 4, qty.product_id.categ_id.name, format2)
            sheet1.write(i, 5, qty.quantity, format2)

            # sheet1.write(i,2,round(time.worked_hours))
            i += 1
        # sheet1.write_merge(0, 1, 0, 2, "Employee Attendance Report", format3)

        workbook.close()
        file_download = base64.b64encode(fp.getvalue())
        fp.close()
        excel_id = self.env['location.excel.class'].create({"datas_fname": filename,
                                                          "file_name": file_download, })

        return {
            "res_id": excel_id.id,
            "name": "Employee Report",
            "view_mode": "form",
            "res_model": "location.excel.class",
            "type": "ir.actions.act_window",
            "view_id": False,
            "target": 'new',
        }


class locationExcel(models.TransientModel):
    _name = "location.excel.class"

    datas_fname = fields.Char('File Name', size=256, readonly=True)
    file_name = fields.Binary('File to Download', readonly=True)




    #

    # def stock_location_overview(self):
    #     self.ensure_one()
    #     location_id = self.location_id.id
    #     if not self.product_ids and not self.all_products:
    #         raise UserError(_('select a product at least or set All Products indicator either'))
    #     if self.product_ids and self.all_products:
    #         raise UserError(_('select a product at least or set All Products indicator either'))
    #     if self.all_products:
    #         product_ids = self.env['product.product'].search([('active', '=', True), ('type', '=', 'product')])
    #     else:
    #         product_ids = self.env['product.product'].search([('active', '=', True), ('id', 'in', self.product_ids.ids), ('type', '=', 'product')])
    #     self.env['stock.quant']._merge_quants()
    #     self.env['stock.quant']._unlink_zero_quants()
    #     domain = [('location_id', '=', location_id), ('product_id', 'in', product_ids.ids)]
    #     if self.hierarchy:
    #         domain = [('location_id', 'child_of', location_id), ('product_id', 'in', product_ids.ids)]
    #     return {
    #         'domain': domain,
    #         'name': _("Stock Location Quantity Overview"),
    #         'res_model': 'stock.quant',
    #         'views': [(self.env.ref('stock_location_quantity_overview.view_stock_location_quantity_overview_tree').id, "tree"),(self.env.ref('stock.view_stock_quant_pivot').id, "pivot")],
    #         'context' : {'search_default_productgroup': 1},
    #         'type': 'ir.actions.act_window',
    #         }
