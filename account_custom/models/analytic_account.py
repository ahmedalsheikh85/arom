from odoo import models, api, fields


class AccountAnalyticAccount(models.Model):
    _inherit = 'account.analytic.account'
    
    brand_id = fields.Many2one('account.analytic.brand', string="Brand")
    sector_id = fields.Many2one('account.analytic.sector', string="Sector")
    parent_id = fields.Many2one('account.analytic.parent', string="Parent")