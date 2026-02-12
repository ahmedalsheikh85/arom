from odoo import fields, models


class HrExpense(models.Model):
    _inherit = 'hr.expense'
    
    reference = fields.Char("Bill Reference")
    manager_id = fields.Many2one('hr.employee', default=lambda self: self.env.user.employee_id)
    