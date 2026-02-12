# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from datetime import date, datetime
import random
import pytz
from odoo.exceptions import ValidationError, UserError

class PosOrderLineInherit(models.Model):
	_inherit = 'pos.order.line'

	original_line_id = fields.Many2one('pos.order.line', string="original Line")
	return_qty = fields.Float('Return Qty', compute='_compute_return_qty')
 
	@api.depends('refund_orderline_ids')
	def _compute_return_qty(self):
		for orderline in self:
			orderline.return_qty = -sum(orderline.mapped('refund_orderline_ids.qty'))
 
class pos_order(models.Model):
	_inherit = 'pos.order'

	pos_order_date = fields.Date('Oder Date', compute='get_order_date')
	barcode = fields.Char(string="Order Barcode")
	barcode_img = fields.Binary('Order Barcode Image')
	return_order_ref = fields.Many2one('pos.order',string="Return Order Ref")
	location_id = fields.Many2one(
		comodel_name='stock.location',related='config_id.stock_location_id',
		string="Location", store=True,readonly=True)

	
	def _load_pos_data(self,data):
		config_id = self.env['pos.config'].browse(data['pos.config']['data'][0]['id'])
		session_domain = []
		order_domain = []
		sessions = []
		if config_id.show_order:
			if config_id.pos_session_limit == 'all':
				sessions = self.env['pos.session'].search([*self.env['pos.session']._check_company_domain(config_id.company_id),('config_id','=',config_id.id)])
			elif config_id.pos_session_limit == 'last3':
				sessions = self.env['pos.session'].search([
					*self.env['pos.session']._check_company_domain(config_id.company_id),('config_id','=',config_id.id)], limit=3, order='id desc')
			elif config_id.pos_session_limit == 'last5':
				sessions = self.env['pos.session'].search([
					*self.env['pos.session']._check_company_domain(config_id.company_id),('config_id','=',config_id.id)], limit=5, order='id desc')
			elif config_id.pos_session_limit == 'current_day':
				domain = [('date_order', '>=', fields.Date.today()), ('date_order', '<', fields.Date.add(fields.Date.today(), days=1)),('config_id','=',config_id.id)]
				# domain.append(order_domain)
			if(sessions):
				s_ids = sessions.ids + [(data['pos.session']['data'][0]['id'])]
				domain = [('session_id', 'in', s_ids)]
			# domain.append(session_domain)
		else:
			domain = self._load_pos_data_domain(data)
		fields_data = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
		orders = self.search_read(domain, fields_data, load=False)
		return {
			'data': orders,
			'fields': fields_data,
		}

	@api.model
	def _load_pos_data_domain(self, data):
		session_id = data['pos.session']['data'][0]['id']
		config = self.env["pos.session"].browse(session_id).config_id
		if(config.show_order):
			return [('state', 'in', ['draft','paid','invoiced','done']), ('session_id', '=', data['pos.session']['data'][0]['id'])]
		return super(pos_order, self)._load_pos_data_domain(data)

	def get_order_date(self):
		for order in self:
			order.pos_order_date = order.date_order.date()

	def print_pos_receipt(self):
		orderlines = []
		paymentlines = []
		discount = 0

		for orderline in self.lines:
			new_vals = {
				'id': orderline.id,
				'product_id': orderline.product_id.name,
				'total_price' : orderline.price_subtotal_incl,
				'qty': orderline.qty,
				'price_unit': orderline.price_unit,
				'discount': orderline.discount,
				}
				
			discount += (orderline.price_unit * orderline.qty * orderline.discount) / 100
			orderlines.append(new_vals)

		for payment in self.payment_ids:
			if payment.amount > 0:
				temp = {
					'amount': payment.amount,
					'name': payment.payment_method_id.name
				}
				paymentlines.append(temp)
		tz = pytz.timezone(self.user_id.tz or 'UTC')
		
		vals = {
			'discount': discount,
			'orderlines': orderlines,
			'paymentlines': paymentlines,
			'change': self.amount_return,
			'subtotal': self.amount_total - self.amount_tax,
			'tax': self.amount_tax,
			'barcode': self.barcode,
			'user_name' : self.user_id.name,
			'date_order':self.date_order.now(tz=tz).strftime("%Y-%m-%d %H:%M:%S")
		}
		
		return vals




