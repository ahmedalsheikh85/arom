from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    pos_message = fields.Text(string='Pos Message')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_message = fields.Text(string='Pos Message', readonly=False, related="company_id.pos_message")
