from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class StockQuant(models.Model):
    _inherit = 'stock.quant'
    
    available_qty_stored = fields.Float()
    uploaded_to_oto = fields.Boolean(default=False)
    uploaded_to_zid = fields.Boolean(default=False)
    
    @api.depends('quantity', 'reserved_quantity')
    def _compute_available_quantity(self):
        for quant in self:
            quant.available_qty_stored = quant.available_quantity = quant.quantity - quant.reserved_quantity
            
    def write(self, vals):
        if not self.location_id.oto_warehouse_id and not self.location_id.zid_id:
            return super().write(vals)
        if not 'available_qty_stored' in vals and not 'reserved_quantity' in vals:
            return super().write(vals)
        if 'available_qty_stored' in vals:
            new_value = vals['available_qty_stored']
            old_value = self.available_qty_stored
            if new_value == old_value:
                return super().write(vals)
        if self.location_id.oto_warehouse_id:
            vals['uploaded_to_oto'] = False
        if self.location_id.zid_id:
            vals['uploaded_to_zid'] = False
        res = super().write(vals)
        boms = self.env['mrp.bom'].search([
            ('type', '=', 'phantom'), 
            ('bom_line_ids.product_id', '=', self.product_id.id)
        ])
        
        for bom in boms:
            bom_line = bom.bom_line_ids.filtered(lambda l: l.product_id == self.product_id)
            if not bom_line:
                continue
            
            available_kit_qty = self._calculate_available_kit_quantity(bom, self.location_id, self.available_qty_stored)
            
            kit_product = bom.product_tmpl_id.product_variant_id
            queue = self.env['kit.product.queue'].search([
                ('product_id', '=', kit_product.id), 
                ('location_id', '=', self.location_id.id)
            ], limit=1)
            
            if queue:
                queue.quantity = available_kit_qty
                queue.processed = False
            else:
                self.env['kit.product.queue'].create({
                    'product_id': kit_product.id,
                    'location_id': self.location_id.id,
                    'quantity': available_kit_qty,
                })        
        return res
        
        
    
    def _calculate_available_kit_quantity(self, bom, location, current_product_qty):
        """
        Calculate how many units of a kit can be made given current component quantities.
        For the component being updated (self.product_id), use the provided quantity.
        """
        min_kits = float('inf')
        
        for bom_line in bom.bom_line_ids:
            if bom_line.product_id == self.product_id:
                # Use the provided quantity for this product
                available_qty = current_product_qty
            else:
                # Get actual stock quantity for other components
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', bom_line.product_id.id),
                    ('location_id', '=', location.id)
                ])
                available_qty = sum(quants.mapped('available_quantity'))
                available_qty = sum(quants.mapped('available_qty_stored'))
                
            
            # Convert to BOM line UoM if needed
            available_qty = bom_line.product_id.uom_id._compute_quantity(
                available_qty, 
                bom_line.product_uom_id
            )
            
            # Calculate how many kits can be made from this component
            required_qty_per_kit = bom_line.product_qty
            if required_qty_per_kit > 0:
                kits_from_component = available_qty / required_qty_per_kit
                min_kits = min(min_kits, kits_from_component)
        min_kits = max(min_kits, 0)  
        
        return int(min_kits) if min_kits != float('inf') else 0

    # def write(self, vals):
    #     if 'available_qty_stored' in vals or 'reserved_quantity' in vals:
    #         available_qty_stored = vals.get('available_qty_stored', 0)
    #         reserved_quantity = vals.get('reserved_quantity', 0)
    #         qty = available_qty_stored
    #         if qty == 0:
    #             qty = self.quantity - reserved_quantity
    #         for quant in self:
    #             if quant.location_id.oto_warehouse_id:
    #                 # Placeholder for OTO Shipping API integration
    #                 _logger.info(f"Syncing quantity change for product {quant.product_id.id} in OTO warehouse {quant.location_id.oto_warehouse_id}")
    #                 oto_instance = self.env['oto.shipping.config'].search([('company_id', '=', quant.company_id.id)], limit=1)
    #                 if oto_instance:
    #                     oto_instance.update_stock_quantity(quant.product_id, quant.location_id.oto_warehouse_id, qty)
    #                 # Here you would add the actual API call to sync the quantity
    #     return super().write(vals)
