from odoo import models, fields,api, _
import requests
import json
import datetime
import hashlib
import logging
_logger = logging.getLogger(__name__)

class TiktokRequest(models.Model):
    _name = "tiktok.request"
    _rec_name = 'move_id'

    _state = [('draft',_('Draft')),
              ('waiting',_('Waiting send')),
              ('posted',_('Posted')),
              ('failed',_('Failed'))]

    state = fields.Selection(_state, default=_state[0][0],string="State")
    responce_api = fields.Text(string="Responce")

    move_id = fields.Many2one('account.move',string="Invoice")

    event_type = fields.Char(string='Event type',default='CompletePayment')
    content_type = fields.Char(string="Content Type",default="product")
    value = fields.Float(string="Price")
    currency_id = fields.Many2one('res.currency')
    email = fields.Char(string="Email")
    phone = fields.Char(string="Phone")
    timestamp = fields.Integer(string="Timestamp")


    def set_waiting(self):
        self.state = 'waiting'
        _logger.warning("Tiktok request (%s) for journal entry (%s,%s) is waiting to send", self.id,self.move_id.name,self.move_id.id)
            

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
        user = {}
        if self.hashed_email:
            user.update({"email": self.hashed_email})
        if self.hashed_phone:
            user.update({"phone": self.hashed_phone})
        res = {"event_source": "offline",
               "event_source_id": self.env.company.tiktok_event_id,
               "data": [{
                    "event_id": self.move_id.name,
                    "event": self.event_type,
                    "event_time": int(self.timestamp),
                    "user": user,
                    "properties": {
                        "order_id": self.move_id.name,
                        "shop_id": str(self.move_id.id),
                        "contents": [
                            {
                                "price": line.price_total,
                                "quantity": line.quantity,
                                "content_id": str(line.product_id.id),
                                "content_name": line.product_id.name,
                                "content_category": line.product_id.categ_id.display_name,
                                "brand": line.product_id.categ_id.name,
                            } for line in self.move_id.invoice_line_ids
                        ],
                        "content_type": self.content_type,
                        "value": self.value,
                        "currency": self.currency_id.name,
                    }
                }]
            }
        return res
    
    def action_send(self):
        for rec in self:
            rec._action_send()

    def _action_send(self):
        url = "https://business-api.tiktok.com/open_api/v1.3/event/track/"
        payload = json.dumps(self._prepare_request())
        headers = {
            'Content-Type': 'application/json',
            'Access-Token': self.env.company.tiktok_token   
        }
        response = requests.request("POST", url, headers=headers, data=payload)
        self.responce_api = response.text
        if response.status_code == 200:
            self.state = 'posted'
            _logger.info("Tiktok request (%s) for journal entry (%s,%s) is successfully send", self.id,self.move_id.name,self.move_id.id)
        else:
            self.state = 'failed'    
            _logger.error("Failed to send tiktok request (%s) for journal entry (%s,%s)", self.id,self.move_id.name,self.move_id.id)
    
    def action_draft(self):
        self.state = 'draft'

    def set_timestamp(self):
        ct = datetime.datetime.now()
        ts = ct.timestamp()
        self.timestamp = int(ts)