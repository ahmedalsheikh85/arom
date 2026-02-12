from odoo import models, fields
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'
    
    def action_confirm(self):
        if self.partner_id.cr_expiry_date and self.partner_id.cr_expiry_date < fields.Date.today():
            raise UserError('The CR of the customer has expired.')
        return super().action_confirm()
    
class AccountMove(models.Model):
    _inherit = 'account.move'
    
    def action_post(self):
        if self.partner_id.cr_expiry_date and self.partner_id.cr_expiry_date < fields.Date.today():
            raise UserError('The CR of the customer has expired.')
        return super().action_post()