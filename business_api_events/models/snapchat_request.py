from odoo import models, fields,api, _
import requests
import json
import datetime
import hashlib
import logging
_logger = logging.getLogger(__name__)

class SnapchatRequest(models.Model):
    _name = "snapchat.request"
    _rec_name = 'move_id'

    _state = [('draft',_('Draft')),
              ('waiting',_('Waiting send')),
              ('posted',_('Posted')),
              ('failed',_('Failed'))]

    state = fields.Selection(_state, default=_state[0][0],string="State")
    responce_api = fields.Text(string="Responce")

    move_id = fields.Many2one('account.move',string="Invoice")

    event_type = fields.Char(string='Event type',default='PURCHASE')
    event_conversion_type = fields.Char(string="Event conversion type",default="OFFLINE")
    event_tag = fields.Char(string="Event tag",default="instore")
    price = fields.Float(string="Price")
    currency_id = fields.Many2one('res.currency')
    transaction_id = fields.Char(string="Transaction")
    email = fields.Char(string="Email")
    phone = fields.Char(string="Phone")
    timestamp = fields.Integer(string="Timestamp")


    def set_waiting(self):
        self.state = 'waiting'
        _logger.warning("Snapchat request (%s) for journal entry (%s,%s) is waiting to send", self.id,self.move_id.name,self.move_id.id)

    @api.depends('email')
    def _get_hashed_email(self):
        for rec in self:
            if rec.email:
                mail = rec.email.strip()
                rec.hashed_email = hashlib.sha256(mail.encode()).hexdigest()
            else:
                rec.hashed_email = False

    hashed_email = fields.Char(string='Hashed email',
                               store=True,
                               compute=_get_hashed_email)
    
    @api.depends('phone')
    def _get_hashed_phone(self):
        for rec in self:
            if rec.phone:
                phone = f"+966{rec.phone}" if not '+' in rec.phone else rec.phone
                phone = phone.replace('-','').replace('(','').replace(')','').replace(' ','').strip()
                rec.hashed_phone = hashlib.sha256(phone.encode()).hexdigest()
            else:
                rec.hashed_phone = False

    hashed_phone = fields.Char(string='Hashed phone',
                               store=True,
                               compute=_get_hashed_phone)


    def _prepare_request(self):
        res = {
            "pixel_id":self.env.company.snapchat_pixel_id,
            "timestamp": int(self.timestamp),
            "event_type": self.event_type,
            "event_conversion_type": self.event_conversion_type,
            "event_tag": self.event_tag,
            "price": self.price,
            "currency": self.currency_id.name,
            "transaction_id": self.transaction_id,
        }
        if self.hashed_email:
            res.update({"hashed_email": self.hashed_email})
        if self.hashed_phone:
            res.update({"hashed_phone_number": self.hashed_phone})
        return res
    
    def action_send(self):
        for rec in self:
            rec._action_send()

    def _action_send(self):
        url = "https://tr.snapchat.com/v2/conversion"
        payload = json.dumps(self._prepare_request())
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.env.company.snapchat_token}'
        }
        response = requests.request("POST", url, headers=headers, data=payload)
        self.responce_api = response.text
        if response.status_code == 200:
            self.state = 'posted'
            _logger.info("Snapchat request (%s) for journal entry (%s,%s) is successfully send", self.id,self.move_id.name,self.move_id.id)
        else:
            self.state = 'failed'
            _logger.error("Failed to send snapchat request (%s) for journal entry (%s,%s)", self.id,self.move_id.name,self.move_id.id)
    
    def action_draft(self):
        self.state = 'draft'

    def set_timestamp(self):
        ct = datetime.datetime.now()
        ts = ct.timestamp()
        self.timestamp = int(ts)

    def is_correct_day(self):
        if self.env.company.enable_snapchat_api and self.env.company.snapchat_mode == 'manual':
            if self.env.company.snapchat_interval == 'week' and \
                int(self.env.company.snapchat_day) == datetime.datetime.today().weekday():
                    return True
            elif self.env.company.snapchat_interval == 'month' and \
                int(self.env.company.snapchat_month_day) == datetime.datetime.today().day:
                    return True
        return False

    def _synchronisation(self):
        if self.is_correct_day():
            self.sudo().search([('state','=','waiting')]).action_send()