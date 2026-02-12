from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging
import json
import requests
import datetime

_logger = logging.getLogger(__name__)

class OtoShippingConfig(models.Model):
    _name = 'oto.shipping.config'
    _description = 'OTO Shipping Configuration'
    
    name = fields.Char(string='Configuration Name', required=True, default='OTO Shipping Config')
    company_id = fields.Many2one(
        'res.company', 
        string='Company', 
        required=True, 
        default=lambda self: self.env.company
    )
    api_url = fields.Char(
        string='API URL', 
        required=True, 
        default='https://staging-api.tryoto.com',
        help='Base URL for OTO Shipping API'
    )
    refresh_token = fields.Char(
        string='Refresh Token', 
        required=True,
        help='Refresh token for API authentication. Get this from your OTO dashboard.'
    )
    access_token = fields.Char(
        string='Access Token', 
        readonly=True,
        help='Automatically generated access token (valid for 1 hour)'
    )
    token_expiry = fields.Datetime(
        string='Token Expiry', 
        readonly=True,
        help='When the access token expires'
    )
    active = fields.Boolean(string='Active', default=True)
    
    _sql_constraints = [
        ('company_uniq', 'unique(company_id)', 'Only one OTO Shipping configuration per company is allowed!'),
    ]
    
    @api.constrains('api_url')
    def _check_api_url(self):
        for config in self:
            if config.api_url and not config.api_url.startswith(('http://', 'https://')):
                raise ValidationError("API URL must start with http:// or https://")
    
    def _is_token_valid(self):
        """Check if the current access token is still valid"""
        self.ensure_one()
        if not self.access_token or not self.token_expiry:
            return False
        
        now = datetime.datetime.now()
        expiry = fields.Datetime.from_string(self.token_expiry)
        # Add a small buffer (5 minutes) to avoid using tokens that are about to expire
        return now < (expiry - datetime.timedelta(minutes=5))
    
    def _generate_access_token(self):
        """Generate a new access token using the refresh token according to OTO API"""
        self.ensure_one()

        if not self.refresh_token:
            raise ValidationError("Refresh token is missing. Please provide it first.")

        url = f"{self.api_url.rstrip('/')}/rest/v2/refreshToken"
        headers = {'Content-Type': 'application/json'}
        payload = {'refresh_token': self.refresh_token}

        try:
            _logger.info(f"Requesting new OTO access token from {url}")

            response = requests.post(url, headers=headers, json=payload, timeout=15)
            response.raise_for_status()

            data = response.json()
            _logger.debug(f"OTO response: {data}")

            # Expected: {"success": true, "data": {"accessToken": "..."}}
            if not data.get('success'):
                error_message = data.get('message', 'Unknown error from OTO API')
                _logger.error(f"OTO API Error: {error_message}")
                raise ValidationError(f"OTO API Error: {error_message}")

            access_token = data.get('access_token')
            if not access_token:
                raise ValidationError("OTO API did not return an access token.")

            expiry_time = datetime.datetime.now() + datetime.timedelta(hours=1)

            self.write({
                'access_token': access_token,
                'token_expiry': expiry_time,
            })

            _logger.info(f"Access token successfully updated for instance {self.name} (Company: {self.company_id.name})")
            return access_token

        except requests.exceptions.RequestException as e:
            _logger.error(f"Connection error while contacting OTO API: {str(e)}")
            raise ValidationError(f"Failed to connect to OTO API: {str(e)}")

        except Exception as e:
            _logger.exception("Unexpected error while generating OTO access token")
            raise ValidationError(f"Unexpected error: {str(e)}")
        
        
    def get_access_token(self):
        """Get a valid access token (generates new one if expired)"""
        self.ensure_one()
        
        if not self.refresh_token:
            raise ValidationError("Refresh token is not configured. Please set a refresh token first.")
        
        if not self._is_token_valid():
            _logger.info("Access token expired or invalid, generating new one")
            return self._generate_access_token()
        
        return self.access_token
    
    def test_connection(self):
        """Test the API connection by trying to generate an access token"""
        self.ensure_one()
        
        if not self.refresh_token:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Configuration Missing',
                    'message': 'Please set a refresh token first',
                    'type': 'warning',
                    'sticky': False,
                }
            }
        
        try:
            access_token = self.get_access_token()
            
            # Make a simple API call to verify the token works
            test_url = f"{self.api_url}/v1/auth/me"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(test_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Connection Successful',
                        'message': f'Successfully connected to OTO Shipping API for {self.company_id.name}',
                        'type': 'success',
                        'sticky': False,
                    }
                }
            else:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Connection Test Failed',
                        'message': f'API returned status code: {response.status_code}',
                        'type': 'warning',
                        'sticky': False,
                    }
                }
            
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Connection Failed',
                    'message': f'Failed to connect to OTO Shipping API: {str(e)}',
                    'type': 'danger',
                    'sticky': False,
                }
            }
    
    def action_refresh_token(self):
        """Manually refresh the access token"""
        self.ensure_one()
        try:
            self._generate_access_token()
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Token Refreshed',
                    'message': 'Access token has been successfully refreshed',
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Token Refresh Failed',
                    'message': f'Failed to refresh access token: {str(e)}',
                    'type': 'danger',
                    'sticky': False,
                }
            }
    
    def create_oto_product(self, product_data):
        """
        Create product in OTO system
        
        :param product_data: dict - Product data with following structure:
            {
                'productName': 'Pencil',
                'sku': '1234AB123CDE',
                'price': '23.5',
                'taxAmount': '11',
                'barcode': '1245125123421',
                'secondBarcode': '231412312',
                'description': 'This is product description',
                'brandId': 645,
                'imageLink': '',
                'packagingMaterial': True,
                'customAttributes': [
                    {
                        'attributeName': '112',
                        'attributeValue': 'test product'
                    }
                ]
            }
        :return: dict - API response
        """
        self.ensure_one()
        
        if not product_data.get('sku') or not product_data.get('productName'):
            raise ValidationError("Product SKU and Name are required")
        
        try:
            # Get valid access token
            access_token = self.get_access_token()
            
            # Prepare headers with authorization
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            
            url = f"{self.api_url}/rest/v2/createProduct"
            
            # Make API call using requests
            response = requests.request("POST", url, headers=headers, 
                                    data=json.dumps(product_data), timeout=10)
            
            # Log the operation
            _logger.info(
                f"OTO Product Creation - SKU: {product_data.get('sku')}, "
                f"Name: {product_data.get('productName')}, "
                f"Response: {response.status_code}"
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'message': f"Successfully created product {product_data.get('productName')}",
                    'data': result
                }
            else:
                _logger.error(f"OTO API Error: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'message': f"API returned error: {response.status_code} - {response.text}",
                    'data': response.text
                }
                
        except requests.exceptions.RequestException as e:
            _logger.error(f"HTTP Request failed: {str(e)}")
            raise ValidationError(f"Failed to connect to OTO API: {str(e)}")
        except Exception as e:
            _logger.error(f"Failed to create product: {str(e)}")
            raise ValidationError(f"Failed to create product: {str(e)}")
    
    def update_stock_quantity(self, product, location_code, quantity):
        """
        Update stock quantity for a product in OTO system
        
        :param product: product.product record
        :param location_code: string - OTO location code (e.g., 'ASDS')
        :param quantity: float - quantity to set
        :return: dict - API response
        """
        self.ensure_one()
        
        if not product or not location_code:
            return
        
        try:
            # Get valid access token
            access_token = self.get_access_token()
            
            # Prepare payload
            payload = json.dumps({
                "actionType": "set",
                "locationCode": location_code,
                "sku": product.default_code or product.barcode,
                "qty": str(int(quantity))  # Convert to integer string as per API example
            })
            
            
            url = f"{self.api_url}/rest/v2/updateStockQuantity"
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            
            # Make API call using requests
            response = requests.request("POST", url, headers=headers, data=payload, timeout=60)
            
            # Log the operation
            _logger.info(
                f"OTO Stock Update - Product: {product.display_name}, "
                f"Location: {location_code}, Quantity: {quantity}, "
                f"Response: {response.status_code}"
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'message': f"Successfully updated stock for {product.display_name}",
                    'data': result
                }
            else:
                _logger.error(f"OTO API Error: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'message': f"API returned error: {response.status_code} - {response.text}",
                    'data': response.text
                }
                
        except requests.exceptions.RequestException as e:
            _logger.error(f"HTTP Request failed: {str(e)}")
            raise ValidationError(f"Failed to connect to OTO API: {str(e)}")
        except Exception as e:
            _logger.error(f"Failed to update stock quantity: {str(e)}")
            raise ValidationError(f"Failed to update stock quantity: {str(e)}")
    
    def create_or_update_order(self, zid_id, store_name, warehouse_code=None, state=None, returned_products="[]"):
        if not zid_id:
            raise ValidationError("zid_id is required to create or update order.")
        sale_order_id = self.env['sale.order'].search([('zid_id', '=', zid_id)], limit=1)
        queue_id = self.env['sh.zid.queue'].search([('sh_order_id', '=', zid_id), ('queue_type', '=', 'sale_order')], limit=1)
        location_id = self.env['stock.location'].search([('oto_warehouse_id', '=', warehouse_code)], limit=1) if warehouse_code else None
        warehouse_id = location_id.warehouse_id if location_id else None
        store_name = 'Aromatic' if store_name == 'Aromatic-KSA' else store_name
        config_ids = self.env['zid.config'].sudo().search([])
        config = False
        for config in config_ids:
            if config.name == store_name:
                config = config
                break
        if not sale_order_id and not queue_id:
            queue = self.env['sh.zid.queue'].create({
                'company_id': config.company_id.id,
                'sh_queue_name': store_name or 'اروماتيك',
                'sh_current_config': config.id if config else 1,
                'sh_order_id': zid_id,
                'sh_current_state': 'draft',
                'queue_type': 'sale_order',
                'order_status': state,
                'returns_json': returned_products,
                'queue_sync_date': fields.Datetime.now(),
                'warehouse_id': warehouse_id.id if warehouse_id else False
            })
            queue.import_zid_manually()
            return {'success': True}
        else:
            queue = self.env['sh.zid.queue'].search([
                ('sh_order_id', '=', zid_id),
                ('queue_type', '=', 'sale_order'),
            ], limit=1)
            if not queue:
                queue = self.env['sh.zid.queue'].create({
                'company_id': config.company_id.id,
                'sh_queue_name': store_name or 'اروماتيك',
                'sh_current_config': config.id if config else 1,
                'sh_order_id': zid_id,
                'sh_current_state': 'draft',
                'queue_type': 'sale_order',
                'order_status': state,
                'returns_json': returned_products,
                'queue_sync_date': fields.Datetime.now(),
                'warehouse_id': warehouse_id.id if warehouse_id else False
            })
            else:
                if queue.order_status != state:
                    queue.write({
                        'sh_current_state': 'draft',
                        'order_status': state,
                        'returns_json': returned_products,
                        'queue_sync_date': fields.Datetime.now(),
                        'warehouse_id': warehouse_id.id if warehouse_id else False
                    })
            return {'success': True, 'message': 'Order updated successfully'}
            
        
    @api.model
    def cron_refresh_tokens(self):
        """Cron job to refresh tokens that are about to expire"""
        configs = self.search([])
        for config in configs:
            try:
                if not config._is_token_valid():
                    config._generate_access_token()
                    _logger.info(f"Refreshed token for {config.company_id.name}")
            except Exception as e:
                _logger.error(f"Failed to refresh token for {config.company_id.name}: {str(e)}")