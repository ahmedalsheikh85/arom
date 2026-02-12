# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.


import base64

from odoo import models, fields, api, _
from odoo import Command
from odoo.tools import float_compare, float_repr
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    other_name = fields.Html('First Invoice Header Line')
    other_name1 = fields.Html('Second Invoice Header Line')
    report_footer_text_english1 = fields.Text(string=' English Line 1')
    report_footer_text_arabic1 = fields.Text(string='Report  Arabic Line 1')
    terms_conditons_invoise = fields.Boolean(string='Terms & conditions in customer invoice')
    terms_conditons = fields.Text('Text')
    show_area_filed = fields.Boolean(string='Show area filed in invoice lines')
    show_report_number = fields.Boolean(string='Show report number  in invoice lines')
    show_line_reference = fields.Boolean(string='Show reference in invoice lines')


class ResPartnerBank(models.Model):
    _inherit = "res.partner.bank"

    street = fields.Char('Street')
    street2 = fields.Char('Street2')
    zip = fields.Char('Zip', size=24, change_default=True)
    city = fields.Char('City')
    state_id = fields.Many2one("res.country.state", 'State')
    country_id = fields.Many2one('res.country', 'Country')
    swift_code = fields.Char('Swift Code')
    ifsc = fields.Char('IFSC')
    branch_name = fields.Char('Branch Name')
    iban_number = fields.Char('IBAN Number')


class account_invoice(models.Model):
    _inherit = "account.move"

    qr_code_base64 = fields.Char("QR Code", store=True)
    confirmation_datetime = fields.Datetime(string='Confirmation Date', readonly=True, copy=False, store=True)
    date_config = fields.Date('Payment date')

    bank_account_id = fields.Many2one('res.partner.bank', 'Bank Account')
    show_area_filed = fields.Boolean(string='Show area filed in invoice', related="company_id.show_area_filed")
    show_report_number = fields.Boolean(string='Show report number  in invoice lines',
                                        related="company_id.show_report_number")
    show_line_reference = fields.Boolean(string='Show reference in invoice lines',
                                         related="company_id.show_line_reference")
    partner_name = fields.Char(string='Partner Name')

    def action_post(self):
        super(account_invoice, self).action_post()
        self.write({
            'confirmation_datetime': fields.Datetime.now(),
            'partner_name': self.partner_id.name,
        })

    def generate_qr_code(self):

        def get_qr_encoding(tag, field):
            company_name_byte_array = field.encode('UTF-8')
            company_name_tag_encoding = tag.to_bytes(length=1, byteorder='big')
            company_name_length_encoding = len(company_name_byte_array).to_bytes(length=1, byteorder='big')
            return company_name_tag_encoding + company_name_length_encoding + company_name_byte_array

        for record in self:
            qr_code_str = ''
            if not record.company_id.vat:
                record.qr_code_base64 = ''
                return
            if not record.confirmation_datetime:
                record.confirmation_datetime = record.invoice_date or fields.Date.today()
            seller_name_enc = get_qr_encoding(1, record.company_id.display_name)
            company_vat_enc = get_qr_encoding(2, record.company_id.vat)
            time_sa = fields.Datetime.context_timestamp(self.with_context(tz='Asia/Riyadh'),
                                                        record.confirmation_datetime).strftime("%Y-%m-%d %H:%M:%S")
            timestamp_enc = get_qr_encoding(3, str(time_sa))
            invoice_total_enc = get_qr_encoding(4, str(record.amount_total))
            total_vat_enc = get_qr_encoding(5,
                                            str(record.currency_id.round(record.amount_total - record.amount_untaxed)))

            str_to_encode = seller_name_enc + company_vat_enc + timestamp_enc + invoice_total_enc + total_vat_enc
            qr_code_str = base64.b64encode(str_to_encode).decode('UTF-8')
            record.qr_code_base64 = qr_code_str

    def tax_invoice_print_v2(self):
        return self.env.ref('invoice_templates.action_tax_invoice_report_v2').report_action(self)

    def _get_pos_payment_type(self):
        if self.pos_order_ids:
            values = []
            for l in self.pos_order_ids.payment_ids:
                vals = {}
                vals['amount'], vals['typ'], vals[
                    'date'] = l.amount, l.payment_method_id.payment_type, l.payment_date.date()
                values.append(vals)
            return values

    def _get_current_user(self):
        return self.env.user.has_group('invoice_templates.group_view_line_fields')


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    refr = fields.Char(string='Reference')
    report_number = fields.Char(string='Report Number')
    area = fields.Float(string='Area')

    @api.depends('product_id', 'account_id', 'partner_id', 'date')
    def _compute_analytic_account_id(self):
        for rec in self:
            ac_id = rec.analytic_account_id
            res = super()._compute_analytic_account_id()
            if ac_id != False:
                rec.analytic_account_id = ac_id.id
            return res
        
    def get_product_name_with_variant(self):
        # returns the product name with its variant details

        if self.product_id:
            variant = self.product_id.product_template_attribute_value_ids._get_combination_name()

            name = variant and "%s (%s)" % (self.product_id.name, variant) or self.product_id.name
            return name
        return ''
    