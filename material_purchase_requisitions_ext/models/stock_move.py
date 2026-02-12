from odoo import models


class StockMove(models.Model):
    _inherit = 'stock.move'
    
    def unlink(self):
        active_model = self.env.context.get('active_model', '')
        active_id = self.env.context.get('active_id', False)
        active_rec = self.env['stock.picking']
        if active_model == 'stock.picking' and active_id:
            active_rec = self.env['stock.picking'].browse(active_id)
        for move in self:
            if move.picking_id and move.picking_id == active_rec:
                if move.picking_id.custom_requisition_id and not move.picking_id.outgoing_picking:
                    raise ValueError("You cannot delete a second picking's line linked to a material purchase requisition.")
            
        return super().unlink()
