from odoo import fields, models, api, _
from datetime import date, datetime




class PosConfig(models.Model):
    _inherit = 'pos.config'
    
    
    image = fields.Binary(string='Image', help="Set logo image for viewing it"
                                               "in POS Screen and Receipt")