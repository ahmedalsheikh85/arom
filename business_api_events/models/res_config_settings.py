from odoo import models, api, fields, _

class AccountConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    enable_snapchat_api = fields.Boolean(
        related="company_id.enable_snapchat_api",
        string="Snapchat API",
        readonly=False,
    )

    snapchat_token = fields.Text(
        related="company_id.snapchat_token",
        string="Snapchat token",
        readonly=False,
    )

    _snapchat_mode = [('auto',_('Automatic')),
                      ('manual',_('Manual'))]
    
    snapchat_mode = fields.Selection(_snapchat_mode,
                                     related="company_id.snapchat_mode",
                                     readonly=False,
                                     string="Mode")

    snapchat_pixel_id = fields.Char(string="Pixel id",
                                    related="company_id.snapchat_pixel_id",
                                    readonly=False)



    enable_tiktok_api = fields.Boolean(
        related="company_id.enable_tiktok_api",
        string="Tiktok API",
        readonly=False,
    )

    _tiktok_mode = [('auto',_('Automatic')),
                      ('manual',_('Manual'))]
    
    tiktok_mode = fields.Selection(_tiktok_mode,
                                   related="company_id.tiktok_mode",
                                   readonly=False,
                                   string="Mode")
    
    tiktok_event_id = fields.Char(string="Event ID",
                                  related="company_id.tiktok_event_id",
                                  readonly=False)

    tiktok_token = fields.Text(
                    related="company_id.tiktok_token",
                    string="Tiktok token",
                    readonly=False,
                )