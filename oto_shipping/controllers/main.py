from odoo import http
from odoo.http import request, Response
import json
import logging

_logger = logging.getLogger(__name__)

class ZidOrderController(http.Controller):

    @http.route('/zid/order', type='json', auth='public', methods=['GET', 'POST'], csrf=False)
    def zid_order(self, **post):
        """
        Endpoint: /zid/order?zid_id=<id>
        Receives a parameter zid_id and calls create_or_update_order(zid_id).
        """
        raw_data = request.httprequest.data
        data = json.loads(raw_data)
        zid_id = data.get('zid_id')
        warehouse_code = data.get('warehouse_code')
        state = data.get('state')
        store_name = data.get('store_name', 'Aromatic-KSA')
        returned_products = data.get('returned_products', [])
        if not zid_id:
            return {'error': 'Missing parameter zid_id',
                'status': 400,
                'content_type': 'application/json'
                }
            

        try:
            # Call the function (assumed to be defined in some model)
            result = request.env['oto.shipping.config'].search([], limit=1).sudo().create_or_update_order(zid_id, store_name, warehouse_code, state, str(returned_products).replace("'", '"'))

            return {'status': 'success', 'result': result,
                'status': 200,
                'content_type': 'application/json'
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e),
                'status': 500,
                'content_type': 'application/json'
            }

