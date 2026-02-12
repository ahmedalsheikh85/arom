from odoo import models, fields, api, _

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    zid_id = fields.Char(
        string='ZID ID',
        help='ZID is a unique identifier for the stock picking, used for tracking and integration purposes.',
        readonly=True,
        copy=False,
        compute='_compute_zid_id',
        store=True
    )
    
    @api.depends('sale_id')
    def _compute_zid_id(self):
        for picking in self:
            picking.zid_id = picking.sale_id.zid_id

    def _get_without_quantities_error_message(self):
        self.ensure_one()

        lines_with_issues = []

        for move in self.move_ids_without_package:
            
            product = move.product_id
            qty_done = move.quantity

            

            location = move.location_id

            available_qty = sum(self.env['stock.quant'].search([
                ('product_id', '=', product.id),
                ('location_id', 'child_of', location.id),
            ]).mapped('quantity'))
            
            print("Available Qty: ", available_qty)

            if qty_done <= 0:
                lines_with_issues.append(_(
                    "- %(product)s: Done quantity (%(done)s) exceeds available stock (%(available)s).",
                    product=product.display_name,
                    done=qty_done,
                    available=available_qty,
                ))
            elif qty_done > available_qty:
                lines_with_issues.append(_(
                    "- %(product)s: Done quantity (%(done)s) exceeds available stock (%(available)s).",
                    product=product.display_name,
                    done=qty_done,
                    available=available_qty,
                ))

        if lines_with_issues:
            return _(
                "You cannot validate this transfer due to the following stock issues:\n\n"
                "%(lines)s\n\n"
                "Please correct the quantities or adjust stock levels before validating.",
                lines="\n".join(lines_with_issues),
            )

        return _(
            "You cannot validate a transfer if no quantities are reserved or done. "
            "To force the transfer, please encode quantities."
        )

            
class StockLocation(models.Model):
    _inherit = 'stock.location'
    
    zid_id = fields.Char(string='ZID ID')
