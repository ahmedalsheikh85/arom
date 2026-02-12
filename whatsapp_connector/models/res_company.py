# models/res_company.py
from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    other_name = fields.Char(string="Other Name")
    other_name1 = fields.Char(string="Other Name 1")
    report_footer_text_arabic1 = fields.Char(string="Report Footer Arabic Text")
    report_footer_text_english1 = fields.Char(string="Report Footer English Text")
    terms_conditons_invoise = fields.Boolean(string="Show Terms & Conditions on Invoice")
    terms_conditons = fields.Text(string="Terms & Conditions")

