# Copyright 2020-22 Manish Kumar Bohra <manishkumarbohra@outlook.com>
# License LGPL-3 - See http://www.gnu.org/licenses/Lgpl-3.0.html

from odoo import api, fields, models

class BulkSalesOrder(models.Model):
    _inherit = 'sale.order'

    def bulk_sales_order_approve(self):
        """this method used to sales order confirmation in bulk."""
        for sales in self:
            sales.action_confirm()
            
    def bulk_sales_order_transfer_validate(self):
        """this method used to validate transfer in bulk."""
        picking_ids = self.env['stock.picking']
        res = False
        for sales in self:
            if sales.picking_ids:
                try:
                    res |= sales.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                except Exception:
                    pass
        # res = picking_ids.button_validate()
        if isinstance(res, dict):
            action = res
            return action
    def open_create_invoice_wizard(self):
        return {
            'name': 'Create Customer Invoice',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.invoice.wizard',
            'view_mode': 'form',
            'target': 'new',
        }


class SaleOrderInvoiceWizard(models.TransientModel):
    _name = 'sale.order.invoice.wizard'
    _description = 'Create Customer Invoice for Selectable Sale Orders'

    def generate_invoices_bulk(self):
        sale_orders = self.env['sale.order'].browse(self._context.get('active_ids', []))
        if sale_orders:
            for order in sale_orders:
                invoice_vals = order._create_invoices()
            return sale_orders.action_view_invoice()