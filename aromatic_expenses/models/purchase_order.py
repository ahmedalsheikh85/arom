# -*- coding: utf-8 -*-

import math
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_round
from odoo.tools.misc import formatLang
from dateutil.relativedelta import relativedelta
from collections import defaultdict, namedtuple


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'


    employee_id = fields.Many2one('hr.employee',tracking=True, string="Employee")

    def _prepare_account_move_line(self, move=False):
        vals = super(PurchaseOrderLine, self)._prepare_account_move_line(move)
        vals["employee_id"] = self.employee_id.id
        return vals


class AccountmoveLin(models.Model):
    _inherit = 'account.move.line'

    employee_id = fields.Many2one('hr.employee',tracking=True, string="Employee")


class Accountmove(models.Model):
    _inherit = 'account.move.line'

    @api.model
    def _get_deferred_lines_values(self, account_id, balance, ref, analytic_distribution, line=None):
        employee_id = line.employee_id.id if line and line.employee_id else False
        res = super()._get_deferred_lines_values(account_id, balance, ref, analytic_distribution, line)
        if employee_id:
            res.update({'employee_id': employee_id})
        return res