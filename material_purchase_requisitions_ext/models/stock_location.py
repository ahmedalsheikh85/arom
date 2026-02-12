from odoo import models, api, fields


class StockLocation(models.Model):
    _inherit = 'stock.location'
    
    responsible_user_ids = fields.Many2many('res.users', string='Responsible Users | Approvals')
    user_ids = fields.Many2many('res.users', string='Responsible Users', relation='stock_location_res_users_rel_2')
    

