from odoo import models, fields, api, _

class ResCompany(models.Model):
    _inherit = "res.company"


    snapchat_token = fields.Text(string="Snapchat token")
    snapchat_pixel_id = fields.Char(string="Pixel id")
    enable_snapchat_api = fields.Boolean(string="Snapchat API")
    _snapchat_mode = [('auto',_('Automatic')),
                      ('manual',_('Manual'))]

    snapchat_mode = fields.Selection(_snapchat_mode,string="Mode")



    enable_tiktok_api = fields.Boolean(string="Tiktok API")
    _tiktok_mode = [('auto',_('Automatic')),
                      ('manual',_('Manual'))]
    tiktok_mode = fields.Selection(_tiktok_mode,string="Mode")
    tiktok_token = fields.Text(string="Tiktok token")
    tiktok_event_id = fields.Char(string="Event id")