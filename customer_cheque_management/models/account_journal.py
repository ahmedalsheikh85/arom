from odoo import models, fields

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    show_in_customer_payments = fields.Boolean(
        string='Show in Customer Payments',
        default=False,
        help='Indicates whether this journal should be shown in customer payments.'
    )