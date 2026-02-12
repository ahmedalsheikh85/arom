from odoo import api, fields, models, _
import base64


class Partner(models.Model):
    _inherit = "res.partner"

    def _phone_format(self, number=None, fname=None, country=None, company=None, **kwargs):
        """
        Signature must match Phone Validation’s expectations:
        - number: the value passed explicitly
        - fname: name of the field being formatted (if number=None)
        - **kwargs: swallow any future args
        """
        # if they passed fname but not number, pull the value from that field
        if number is None and fname:
            number = getattr(self, fname, None)
        # (you can add real formatting logic here if desired)
        return number or ''


class PosConfig(models.Model):
    _inherit = "pos.config"
    sent2whats = fields.Boolean('Send To Whats app')
    whatsapp_base_id = fields.Many2one('whatsapp.base', string='Whatsapp Instance')
    location_map = fields.Char('Location')
    is_rasma = fields.Boolean('Is Rasma', default=False)


class AccountMove(models.Model):
    _inherit = "account.move"
    
    def _post(self, soft=True):
        res = super(AccountMove,self)._post(soft=soft)
        for rec in self.pos_order_ids.filtered(lambda order: not order.sent):
           if rec.config_id.sent2whats == True:
            rec.send_whatsapp_invoice()
        return res	


class PosOrder(models.Model):
    _inherit = "pos.order"

    qr_code_base64 = fields.Char("QR Code", store=True)
    sent = fields.Boolean()

    def _get_report_base_filename(self):
        name = _('Payment Receipt')
        return name

    def send_order_2_whats(self):
        pos_order_ids = self.env['pos.order'].search([
            ('sent', '!=', True),
            ('config_id.sent2whats', '=', True), ], limit=1)
        for order in pos_order_ids:
            order.send_whatsapp_invoice()

    def resend_to_whats(self):
        for rec in self:
            print(">>>>>>>>>>>>PRINT<<<<<<<<<<<<<<<<")
            rec.send_whatsapp_invoice()

    def send_whatsapp_invoice(self):
        msg = self.env.company.pos_message
        if (self.partner_id.phone or self.partner_id.mobile) and msg:
            whatsapp_sender_id = self.config_id.whatsapp_base_id
            res = whatsapp_sender_id.send_via_whatsap(self, self.partner_id.phone or self.partner_id.mobile, msg)

    def generate_qr_code(self):
        def get_qr_encoding(tag, field):
            company_name_byte_array = field.encode('UTF-8')
            company_name_tag_encoding = tag.to_bytes(length=1, byteorder='big')
            company_name_length_encoding = len(company_name_byte_array).to_bytes(length=1, byteorder='big')
            return company_name_tag_encoding + company_name_length_encoding + company_name_byte_array

        for record in self:
            qr_code_str = ''
            confirmation_datetime = record.date_order or fields.Date.today()
            seller_name_enc = get_qr_encoding(1, record.company_id.display_name)
            company_vat_enc = get_qr_encoding(2, record.company_id.vat)
            time_sa = fields.Datetime.context_timestamp(self.with_context(tz='Asia/Riyadh'),
                                                        confirmation_datetime).strftime("%Y-%m-%d %H:%M:%S")
            timestamp_enc = get_qr_encoding(3, str(time_sa))
            invoice_total_enc = get_qr_encoding(4, str(record.amount_total))
            total_vat_enc = get_qr_encoding(5, str(record.currency_id.round(
                record.amount_total - sum(xline.price_subtotal for xline in record.lines))))
            str_to_encode = seller_name_enc + company_vat_enc + timestamp_enc + invoice_total_enc + total_vat_enc
            qr_code_str = base64.b64encode(str_to_encode).decode('UTF-8')
            record.qr_code_base64 = qr_code_str