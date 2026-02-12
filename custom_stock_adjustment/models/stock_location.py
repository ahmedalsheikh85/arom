from odoo import models, fields, api


class StockLocation(models.Model):
    _inherit = 'stock.location'
    
    # users that can see adjustments for this location
    adjustment_user_ids = fields.Many2many(
        'res.users',
        relation='stock_location_adjustment_users_rel',
        column1='location_id',
        column2='user_id',
        string='Adjustment Users',
        help='Users allowed to see stock adjustments for this location'
    )