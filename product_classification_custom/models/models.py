# -*- coding: utf-8 -*-

from odoo import models, fields, api


class product_classification_custom(models.Model):
     _inherit = 'product.template'

     # Aromatic products
     aromatic = fields.Boolean(string="Aromatic products",help="Description products aromatic")
     # Rasma products
     rasma = fields.Boolean(string="Rasma products",help="Description products Rasma")
     # Amazing products
     amazing = fields.Boolean(string="Amazing products",help="Description products Amazing")
     # Perfuming products
     Perfuming = fields.Boolean(string="Perfuming products",help="Description products Perfuming")
     # IT products
     it_products = fields.Boolean(string="IT products", help="Description IT Products")
     # Projects products
     projects_products = fields.Boolean(string="Projects products", help="Description Projects Products")
     # HR products
     hr_products = fields.Boolean(string="HR products", help="Description HR Products")
     # WH products
     wh_products = fields.Boolean(string="WH products", help="Description WH Products")
     # Marketing products
     marketing_products = fields.Boolean(string="Marketing products", help="Description Other Products")
     # Supply Chain Products
     supply_chain_products = fields.Boolean(string="Supply Chain products", help="Description Supply Chain Products")
     # Others
     Other = fields.Boolean(string="Other products", help="Description Other Products")
