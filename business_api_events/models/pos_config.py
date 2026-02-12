from odoo import api, fields, models

class PosConfig(models.Model):
    _inherit = 'pos.config'

    enable_snapchat_request = fields.Boolean(default=True,string="Enable snapchat request")
    enable_tiktok_request = fields.Boolean(default=True,string="Enable snapchat request")

    def _get_display_enable_snapchat_request(self):
        return self.env.company.enable_snapchat_api

    def get_display_enable_snapchat_request(self):
        for rec in self:
            rec.display_enable_snapchat_request = rec._get_display_enable_snapchat_request()

    def _get_display_enable_tiktok_request(self):
        return self.env.company.enable_tiktok_api

    def get_display_enable_tiktok_request(self):
        for rec in self:
            rec.display_enable_tiktok_request = rec._get_display_enable_tiktok_request()

    display_enable_snapchat_request = fields.Boolean(compute=get_display_enable_snapchat_request,default=_get_display_enable_snapchat_request)
    display_enable_tiktok_request = fields.Boolean(compute=get_display_enable_tiktok_request,default=_get_display_enable_tiktok_request)