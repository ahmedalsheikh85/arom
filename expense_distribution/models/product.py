from odoo import models, fields, api


class AccountJournal(models.Model):
    _inherit = 'product.template'

    is_expense_distribution_product = fields.Boolean(
        string="Expense Distribution Product"
    )
