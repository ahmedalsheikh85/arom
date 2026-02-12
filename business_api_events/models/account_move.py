from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    snapchat_request_id = fields.One2many('snapchat.request', 'move_id', string="Snapchat requests")
    tiktok_request_id = fields.One2many('tiktok.request', 'move_id', string="TikTok requests")

    def _create_social_media_request(self, platform):
        """Generic function to create requests for Snapchat or TikTok."""
        self.ensure_one()

        platform_config = {
            "snapchat": {
                "enabled": self.env.company.enable_snapchat_api,
                "request_model": "snapchat.request",
                "enable_field": "enable_snapchat_request",
                "mode_field": "snapchat_mode",
                "fields": {
                    "price": self.amount_total,
                    "transaction_id": self.name,
                }
            },
            "tiktok": {
                "enabled": self.env.company.enable_tiktok_api,
                "request_model": "tiktok.request",
                "enable_field": "enable_tiktok_request",
                "mode_field": "tiktok_mode",
                "fields": {
                    "value": self.amount_total,
                }
            }
        }

        config = platform_config.get(platform)
        if not config or not config["enabled"]:
            return

        if self.pos_order_ids and self.pos_order_ids.session_id.filtered(
                lambda l: getattr(l.config_id, config["enable_field"], False)):
            request_values = {
                "move_id": self.id,
                "currency_id": self.currency_id.id,
                "email": self.partner_id.email,
                "phone": self.partner_id.mobile or self.partner_id.phone,
                **config["fields"],
            }
            request = self.env[config["request_model"]].create(request_values)
            _logger.info(f"{platform.capitalize()} request for journal entry (%s, %s) successfully created", self.name,
                         self.id)
            request.set_timestamp()

            if getattr(self.env.company, config["mode_field"]) == 'auto':
                request.action_send()
            else:
                request.set_waiting()

    def _post(self, soft=True):
        res = super()._post(soft=soft)
        for rec in self.filtered(lambda m: m.move_type == 'out_invoice' and m.state == 'posted'):
            rec._create_social_media_request("snapchat")
            rec._create_social_media_request("tiktok")
        return res
