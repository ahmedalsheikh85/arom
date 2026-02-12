from odoo import models, fields
import http
import json
import logging

_logger = logging.getLogger(__name__)

class ZidConfig(models.Model):
    _inherit = 'zid.config'

    def get_zid_id(self, product_tmpl, default_code):
        success, res_json = self._get_req('product_by_id', zid_id=product_tmpl.zid_id, stor_id_in_header=True)
        _logger.info(res_json)

        if not success or not res_json:
            return None
    

        variants = res_json.get('variants', [])
        for variant in variants:
            if variant.get('sku') == default_code:
                return variant.get('id')
        
        
	# Fallback in calse of no variants were found
        return product_tmpl.zid_id

    
        
    def _update_products(self, products):
        conn = http.client.HTTPSConnection("api.zid.sa")
        headers = self._get_headers(True)
        headers.update({'ROLE': "Manager"})
        payload = []
        for product in products:
            if not product.product_tmpl_id.zid_id:
                continue
            payload.append(self.get_product_payload(product, True))            
        conn.request("PATCH", "/v1/products/", json.dumps(payload), headers)
        res = conn.getresponse()
        _logger.info(res)
        data = res.read()

    def get_product_payload(self, product, update=False):
        def get_stocks(p):
            quants = self.env['stock.quant'].search([('product_id', '=', p.id), ('location_id.zid_id', '!=', False)])
            stocks = []
            zid_ids = quants.mapped('location_id.zid_id')
            if not zid_ids:
                return stocks
            for zid_loc in set(zid_ids):
                total_quantity = sum(quants.filtered(lambda q: q.location_id.zid_id == zid_loc).mapped('available_quantity'))
                stocks.append({
                    'available_quantity': total_quantity,
                    'is_infinite': False,
                    'location': zid_loc,
                })
            return stocks
        
        if not product.x_studio_zid_id:
            product.x_studio_zid_id = self.get_zid_id(product.product_tmpl_id, product.default_code)
        if not product.x_studio_zid_id:
            return {}
        payload = {
            'id': product.x_studio_zid_id,
            'stocks': get_stocks(product)
        }
        
        return payload

    def update_single_product(self, payload):
        conn = http.client.HTTPSConnection("api.zid.sa")
        headers = self._get_headers(True)
        headers.update({'ROLE': "Manager"})
        processed_payload = []
        for product in payload:
            product_id = product['product_id']
            if not product_id.x_studio_zid_id:
                product_id.x_studio_zid_id = self.get_zid_id(product_id.product_tmpl_id, product_id.default_code)
            if not product_id.x_studio_zid_id:
                continue
            processed_payload.append({
               'id': product_id.x_studio_zid_id,
               'stocks': [
                   {
                    'available_quantity': stock['qty'],
                    'is_infinite': False,
                    'location': stock['zid_id'],
                } for stock in product['stocks']
               ]
            })
        conn.request("PATCH", "/v1/products/", json.dumps(processed_payload), headers)
        res = conn.getresponse()
        
        data = res.read()
        _logger.info(data)
        