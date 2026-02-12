from odoo import models, fields, api


class KitProductQueue(models.Model):
    _name = 'kit.product.queue'
    _description = 'Kit Product Queue'

    product_id = fields.Many2one('product.product')
    location_id = fields.Many2one('stock.location')
    quantity = fields.Float()
    processed = fields.Boolean(default=False)