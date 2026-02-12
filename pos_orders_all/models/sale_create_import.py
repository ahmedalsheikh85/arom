# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from datetime import date, datetime
from odoo.fields import Command

class SaleOrderLine(models.Model):
	_inherit = 'sale.order.line'

	discount_line_type = fields.Selection([('percentage', "Percentage"), 
		('fixed', "Fixed")], string='Discount Type', default='percentage',readonly=True)


	def _prepare_invoice_line(self, **optional_values):
		"""Prepare the values to create the new invoice line for a sales order line.

		:param optional_values: any parameter that should be added to the returned invoice line
		:rtype: dict
		"""
		res = super(SaleOrderLine, self)._prepare_invoice_line(**optional_values)
		res['discount_line_type'] = self.discount_line_type
		return res

		
class InheritPOSOrder(models.Model):
	_inherit = 'pos.order'

	sale_order_ids = fields.Many2many('sale.order',string="Imported Sale Order(s)")

	@api.model
	def _process_order(self, order, existing_order):
		"""Create or update an pos.order from a given dictionary.

		:param dict order: dictionary representing the order.
		:param bool draft: Indicate that the pos_order is not validated yet.
		:param existing_order: order to be updated or False.
		:type existing_order: pos.order.
		:returns: id of created/updated pos.order
		:rtype: int
		"""
		pos_order_id = super()._process_order(order, existing_order)
		pos_order = self.env['pos.order'].browse(pos_order_id)
		if not pos_order.config_id.cancle_order:
			return pos_order_id
		import_sale_order_ids = order.get('sale_order_ids', [])
		for sorder in import_sale_order_ids: 
			sale_order = self.env['sale.order'].browse(sorder[1])
			if sale_order:
				sale_order._action_cancel()
		return pos_order_id

	def create_sales_order(self, partner_id, orderlines,cashier_id):
		sale_object = self.env['sale.order']
		sale_order_line_obj = self.env['sale.order.line']
		vals_list = []
		order_id = sale_object.create({'partner_id': partner_id, 'user_id': cashier_id})
		for dict_line in orderlines:
			product_obj = self.env['product.product']
			product_dict = dict_line.get('product')

			product_tax = product_obj.browse(product_dict.get('id'))
			tax_ids = []
			for tax in product_tax.taxes_id:
				tax_ids.append(tax.id)

			product_name = product_obj.browse(product_dict.get('id')).name
			if product_dict.get('discount_method') == 'fixed' and product_dict.get('discount') != 0:	
				order_line_search = sale_order_line_obj.sudo().search([('name','=','Fixed Discount'),('order_id','=',order_id.id)])
				if not order_line_search:
					sale_order_line_obj.create({
							'display_type': 'line_note',
							'name': 'Fixed Discount',
							'order_id': order_id.id,
						})	
			vals = {'product_id': product_dict.get('id'),
					'name': product_name,
					'product_uom_qty': product_dict.get('quantity'),
					'price_unit': product_dict.get('price_subtotal'),
					'product_uom': product_dict.get('uom_id'),
					'tax_id': [(6, 0, tax_ids)],
					'discount': product_dict.get('discount'),
					'discount_line_type': product_dict.get('discount_method'),
					'order_id': order_id.id}
			vals_list.append(vals)
		sale_order_line_obj.create(vals_list)
						
		return order_id.name