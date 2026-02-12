# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from odoo.exceptions import AccessError, UserError, RedirectWarning, ValidationError
import random
from odoo import exceptions, _
from datetime import date, datetime
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT



class ProductTemp(models.Model):
	_inherit = 'product.template'

	is_coupon_product = fields.Boolean(string='Coupon Product')


class pos_gift_coupon(models.Model):
	_name = 'pos.gift.coupon'
	_description = "POS Gift Coupon"
	_order = "id desc"

	def print_report_coupons(self):
		return self.env.ref('pos_orders_all.action_gift_coupons').report_action(self)

	@api.model_create_multi
	def create(self, vals_list):
		rec = super(pos_gift_coupon,self).create(vals_list)
		code =(random.randrange(1111111111111,9999999999999))
		rec.write({'c_barcode':str(code)})
		return rec

	@api.model
	def _load_pos_data_domain(self, data):
		return []

	@api.model
	def _load_pos_data_fields(self, config_id):
		return []

	def _load_pos_data(self, data):
		domain = self._load_pos_data_domain(data)
		fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
		user = self.search_read(domain, fields, load=False)
		return {
			'data': user,
			'fields': fields,
		}





	name  = fields.Char('Name')
	product_id  = fields.Many2one('product.product', domain = [('type', '=', 'service'),
		('available_in_pos', '=', True),('is_coupon_product', '=', True)],string='Product')
	c_barcode = fields.Char(string="Coupon Barcode")
	c_barcode_img = fields.Binary('Coupon Barcode Image')
	user_id  =  fields.Many2one('res.users' ,'Created By',default  = lambda self: self.env.user)
	issue_date  =  fields.Datetime(default = datetime.now())
	exp_dat_show = fields.Boolean('Expiry Date.')
	expiry_date  = fields.Datetime(string="Expiry Date")
	max_amount = fields.Float("Maximum amount")
	partner_true = fields.Boolean('Allow for Specific Customer')
	partner_id  =  fields.Many2one('res.partner')
	order_ids = fields.One2many('pos.order','coupon_id')
	active = fields.Boolean('Active',default=True)
	amount  =  fields.Float('Coupon Amount')
	amount_type = fields.Selection([('fix','Fixed'),('per','percentage(%)')],default='fix',string="Amount Type")
	description  =  fields.Text('Note')
	used = fields.Boolean('Used')
	coupon_apply_times = fields.Integer('Coupon Code Apply Limit', default=1)
	coupon_count = fields.Integer('coupon count', default=1)
	coupon_desc = fields.Text('Description')
	apply_coupon_on = fields.Selection([('taxed','Taxed Amount'),
		('untaxed','Untaxed Amount')],default='taxed',string="Apply Coupon on")
	is_categ = fields.Boolean('Allow for Specific Category')
	categ_ids =  fields.Many2many('pos.category' ,string='POS Categories')


class PosSession(models.Model):
	_inherit = "pos.session"

	@api.model
	def _load_pos_data_models(self, config_id):
		result = super()._load_pos_data_models(config_id)
		result.extend(['pos.gift.coupon','stock.location'])
		return result

