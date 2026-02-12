from odoo import models, fields


class AccountMove(models.Model):
    _inherit = 'account.move'
    
    zid_id = fields.Char(string="zid id")
    zid_config_id = fields.Many2one('zid.config', string="Zid Configuration", readonly=True)
    zid_payment_method = fields.Char(string='Payment Method')
    payment_status = fields.Char(string='Payment status')
    order_status = fields.Char(string='Order status', tracking=True)
    order_creation_date = fields.Datetime(string="ZID Order Creation Date", readonly=True)
    source = fields.Char(string='Source')
    coupon = fields.Char(string='Coupon')
    store_name = fields.Char(string='Store name')
    client_order_ref = fields.Char(string='Customer')
    shipping_method_name = fields.Char(string='Shipping method')
    shipping_full_address = fields.Char(string='Full address')
    shipping_country_name = fields.Char(string='Country')
    shipping_city_name = fields.Char(string='City')
    shipping_district = fields.Char(string='District')
    qitaf_value = fields.Float(string='Qitaf Value', readonly=True)
    shipping_company_tracking = fields.Char(string='Tracking No')
    order_currency = fields.Char(string='Currency')
    workflow_id = fields.Many2one('sh.auto.sale.workflow', string="Sale Workflow")
    is_boolean = fields.Boolean(string="Is Boolean")
    sh_zid_payment_journal = fields.Many2one('account.journal', string="Zid Payment Journal")
    is_rasma = fields.Boolean(string="Is Rasma", readonly=True)
    is_aromatic = fields.Boolean(string="Is Aromatic", readonly=True)