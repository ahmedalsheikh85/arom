from odoo import models, fields, api


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    is_expense_distribution_journal = fields.Boolean(
        string="Expense Distribution Journal"
    )
