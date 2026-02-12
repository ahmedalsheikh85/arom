# Copyright (C) Softhealer Technologies.
# Part of Softhealer Technologies.

from odoo import _, api, models


class AccountAnalyticAccount(models.Model):
    _inherit = 'account.analytic.account'


    @api.model
    def _load_pos_data_domain(self, data):
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        return []
    
    def _load_pos_data(self, data):
        domain = self._load_pos_data_domain(data)
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        fields = ['id', 'name'] + fields
        return {
            'data': self.search_read(domain, fields, load=False) if domain is not False else [],
            'fields': fields,
        }
