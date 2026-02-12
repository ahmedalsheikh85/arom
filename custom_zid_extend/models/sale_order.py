from odoo import models, fields, api,_
from datetime import datetime
from odoo.exceptions import UserError
from odoo import SUPERUSER_ID
class SaleOrderInherit(models.Model):
    _inherit = 'sale.order'
    
    zid_config_id = fields.Many2one('zid.config', string="Zid Configuration", readonly=True)
    
    zid_id = fields.Char(string="zid id")
    zid_payment_method = fields.Char(string='Payment Method') # in exal payment method
    payment_status = fields.Char(string='Payment status') # in exal payment status

    order_status = fields.Char(string='Order status', tracking=True) # in exal order status
    order_creation_date = fields.Datetime(string="ZID Order Creation Date", readonly=True)

    #The human-readable name indicating the source where the order was created.
    #This field is localized and provides a description of the sale channel,
    # e.g., "Store" or "المتجر الإلكتروني".
    source = fields.Char(string='Source') # in exal source

    coupon = fields.Char(string='Coupon')
    store_name = fields.Char(string='Store name') # The name of the store.
    client_order_ref = fields.Char(string='Customer')

    # shipping info
    shipping_method_name = fields.Char(string='Shipping method ') # in exal shipping method
    shipping_full_address = fields.Char(string='full address') # السعودية
    shipping_country_name = fields.Char(string='Country') # السعودية
    shipping_city_name = fields.Char(string='city') # الرياض
    shipping_district = fields.Char(string='district') # Al-Sulimaniyah
    shipping_company_tracking =fields.Char(string='Tracking No')
    qitaf_value = fields.Float(string='Qitaf Value', readonly=True)

    # currency
    order_currency = fields.Char(string='currency ')

    workflow_id = fields.Many2one(
        'sh.auto.sale.workflow', string="Sale Workflow")
    is_boolean = fields.Boolean(related="company_id.group_auto_sale_workflow")
    sh_zid_payment_journal = fields.Many2one(
        'account.journal', string="Zid Payment Journal")
    
    is_rasma = fields.Boolean(string="Is Rasma", readonly=True)
    is_aromatic = fields.Boolean(
        string="Is Aromatic", readonly=True)
    
    def _prepare_invoice(self):
        res = super()._prepare_invoice()
        res.update({
            'zid_id': self.zid_id,
            'zid_config_id': self.zid_config_id.id,
            'zid_payment_method': self.zid_payment_method,
            'payment_status': self.payment_status,
            'order_status': self.order_status,
            'order_creation_date': self.order_creation_date,
            'source': self.source,
            'coupon': self.coupon,
            'store_name': self.store_name,
            'client_order_ref': self.client_order_ref,
            'shipping_method_name': self.shipping_method_name,
            'shipping_full_address': self.shipping_full_address,
            'shipping_country_name': self.shipping_country_name,
            'shipping_city_name': self.shipping_city_name,
            'shipping_district': self.shipping_district,
            'shipping_company_tracking': self.shipping_company_tracking,
            'order_currency': self.order_currency,
            'workflow_id': self.workflow_id.id,
            'sh_zid_payment_journal': self.sh_zid_payment_journal.id,
            'is_rasma': self.is_rasma,
            'is_aromatic': self.is_aromatic,
            'qitaf_value': self.qitaf_value,
        })
        return res


