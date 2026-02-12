# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import models, api


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model
    def _load_pos_data_fields(self, config_id):
        fields_list = super(
            ProductProduct, self)._load_pos_data_fields(config_id)
        fields_list += ['virtual_available','type','is_storable',
                        'qty_available', 'incoming_qty', 'outgoing_qty', 'quant_text', 'name']
        return fields_list


class PosSession(models.Model):
    _inherit = 'pos.session'
    
    def _load_pos_data_models(self, config_id):
        res = super()._load_pos_data_models(config_id)
        res.append('stock.location')
        return res
    
    def _create_picking_at_end_of_session(self):
        self.ensure_one()
        lines_grouped_by_dest_location = {}
        picking_type = self.config_id.picking_type_id

        if not picking_type or not picking_type.default_location_dest_id:
            session_destination_id = self.env['stock.warehouse']._get_partner_locations()[0].id
        else:
            session_destination_id = picking_type.default_location_dest_id.id

        for order in self._get_closed_orders():
            if order.company_id.anglo_saxon_accounting and order.is_invoiced or order.shipping_date:
                continue
            destination_id = order.partner_id.property_stock_customer.id or session_destination_id
            if destination_id in lines_grouped_by_dest_location:
                lines_grouped_by_dest_location[destination_id] |= order.lines
            else:
                lines_grouped_by_dest_location[destination_id] = order.lines

        for location_dest_id, lines in lines_grouped_by_dest_location.items():
            pickings = self.env['stock.picking']._create_picking_from_pos_order_lines(location_dest_id, lines, picking_type, session_id=self.id)
            pickings.write({'pos_session_id': self.id, 'origin': self.name})


    
class StockLocation(models.Model):
    _inherit ='stock.location'
    
    @api.model
    def _load_pos_data_domain(self, data):
        return [('id', '=', self.id)]

    @api.model
    def _load_pos_data_fields(self):
        return [
           'id','name'
        ]
        
    def _load_pos_data(self, data):
        domain = []
        fields = self._load_pos_data_fields()
        data = self.search_read(domain, fields, load=False)
        return {
            'data': data,
            'fields': fields
        }