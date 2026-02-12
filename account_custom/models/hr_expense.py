from odoo import Command, models, fields, api, _
from odoo.exceptions import ValidationError

class HRExpense(models.Model):
    _inherit = 'hr.expense'

    expense_tags_ids = fields.Many2many("res.partner.category", string="Tag", help="Tags")

    def _get_account_move_line_values(self, **optional_values):
        res = super()._get_account_move_line_values(**optional_values)

        if self.expense_tags_ids:
            for expense in self:
                for key, value in res.items():
                    for line in value:
                        if expense.id == key:
                            line['account_tags_ids'] = [(6, 0, expense.expense_tags_ids.ids)]

        return res
    
    def _prepare_move_lines_vals(self):
        res = super()._prepare_move_lines_vals()
        res['account_tags_ids'] = [Command.set(self.expense_tags_ids.ids)]
        return res
