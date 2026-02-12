from odoo import models, fields
from odoo.exceptions import UserError
import logging
import re

_logger = logging.getLogger(__name__)


class ProductProduct(models.Model):
    _inherit = 'product.product'
    
    is_synced_with_oto = fields.Boolean(string="Synced with OTO", default=False)
    
    def action_sync_product_to_oto(self):
        """
        Server Action: Sync product to OTO
        This can be used as a server action on product.template or product.product
        """
        for product in self:
            # Get the OTO configuration
            oto_config = self.env['oto.shipping.config'].search([
                ('company_id', '=', self.env.company.id),
                ('active', '=', True)
            ], limit=1)
            
            if not oto_config:
                raise UserError("No active OTO Shipping configuration found for this company")
            
            # Prepare product data for OTO
            name = re.sub(r'\[\d+\]', '', product.display_name).strip()
            product_data = {
                'productName': name,
                'sku': product.default_code,
                'price': str(product.list_price),
                'barcode': product.barcode or '',
                'taxAmount': '0',
                'secondBarcode': '',  # Additional barcode field if available
                'description': product.description or product.name,
            }
            
            try:
                # Create product in OTO
                result = oto_config.create_oto_product(product_data)
                
                if result['success']:
                    # Log successful sync
                    _logger.info(f"Successfully synced product {product.name} to OTO")
                    
                    # You might want to add a field to mark product as synced
                    if hasattr(product, 'is_synced_with_oto'):
                        product.write({'is_synced_with_oto': True})
                        
                else:
                    _logger.error(f"Failed to sync product {product.name} to OTO: {result['message']}")
                    raise UserError(f"Failed to sync product to OTO: {result['message']}")
                    
            except Exception as e:
                _logger.error(f"Error syncing product {product.name} to OTO: {str(e)}")
                raise UserError(f"Error syncing product to OTO: {str(e)}")
