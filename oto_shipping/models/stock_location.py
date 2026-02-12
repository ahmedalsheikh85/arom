from odoo import models, fields, api


class StockLocation(models.Model):
    _inherit = 'stock.location'

    oto_warehouse_id = fields.Char(string='OTO Warehouse ID', help='Warehouse ID in OTO Shipping system')