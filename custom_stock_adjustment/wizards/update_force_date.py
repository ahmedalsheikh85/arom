# Part of Odoo. See LICENSE file for full copyright and licensing details.
import heapq
import logging
from collections import namedtuple

from ast import literal_eval
from collections import defaultdict
from markupsafe import escape
from psycopg2 import Error

from odoo import _, api, fields, models, SUPERUSER_ID
from odoo.exceptions import UserError, ValidationError
from odoo.osv import expression
from odoo.tools import SQL, check_barcode_encoding, format_list, groupby
from odoo.tools.float_utils import float_compare, float_is_zero

import datetime
import calendar

class UpdateForceDate(models.TransientModel):
    _name = "update.force.date"
    _description = "Force Date Update"
    
    force_date = fields.Date("Force Date")
    
    def enter_force_date(self):
        active_ids = self.env.context.get("active_ids")
        active_records = self.env['stock.quant'].browse(active_ids)
        for rec in active_records:
            rec.force_date = self.force_date
            