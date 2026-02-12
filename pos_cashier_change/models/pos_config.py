# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2016-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#   See LICENSE file for full copyright and licensing details.
#   License URL : <https://store.webkul.com/license.html/>
#
#################################################################################
from odoo import fields, models, api
import logging
_logger = logging.getLogger(__name__)

class PosConfig(models.Model):
    _inherit = 'pos.config'
    
    def _get_group_pos_manager(self):
        return self.env.ref('pos_cashier_change.group_empty_group')
    
    def _get_group_pos_manager_mod(self):
        return self.env.ref('point_of_sale.group_pos_manager')
    
    group_pos_manager_id = fields.Many2one('res.groups', string='Point of Sale Manager Group', default=_get_group_pos_manager_mod,
        help='This field is there to pass the id of the pos manager group to the point of sale client.')