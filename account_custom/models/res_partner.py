from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _inherit = 'res.partner'
    
    
    credit_limit_type = fields.Selection([('number_of_invoices', 'Unpaid Invoices'), ('amount', 'Amount')], string='Credit Limit Type')
    credit_limit_amount = fields.Float()
    white_black_list = fields.Selection([('whitelist', 'Whitelist'), ('blacklist', 'Blacklist')], string='White/Black List', default='whitelist', required=True, tracking=True)
