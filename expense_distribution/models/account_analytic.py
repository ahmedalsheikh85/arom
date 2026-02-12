from odoo import fields, models

class AccountAnalyticAccount(models.Model):
    _inherit = 'account.analytic.account'
    
    employee_count = fields.Integer(string="Number of Employees",default=1,help="Number of employees in this department")
    area_sqm = fields.Float(string="Area (sqm)",default=1.0,help="Area used in square meters")