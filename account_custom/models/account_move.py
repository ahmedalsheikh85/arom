# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

from odoo.exceptions import UserError

class AccountMOveline(models.Model):
    _inherit = 'account.move.line'
    
    account_type_id = fields.Many2one(
        'account.account.type',
        string='Account Type',
        related='account_id.account_type_id',
        help='Type of the account, used for categorization and reporting purposes.'
    )
    account_classification_id = fields.Many2one(
        'account.account.classification',
        string='Account Classification',
        related='account_id.account_classification_id',
        help='Classification of the account, used for categorization and reporting purposes.'
    )
    
    brand_id = fields.Many2one('account.analytic.brand', string="Brand", related='analytic_account_id.brand_id')
    sector_id = fields.Many2one('account.analytic.sector', string="Sector", related='analytic_account_id.sector_id')
    parent_id = fields.Many2one('account.analytic.parent', string="Parent", related='analytic_account_id.parent_id')

    tax_ids = fields.Many2many(
        comodel_name='account.tax',
        string="Taxes",
        context={'active_test': False},
        check_company=True,
        required=False,
        help="Taxes that apply on the base amount")
    move_type = fields.Selection(related='move_id.move_type',store=True)
    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account', tracking=True)
    account_tags_ids = fields.Many2many("res.partner.category", string="Tag", help="Tags")
    analytic_distribution = fields.Json()

    # @api.model
    def create(self, vals):
        res = super().create(vals)
        for line in res:
            if line.analytic_account_id:
                line.analytic_distribution = {str(line.analytic_account_id.id): 100}
                continue
            if line.analytic_distribution and not line.analytic_account_id:
                if len(line.analytic_distribution) == 1:
                    analytic_id = list(line.analytic_distribution.keys())[0]
                    if analytic_id.isdigit():
                        analytic_account_id = self.env['account.analytic.account'].browse(int(analytic_id))
                        line.analytic_account_id = analytic_account_id
                    else:
                        line.analytic_account_id = False
                else:
                    line.analytic_account_id = False
    
                
        return res
    
    def write(self, vals):
        if 'analytic_account_id' in vals:
            self.analytic_distribution = {str(vals['analytic_account_id']): 100}
        return super().write(vals)
    
    
    @api.onchange('analytic_account_id')
    def _onchange_analytic_account(self):
        if self.analytic_account_id:
            self.analytic_distribution = {self.analytic_account_id.id: 100}
        else:
            self.analytic_distribution = {}
            
    @api.onchange('analytic_distribution')
    def onchange_analytic_ditribution(self):
        if self.analytic_distribution:
            if len(self.analytic_distribution) == 1:
                analytic_id = list(self.analytic_distribution.keys())[0]
                if analytic_id.isdigit():
                    analytic_account_id = self.env['account.analytic.account'].browse(int(analytic_id))
                    self.analytic_account_id = analytic_account_id
                else:
                    self.analytic_account_id = False
            else:
                self.analytic_account_id = False
        else:
            self.analytic_account_id = False
            
    
            
class AccountMOve(models.Model):
    _inherit = 'account.move'


    move_count = fields.Integer("Payments", compute='_compute_move_count')
    partner_reference = fields.Char(string='Customer Reference', copy=False)
    number_to_words = fields.Char(string="Amount in Words: ", compute='_compute_amount_in_words')
    edi_blocking_level = fields.Selection(
        selection=[('info', 'Info'), ('warning', 'Warning'), ('error', 'Error')], compute='_compute_edi_error_message',
        store=True)

    @api.model
    def create(self, vals):
        record = super(AccountMOve, self).create(vals)
        # record._check_analytic_account_and_tags()
        return record
    
    def write(self, vals):        
        if 'date' in vals and len(self.sequence_prefix) != 0:
            new_date = fields.Date.from_string(vals['date'])
            old_date = self.date
            if new_date.month != old_date.month or new_date.year != old_date.year:
                raise UserError(_('Cannot change the date of a posted move to a different month or year.\n Cancel it and create a new one with the correct data.'))
        return super().write(vals)

    def action_post(self):
        self = self.with_context(disable_abnormal_invoice_detection=True)
        credit_limit_type = self.partner_id.credit_limit_type
        if self.partner_id.white_black_list == 'blacklist':
            raise UserError(_('This partner is in the blacklist and cannot create invoices.'))
        if credit_limit_type and self.move_type == 'out_invoice':
            unpaid_moves = self.search([('id', '!=', self.id), ('partner_id', '=', self.partner_id.id), ('move_type', '=', 'out_invoice')])\
                    .filtered(lambda invoice: invoice.amount_residual > 0)
            if credit_limit_type == 'amount':
                unpaid_amount = sum(invoice.amount_residual for invoice in unpaid_moves)
                print(unpaid_amount)
                if unpaid_amount + self.amount_total > self.partner_id.credit_limit_amount:
                    raise UserError(_('The credit amount for the partner has been exceeded'))
            else:
                unpaid_moves_count = len(unpaid_moves)
                if unpaid_moves_count >= int(self.partner_id.credit_limit_amount):
                    raise UserError(_('The number of allowed upaid invoices has been exceeded for this partner'))
        return super().action_post()
    
    
    def _get_name_invoice_report2(self):
        self.ensure_one()
        if self.pos_order_ids:
            if self.pos_order_ids[0].session_id.config_id.is_rasma:
                return 'rasma'
            else:
                return 'aromatic'
        else:
            source_orders = self.line_ids.sale_line_ids.order_id
            if len(source_orders) == 1:
                if source_orders[0].is_rasma:
                    return 'rasma'
                else:
                    return 'aromatic'
            else:
                return 'aromatic'
    # def _check_analytic_account_and_tags(self):
    #     revenue_type_id = self.env.ref('account.data_account_type_revenue').id
    #     expense_type_id = self.env.ref('account.data_account_type_expenses').id
    #     for line in self.line_ids:
    #         if line.account_id.user_type_id.id == revenue_type_id or line.account_id.user_type_id.id == expense_type_id:
    #             if not line.analytic_account_id:
    #                 raise ValidationError(_('Analytic Account is required for income and expense accounts.'))
    #             if not line.analytic_tag_ids:
    #                 raise ValidationError(_('At least one Analytic Tag is required for income and expense accounts.'))

    # def bulk_invoice_approve(self):
    #     for invoice in self:
    #         invoice.action_process_edi_web_services()
    # def bulk_retry_approve(self):
    #     for invoice in self:
    #         invoice.action_retry_edi_documents_error()

    # def bulk_invoice_delete(self):
    #     for invoice in self:
    #         if invoice.state == 'cancel' and invoice.move_type != 'out_invoice' :
    #             self.env.cr.execute('DELETE FROM account_move WHERE id = %s', (invoice.id,))






    ######################################
    @api.depends('amount_residual')
    def _compute_amount_in_words(self):
        from . import money_to_text_ar

        for r in self:
            r.number_to_words = money_to_text_ar.amount_to_text_arabic(r.amount_total, r.currency_id.name)
                                  
    
    def _compute_number_to_words(self):
        """Compute the amount to words in Invoice"""
        for rec in self:
            rec.number_to_words = rec.currency_id.amount_to_text(
                rec.amount_total)
                              

    def _compute_move_count(self):
        for rec in self:
            rec.move_count = self.env['account.move'].search_count([('reversed_entry_id', '=', rec.id)])


class SaleOrder(models.Model):
    _inherit = 'sale.order'
    
    def _prepare_invoice(self):
        res = super()._prepare_invoice()
        res['invoice_origin'] = self.origin or ''
        return res

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'
    
    sale_tags_ids = fields.Many2many("res.partner.category", string="Tag", help="Tags")
    
    def _prepare_invoice_line(self, **optional_values):
        self.ensure_one()
        res = super()._prepare_invoice_line(**optional_values)
        if self.sale_tags_ids:
            res.update({"account_tags_ids": [(6, 0, self.sale_tags_ids.ids)]})
        return res
    

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    purchase_tags_ids = fields.Many2many("res.partner.category", string="Tag", help="Tags")
    last_purchase_price = fields.Float(string='Last Purchase Price', compute='_compute_last_purchase_price', store=True)
    
    @api.depends('product_id', 'product_qty', 'price_unit')
    def _compute_last_purchase_price(self):
        for line in self:
            if line.product_id:
                last_purchase = self.env['purchase.order.line'].search([
                    ('product_id', '=', line.product_id.id),
                    ('state', 'in', ['purchase', 'done'])
                ], order='date_order desc', limit=1)
                line.last_purchase_price = last_purchase.price_unit if last_purchase else 0.0
            else:
                line.last_purchase_price = 0.0

    def _prepare_account_move_line(self, move=False):
        res = super(PurchaseOrderLine, self)._prepare_account_move_line(move)
        if self.purchase_tags_ids:
            res.update({"account_tags_ids": [(6, 0, self.purchase_tags_ids.ids)]})
        return res
#     def action_reverse(self):
#         res = super(AccountMOve,self).action_reverse()

#         total =0.0
#         credit_note_ids = self.env['account.move'].search([('reversed_entry_id', '=', self.id),('state', '=', 'posted')])
#         for rec in credit_note_ids:
#             total += rec.amount_residual
#             if total >= rec.reversed_entry_id.amount_residual:
#                 raise ValidationError(_("Your create Credit Note Exceed orginal Invoice Amount "))

#             # if self.reversal_move_id:
#         # else:
#         #     action = self.env["ir.actions.actions"]._for_xml_id("account.action_view_account_move_reversal")
#         #
#         #     if self.is_invoice():
#         #         action['name'] = _('Credit Note')

#         return res

#     def open_credit_note(self):
#         for rec in self:
#             return {
#                 'name': _('Credit Note'),
#                 'view_mode': 'tree,form',
#                 'res_model': 'account.move',
#                 'view_id': False,
#                 'type': 'ir.actions.act_window',
#                 'domain': [('reversed_entry_id', '=', rec.id)],
#             }

# class SaleOrder(models.Model):
#     _inherit = 'sale.order'

#     def _prepare_invoice(self):
#         """
#         Override the _prepare_invoice method to include customer reference
#         """
#         res = super(SaleOrder, self)._prepare_invoice()
#         res.update({'partner_reference': self.client_order_ref})
#         return res
class AccountType(models.Model):
    _name = 'account.account.type'
    
    name = fields.Char(string='Account Type', required=True, translate=True)

class AccountClassification(models.Model):
    _name = 'account.account.classification'
    
    name = fields.Char(string='Account Classification', required=True, translate=True)

    
class AccountAccount(models.Model):
    _inherit = 'account.account'

    account_type_id = fields.Many2one(
        'account.account.type',
        string='Account Type',
        help='Type of the account, used for categorization and reporting purposes.'
    )
    
    account_classification_id = fields.Many2one(
        'account.account.classification',
        string='Account Classification',
        help='Type of the account, used for categorization and reporting purposes.'
    )
    
class AccountAnalyticBrand(models.Model):
    _name = 'account.analytic.brand'
    _description = 'Analytic Brand'

    name = fields.Char(string='Brand Name', required=True, translate=True)

class AccountAnalyticSector(models.Model):
    _name = 'account.analytic.sector'
    _description = 'Analytic Sector'

    name = fields.Char(string='Sector Name', required=True, translate=True)

class AccountAnalyticParent(models.Model):
    _name = 'account.analytic.parent'
    _description = 'Analytic Parent'

    name = fields.Char(string='Parent Name', required=True, translate=True)
