# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _
import base64
from io import BytesIO


    
      
class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    payment_type = fields.Char(string='Type')
    
