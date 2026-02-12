from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class BusinessRequestSend(models.TransientModel):
    _name = "business.request.send"

    date_from = fields.Date(string="Date From",required=True)
    date_to = fields.Date(string="Date To",required=True)

    generate_request = fields.Boolean(string="Genrate Missing Request",default=True)

    _category = [('all',_('All')),
                 ('snapchat',_('Snapchat')),
                 ('tiktok',_('TikTok'))]

    category = fields.Selection(_category,
                                default=_category[0][0],
                                required=True,
                                string="Category")

    def action_send(self):
        if self.category in ['all','snapchat']:
            if self.generate_request:
                invoices = self.env['account.move'].search([('move_type','=','out_invoice'),
                                                            ('state','=','posted'),
                                                            ('snapchat_request_id','=',False)])
                invoices.create_snapchat_request()
            self.env['snapchat.request'].sudo().search([('state','=','waiting'),
                                ('create_date','<=',self.date_to),
                                ('create_date','>=',self.date_from)]).action_send()
        if self.category in ['all','tiktok']:
            if self.generate_request:
                invoices = self.env['account.move'].search([('move_type','=','out_invoice'),
                                                            ('state','=','posted'),
                                                            ('tiktok_request_id','=',False)])
                invoices.create_tiktok_request()
            self.env['tiktok.request'].sudo().search([('state','=','waiting'),
                                                      ('create_date','<=',self.date_to),
                                                      ('create_date','>=',self.date_from)]).action_send()
        
    @api.constrains('date_from','date_to')
    def check_dates(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError(_('You cannot set the start date higher than the end date'))