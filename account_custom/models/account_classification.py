# -*- coding: utf-8 -*-

from odoo import models, fields

class AccountClassification(models.Model):
    _name = 'account.classification'
    _description = 'Account Classification'

    name = fields.Char(string='Classification Name', required=True, translate=True)
    code = fields.Char(string='Code', required=True)
    description = fields.Text(string='Description')