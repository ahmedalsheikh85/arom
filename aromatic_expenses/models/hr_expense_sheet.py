from odoo import models
from odoo.exceptions import UserError


class HrExpenseSheet(models.Model):
    _inherit = 'hr.expense.sheet'
    
    def unlink(self):
        for rec in self:
            if rec.state not in ['draft', 'submit']:
                raise UserError('This report cannot be deleted')
        return super().unlink()