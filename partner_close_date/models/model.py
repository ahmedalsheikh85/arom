from odoo import models, fields, api, exceptions
from datetime import date
import dateutil.parser
import datetime


class ResPartner(models.Model):
    _inherit = 'res.partner'

    close_date = fields.Date(string='Close Date',tracking=True)



class SaleOrder(models.Model):
        _inherit = 'sale.order'

        def _check_close_dates(self):
            # Check partner close date
            date= self.validity_date
            # date = convert_date.date()
            if self.partner_id.close_date:
              if date and date <= self.partner_id.close_date:
                raise exceptions.UserError(f"The partner '{self.partner_id.display_name}' is closed for transactions.")

        @api.model
        def create(self, vals):
            sale = super(SaleOrder, self).create(vals)
            sale._check_close_dates()
            return sale

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def _check_close_dates(self):
        # Check partner close date
        date = self.date_order.date()

        if self.partner_id.close_date:
            if date and date <= self.partner_id.close_date:
               raise exceptions.UserError(f"The partner '{self.partner_id.display_name}' is closed for transactions.")

    @api.model
    def create(self, vals):
        sale = super(PurchaseOrder, self).create(vals)
        sale._check_close_dates()
        return sale



class AccountMove(models.Model):
    _inherit = 'account.move'

    def _check_close_dates(self):

        # Check partner close date
        if self.partner_id.close_date  and self.move_type in ('out_invoice','out_refund'):
          if self.invoice_date and self.invoice_date <= self.partner_id.close_date :
            raise exceptions.UserError(f"The partner '{self.partner_id.display_name}' is closed for transactions.")
        if self.partner_id.close_date and self.move_type in ('in_invoice', 'in_refund'):
          if self.date and self.date <= self.partner_id.close_date:
            raise exceptions.UserError(f"The partner '{self.partner_id.display_name}' is closed for transactions.")
        if self.partner_id.close_date and self.move_type == 'entry':
          if self.date and self.date <= self.partner_id.close_date:
             raise exceptions.UserError(f"The partner '{self.partner_id.display_name}' is closed for transactions.")

        # Check accounts close date
        for line in self.line_ids:
            if line.account_id.close_date and self.move_type in ('out_invoice','out_refund'):
                if self.invoice_date and self.invoice_date <= line.account_id.close_date :
                    raise exceptions.UserError(
            f"تم إقفال الحركة على هذا الحساب (رقم الحساب: {line.account_id.code}) لأغراض ضريبية أو بسبب إقفال الفترة المالية."
        )

            if line.partner_id.close_date and self.move_type in ('out_invoice', 'out_refund'):
                if self.invoice_date and self.invoice_date <= self.partner_id.close_date:
                    raise exceptions.UserError(
                        f"The partner '{self.partner_id.name}' is closed for transactions.")

            if line.partner_id.close_date and self.move_type in ('in_invoice' ,'in_refund'):
               if self.date  and self.date <= line.partner_id.close_date :
                  raise exceptions.UserError(f"The partner '{line.partner_id.name}' is closed for transactions.")

            if line.account_id.close_date and self.move_type in ('in_invoice', 'in_refund'):
                if self.date and self.date <= line.account_id.close_date:
                    raise exceptions.UserError(
                        f"تم إقفال الحركة على هذا الحساب (رقم الحساب: {line.account_id.code}) لأغراض ضريبية أو بسبب إقفال الفترة المالية."
                    )

            if line.account_id.close_date and self.move_type == 'entry' and self.date :
                if self.date <= line.account_id.close_date:
                    raise exceptions.UserError(
                        f"تم إقفال الحركة على هذا الحساب (رقم الحساب: {line.account_id.code}) لأغراض ضريبية أو بسبب إقفال الفترة المالية."
                    )


            if line.partner_id.close_date and self.move_type == 'entry' and self.date:
                if self.date <= line.partner_id.close_date:
                    raise exceptions.UserError(
                        f"The partner '{line.partner_id.name}' is closed for transactions.")
    @api.model
    def create(self, vals):
        move = super(AccountMove, self).create(vals)
        move._check_close_dates()
        return move
    
    def write(self, vals):
        if 'state' not in vals:
            return super(AccountMove, self).write(vals)
        moves = super(AccountMove, self).write(vals)
        for move in self:
            move._check_close_dates()
        return moves




class AccountAccount(models.Model):
    _inherit = 'account.account'

    close_date = fields.Date(string='Close Date',tracking=True)

    def _check_account_close_date(self):
        if self.close_date and self.close_date >= date.today():
            raise exceptions.UserError("This account is closed for transactions.")

