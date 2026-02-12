from odoo import models, fields


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    pos_order_line_id = fields.Many2one('pos.order.line', string='POS Order Line')
    combo_parent_id = fields.Many2one('pos.order.line', string='Parent Combo Line', store=True)
    combo_parent_product_id = fields.Many2one('product.product', string='Parent Combo Product', store=True)