from odoo import models, fields, api,_
from datetime import datetime
from odoo.exceptions import UserError
from odoo import SUPERUSER_ID
import math
import socket
import logging
import json

_logger = logging.getLogger(__name__)


PAGE_COUNTER = 1

class ZidQueueInherit(models.Model):
    _inherit = 'sh.zid.queue'
    
    order_status = fields.Char("Order Status",)
    company_id = fields.Many2one('res.company')
    warehouse_id = fields.Many2one('stock.warehouse', string="Warehouse")
    returns_json = fields.Char()
    order_creation_date = fields.Datetime(string="ZID Order Creation Date", readonly=True)
        
class ZidImportOrder(models.TransientModel):
    _inherit = 'sh.zid.import.order'
    
    def get_orders(self):
         
    
        if not self.check_internet_connection():
            raise UserError(_("No internet connection. Please check your connection and try again."))
     
        self.ensure_one()
        zid_config = self.env['zid.config'].search([
            ('id', '=', self.env.context.get('active_id'))
        ])
        if not zid_config:
            zid_config.zid_log('Something went wrong !', state='error')
            return
        if not zid_config.import_order:
            zid_config.zid_log('Please select the import order checkbox !', state='error')
            return
        if not (zid_config.authorization and zid_config.access_token):
            zid_config.zid_log('Please generaet the credentials first !', state='error')
            return
        global PAGE_COUNTER
        # ---------------- Import By ID ----------------
        if self.zid_order_filter == 'import_by_id':
            if not self.sh_zid_ids:
                zid_config.zid_log('Please enter the zid ids !', state='error')
                return
            zid_id_list = self.sh_zid_ids.split(",")
            if not zid_id_list:
                zid_config.zid_log('Please enter the zid ids !', state='error')
                return
            for zid_order_id in zid_id_list:
                if not zid_order_id:
                    continue
                status, message = self._get_zid_order_by_id(zid_config, zid_order_id)
                message = f'{zid_order_id}: {message}'
                zid_config.zid_log(message, state=status)
            return
        querystring = {
            "per_page": "100",
            "page": "%s" % (PAGE_COUNTER)
        }
        # ---------------- Import By Date -----------------
        if self.sh_from_date_order and self.sh_to_date_order:
            querystring.update({
                "date_from": "%s" % (self.sh_from_date_order.date()),
                "date_to": "%s" % (self.sh_to_date_order.date()),
                "date_attribute": "created_at",
            })

        # ------------------- Get request -------------------
        success, res_json = zid_config._get_req('orders', querystring)
        if not success:
            zid_config.zid_log(res_json, state='error')
            return

        if 'error' in res_json:
            zid_config.zid_log(res_json['error'], state='error')
            return
        orders = False
        print(res_json)
        if 'orders' in res_json:
            orders = res_json['orders']
        if not orders:
            if PAGE_COUNTER == 1:
                zid_config.zid_log("Can't find any order to import !", state='error')
            PAGE_COUNTER = 1
            return
        created = 0
        for order in orders:
            stage_name_list = []
            if self.sh_zid_stage_ids:
                stage_name_list = self.sh_zid_stage_ids.mapped('name')
            if not order.get('order_status'):
                continue
            if not order['order_status'].get('code'):
                continue
            if order['order_status']['code'] not in stage_name_list:
                continue
            zid_id = order.get('id')
            if not zid_id:
                continue
            find_in_sale_order = self.env['sale.order'].search(
                [('zid_id', '=', zid_id)])
            if find_in_sale_order:
                continue
            find_in_queue = self.env['sh.zid.queue'].search([
                ('sh_order_id', '=', zid_id),
                ('queue_type', '=', 'sale_order')
            ])
            if find_in_queue:
                created += 1
                find_in_queue._draft()
            else:
                created += 1
                zid_config.create_queue('sale_order', zid_id, zid_config.name,order['order_status']['code'], order.get('created_at') )

        zid_config.last_sync_order = datetime.now()
        if created:
            zid_config.zid_log(f"{created} orders added in the queue")
        elif PAGE_COUNTER == 1:
            zid_config.zid_log("No Order Found !")
        PAGE_COUNTER += 1
        self.get_orders()

class ZidConfigInherit(models.Model):
    _inherit = "zid.config"
    
    zid_partner_id = fields.Many2one('res.partner', string="Customer")
    is_rasma = fields.Boolean(string="Is Rasma", default=False)
    is_aromatic = fields.Boolean(string="Is Aromatic", default=False)
    analytic_account_id = fields.Many2one('account.analytic.account', string="Analytic Account")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string='Company', required=True)
    
    def create_queue(self, queue_type, zid_id, name, order_status="", created_at=None):
        vals = {
            'sh_queue_name': self.name,
            'queue_type': queue_type,
            'queue_sync_date': datetime.now(),
            'sh_current_state': 'draft',
            'sh_current_config': self.id,
            'order_status': order_status,
            'company_id': self.company_id.id,
        }
        if queue_type == 'sale_order':
            vals.update({'sh_order_id': zid_id, 'order_status': order_status})
            if created_at:
                vals.update({'order_creation_date': created_at})
        elif queue_type == 'product':
            vals.update({'sh_product_id': zid_id})
        elif queue_type == 'customer':
            vals.update({'sh_customer_id': zid_id})
        self.env['sh.zid.queue'].create(vals)
        
    def manage_import_order(self):
        '''Import one by one order from queue to sale.order '''
        domain = [('queue_type', '=', 'sale_order'), 
                  ('sh_current_state', '=', 'error'),
                  ('sh_note', 'ilike', 'Too Many Attempts')]
        get_con = self.env['sh.zid.queue'].search(
            domain, order="create_date asc", limit=20)
        if not get_con:
            domain = [('queue_type', '=', 'sale_order'),
                    ('sh_current_state', '=', 'draft')]
            get_con = self.env['sh.zid.queue'].search(
                domain, order="create_date asc", limit=20)
        if get_con:
            counter = 0
            # =================================================================
            # Import one by one order From queue and display Message in log
            # =================================================================
            for data in get_con:
                counter += 1
                data.sh_current_config.import_orders(data.sh_order_id, warehouse_id=data.warehouse_id, order_status=data.order_status, return_lines=data.returns_json)
            if counter:
                get_con[0].sh_current_config.zid_log(f"Cron : Imported Successfully {counter} Orders")

    def import_orders(self, import_values, warehouse_id=False, order_status=None, return_lines=[]):
        _logger.info("Importing order with zid id:")
        _logger.info(import_values)
        self = self.with_company(self.company_id)
        print("Importing order with zid id:", import_values)
        '''Import one order at a time get order value using zid order id'''
        if not self.authorization or not self.access_token:
            queue = self.env['sh.zid.queue'].search(
                [('sh_order_id', '=', import_values)], limit=1)
            queue._error("Plz Genearte Token Before Importing")
            self.zid_log('No Token Found, genearte token again', 'customer', state='error')
            raise UserError(_("Plz Genearte Token Before Importing"))
        queue = self.env['sh.zid.queue'].search(
            [('sh_order_id', '=', import_values)], limit=1)
        stop = False
        try:
            one_count = 0
            success, res_json = queue.sh_current_config._get_req('order_by_id', zid_id=import_values)
            if not success:
                queue._error(res_json)
                return
            # ==================================================================
            # Get all fields value of sale order from zid
            # ==================================================================
            if not 'error' in res_json:
                # Basic Information for zid order to be imported to sale order
                created = 0
                order_lines = []
                taxes_list = []
                state = 'draft'
                customer = False
                order_total = 0.0
                workflow_id = False
                currency_code = False
                sh_zid_payment_journal = False
                order = res_json.get('order')
                qitaf_value = 0
                if order.get('payment', False):
                    for item in order["payment"]["invoice"]:
                        if item["code"] == "qitaf_redemption":
                            qitaf_value = item["value"]
                            break
                zid_id = order.get('id')
                # Get discount code
                if order.get('code'):
                    code = order.get('code')
                # Get currency code
                if order.get('currency_code'):
                    currency_code = order.get('currency_code')
                # Get zed order total
                if order.get('order_total'):
                    order_total = order.get('order_total')
                # =======================================================================
                # Prepare order_line with product,description, quantity , price , tax
                # =======================================================================
                # Counts of products in count
                products_count = 0.0
                if order.get('products_count'):
                    products_count = order.get('products_count')
                
                # shipping
                sh_charge = 0.0
                # free_shipping_coupon
                free_shipping_coupon = 0.0
                # coupon
                dis = 0.0
                # shipping_discount
                sh_discount = 0.0
                # Subtotal before vat
                sub_totals_before_vat = 0.0
                if order.get('payment'):
                    for invoice_details in order['payment']['invoice']:
                        if invoice_details['code'] == 'shipping':
                            sh_charge += float(invoice_details['value'])
                        if invoice_details['code'] == 'free_shipping_coupon':
                            free_shipping_coupon += float(invoice_details['value'])
                        if invoice_details['code'] == 'coupon':
                            dis += float(invoice_details['value'])
                        if invoice_details['code'] == 'shipping_discount': 
                            sh_discount += float(invoice_details['value'])
                        if invoice_details['code'] == 'sub_totals_before_vat': 
                            sub_totals_before_vat += float(invoice_details['value'])
                
                # Percentage of discount
                dicscount_percentage = 0.0
                # New discount after distributed the value of dis for product count
                new_discount = 0.0
                # Product Price after distribute the value of sub_totals_before_vat between product counts
                product_price = 0.0
                
                # ==================================================================
                # [FIX] توزيع الخصم فقط على المنتجات التي لها سعر
                # 
                # المشكلة السابقة:
                # كان الخصم يتم توزيعه بالتساوي على جميع المنتجات بما في ذلك المنتجات التي سعرها صفر
                # مما كان يتسبب في توزيع غير عادل للخصم وتأثير سلبي على الحسابات
                #
                # الحل:
                # - تم تعديل آلية توزيع الخصم ليكون فقط على المنتجات التي لها سعر (أكبر من الصفر)
                # - يتم حساب حصة كل منتج من إجمالي قيمة المنتجات ذات السعر
                # - يتم توزيع الخصم بنسبة مساهمة كل منتج في القيمة الإجمالية
                # - المنتجات التي سعرها صفر لا تحصل على أي خصم
                #
                # مثال:
                # - المنتج 1: السعر = 0، الكمية = 1 → لا خصم
                # - المنتج 2: السعر = 100، الكمية = 1 → خصم 10 ريال (33.33% من 30)
                # - المنتج 3: السعر = 200، الكمية = 1 → خصم 20 ريال (66.67% من 30)
                # - إجمالي الخصم: 30 ريال
                #
                # التأثير:
                # - تحسين دقة الحسابات المالية
                # - منع التوزيع غير العادل للخصم
                # - تحسين تجربة المستخدم في إدارة الطلبات
                # ==================================================================

                if order.get('products'):
                    quantity = 0.0
                    price = 0.0
                    total = 0.0
                    price_value = 0.0
                    price_subtotal = 0.0
                    price_subtotal_rounded = 0.0
                    taxes_list = []
                    tax_Free_delivery = []
                    # products on Zid order
                    products = order.get('products')
                    
                    # ==================================================================
                    # حساب الخصم فقط للمنتجات التي لها سعر (تم التعديل هنا)
                    # ==================================================================
                    if dis < 0.0:
                        # ==================================================================
                        # [FIX] إضافة الضريبة إلى قيمة الخصم القادمة من zid
                        # 
                        # المشكلة:
                        # الخصم القادم من zid غير شامل للضريبة (15%)، بينما في النظام المحلي
                        # الخصم يجب أن يكون شاملاً للضريبة لتتوافق الحسابات
                        #
                        # الحل:
                        # ضرب قيمة الخصم في 1.15 لإضافة الضريبة قبل التوزيع
                        # ==================================================================
                        dis_with_tax = abs(dis) * 1.15  # إضافة 15% ضريبة إلى قيمة الخصم
                        
                        # حساب إجمالي سعر المنتجات التي لها سعر (أكبر من الصفر)
                        total_price_of_products_with_value = 0.0
                        products_with_price_count = 0
                        
                        for product in products:
                            if float(product.get('price', 0)) > 0:
                                total_price_of_products_with_value += float(product.get('price', 0)) * float(product.get('quantity', 1))
                                products_with_price_count += 1
                        
                        # إذا كان هناك منتجات لها سعر، وزع الخصم عليها فقط
                        if products_with_price_count > 0 and total_price_of_products_with_value > 0:
                            for product in products:
                                product_price_val = float(product.get('price', 0))
                                product_quantity = float(product.get('quantity', 1))
                                
                                if product_price_val > 0:
                                    # حساب حصة المنتج من إجمالي السعر
                                    product_share = (product_price_val * product_quantity) / total_price_of_products_with_value
                                    product_discount = dis_with_tax * product_share
                                    discount_percentage = (product_discount / (product_price_val * product_quantity)) * 100
                                    
                                    # تخزين قيمة الخصم لهذا المنتج لاستخدامها لاحقاً
                                    product['calculated_discount'] = product_discount
                                    product['calculated_discount_percentage'] = discount_percentage
                                else:
                                    # للمنتجات بسعر صفر - لا خصم
                                    product['calculated_discount'] = 0
                                    product['calculated_discount_percentage'] = 0
                        else:
                            # إذا لم يكن هناك منتجات بسعر، استخدم التوزيع القديم مع إضافة الضريبة
                            new_discount = (dis_with_tax / order.get('products_count'))
                            product_price_val = (abs(sub_totals_before_vat) / order.get('products_count'))
                            dicscount_percentage = (new_discount / product_price_val) * 100 if product_price_val > 0 else 0
                            
                            for product in products:
                                product['calculated_discount'] = new_discount
                                product['calculated_discount_percentage'] = dicscount_percentage
                    
                    # ==================================================================
                    # الكود القديم الذي تم تعليقه (التوزيع المتساوي على جميع المنتجات)
                    # ==================================================================
                    # if dis < 0.0 :
                    #     new_discount = (abs(dis) /order.get('products_count'))
                    #     product_price = (abs(sub_totals_before_vat) /order.get('products_count'))
                    #     dicscount_percentage = (new_discount /product_price ) * 100

                    
                    for product in products:

                        barcode = product.get('barcode', 'No_barcode')
                        product_id = False
                        if barcode is not None:
                            product_id = self.env['product.template'].search(
                                [('barcode', '=', product.get('barcode', 'No_barcode'))], limit=1)
                        
                        if not product_id:
                            product_id = self.env['product.template'].search(
                            [('default_code', 'ilike', product.get('sku').replace('#', ''))], limit=1)
                        product_vairiant_id = False
                        if False:
                            product_vairiant_id = product_id.product_variant_id
                        else:
                            product_vairiant_id = False
                            barcode = product.get('barcode', False)
                            if barcode:
                                product_vairiant_id = self.env['product.product'].search(
                                    [('barcode', '=', barcode)], limit=1)
                            if not product_vairiant_id:
                                product_vairiant_id = self.env['product.product'].search(
                                [('default_code', 'ilike', product.get('sku').replace('#', ''))], limit=1)
                                
                            product_id = product_vairiant_id.product_tmpl_id
                        if not product_vairiant_id:
                            queue.sh_note = queue_error = product['name'] + " does not have sku or not found in odoo with sku " + product['sku']
                            queue.sh_current_state = 'error'
                            stop = True  
                        if 'quantity' in product:
                            quantity = product['quantity']
                        if 'price' in product:
                            price = product['price']
                        if 'total' in product:
                            total = product['total']
                        if 'tax_percentage' in product:
                            discount_product = product['tax_percentage']
                        # If Product Taxable
                        if product['is_taxable']:
                            # If there are tax percentage in products
                            if product['tax_percentage'] > 0:
                                # find tax percentage from taxes based on tax percentage
                                tax_percentage = self.env['account.tax'].search(
                                    [('amount', '=', (product['tax_percentage']*100)), ('type_tax_use', '=', 'sale')], limit=1)
                                # If not found tax percentage create it
                                if not tax_percentage:
                                    tax_vals = {
                                        'name': 'Tax' + str(product['tax_percentage'])+'%',
                                        'amount': float(product['tax_percentage']*100),
                                        'type_tax_use': 'sale',
                                    }
                                    tax_percentage = self.env['account.tax'].create(
                                        tax_vals)
                                taxes_list.append(tax_percentage.id)
                        if not stop:
                            # Price value of sale order line after tax
                            price_value = price * product['tax_percentage']
                            # sub total of sale order line after taking tax and discount
                            price_subtotal = price_value - product.get('calculated_discount', 0)
                            # Rounded Sub total
                            price_subtotal_rounded = math.ceil(price_subtotal)
                            order_lines.append([0, 0,
                                                {
                                                    'product_id': product_vairiant_id.id,
                                                    'name': product_id.name ,
                                                    'analytic_distribution': {str(self.analytic_account_id.id): 100} if self.analytic_account_id else {},
                                                    'analytic_account_id': self.analytic_account_id.id,
                                                    'product_uom_qty': quantity,
                                                    'discount': product.get('calculated_discount_percentage', 0),
                                                    'fixed_discount_amount': product.get('calculated_discount', 0),
                                                    'price_unit': price,
                                                    'tax_id': [(6, 0, taxes_list)],
                                                }])
                # Check for dicosunt and shipping
                vat =0.0
                sub_totals_after_vat = 0.0
                shipping_charge = 0.0
                discount = 0.0
                shipping_discount = 0.0
                if order.get('payment'):
                    for invoice_details in order['payment']['invoice']:
                        if invoice_details['code'] == 'vat':
                            vat = float(invoice_details['value'])
                        if invoice_details['code'] == 'sub_totals_after_vat':  
                            sub_totals_after_vat = float(invoice_details['value'])
                        if invoice_details['code'] == 'shipping': 
                            shipping_charge = float(invoice_details['value'])
                        if invoice_details['code'] == 'free_shipping_coupon':
                            shipping_discount += float(invoice_details['value'])
                        if invoice_details['code'] == 'coupon': 
                            discount += float(invoice_details['value'])
                        if invoice_details['code'] == 'shipping_discount': 
                            shipping_discount += float(invoice_details['value']) 
                    # ==================================================================
                # Add shipping method on order_line if exist
                # ==================================================================
                Cal_shipping_charge =0.0
                free_ship_coupon = 0.0
                shipping_discount2 = 0.0
                
                if shipping_discount < 0.0:
                    shipping_discount2 =  (abs(shipping_discount) / shipping_charge ) * 100

                if shipping_charge > 0.0 and taxes_list:
                    Cal_shipping_charge = shipping_charge + ((shipping_charge * 15)/100)

                if order.get('shipping'):
                    if order.get('shipping')['method']:
                        shipping_method = order.get(
                            'shipping')['method']['name']
                        shipping_method_already_import = self.env['delivery.carrier'].search(
                            [('zid_name', '=', shipping_method)], limit=1)
                        if not shipping_method_already_import:
                            product_alreay_imported = False
                            if not shipping_method_already_import:
                                if shipping_method:
                                    product_alreay_imported = self.env['product.template'].search(
                                        [('name', '=', shipping_method)], limit=1)
                                    if not product_alreay_imported:
                                        vals = {
                                            'name': shipping_method,
                                        }
                                        product_alreay_imported = self.env['product.template'].create(
                                            vals)
                                deliver_option_vals = {
                                    'name': shipping_method,
                                    'product_id':34286,
                                    'delivery_type': 'fixed',
                                    'zid_name': shipping_method,
                                }
                                shipping_method_already_import = self.env['delivery.carrier'].create(
                                    deliver_option_vals)
                        tax_Free_delivery.append(1)
                        order_lines.append([0, 0,
                                            {
                                                'product_id': 34307,
                                                'name': 'التوصيل ', 
                                                'product_uom_qty': 1.0,
                                                'discount': shipping_discount2,
                                                'price_unit':format(Cal_shipping_charge, ".2f"),
                                                'is_delivery' : True,
                                                'tax_id': [(6, 0,taxes_list)],
                                                'analytic_distribution': {str(self.analytic_account_id.id): 100} if self.analytic_account_id else {},
                                                'analytic_account_id': self.analytic_account_id.id,
                                            }])
                # ==================================================================
                # Get payment method(Journal) from zid
                # ==================================================================
                if not stop:
                    if order.get('payment'):
                        if order.get('payment')['method']:
                            sh_zid_payment_journal = self.env['account.journal'].search(
                                [('zid_code', '=', order.get('payment')['method']['code'])], limit=1)
                    domain = [('zid_id', '=', zid_id)]
                    already_imported = self.env['sale.order'].search(domain)
                    if currency_code:
                        pricelist_id = self.env['product.pricelist'].search(
                            [('currency_id.name', '=', currency_code)], limit=1).id
                    
                    if order_status or order.get('order_status'):
                        workflow_id = self.env['sh.auto.sale.workflow'].search(
                            [('zid_order_state', '=', order_status)], limit=1).id
                    if not workflow_id:
                    	workflow_id = self.env['sh.auto.sale.workflow'].search(
                            [('zid_order_state', '=', order.get('order_status')['code'])], limit=1).id
                    coupon_code = None
                    if order.get('coupon'):
                        coupon_code = order.get('coupon')['code']
                    location_id = False  
                    if order.get('inventory_address'):
                        inventory_address = order.get('inventory_address')
                        location_id = self.env['stock.location'].search(
                            [('zid_id', '=', inventory_address.get('id'))], limit=1)
                    vals = {
                        'company_id': self.company_id.id,
                        'zid_id': zid_id,
                        'zid_config_id':self.id,
                        'order_creation_date': order.get('created_at'),
                        'state': state,
                        'partner_id': self.zid_partner_id.id if self.zid_partner_id else customer.id,
                        'order_line': order_lines,
                        'user_id': SUPERUSER_ID,
                        'amount_total': order_total,
                        'workflow_id': workflow_id,
                        'pricelist_id': pricelist_id if pricelist_id else customer.property_product_pricelist.id,
                        'sh_zid_payment_journal': sh_zid_payment_journal.id if order.get('payment') and order.get('payment')['method'] and sh_zid_payment_journal else False,
                        'zid_payment_method':order.get('payment')['method']['name'],
                        'payment_status': order.get('payment_status'),
                        'order_status': order_status,
                        'source': order.get('source'),
                        'coupon': order.get('coupon')['code'] if order.get('coupon') else '',
                        'store_name':order.get('store_name') ,
                        'shipping_method_name':order.get('shipping')['method']['name'] ,
                        'shipping_full_address':order.get('shipping')['address']['formatted_address'],
                        'shipping_country_name':order.get('shipping')['address']['country']['name'],
                        'shipping_city_name':order.get('shipping')['address']['city']['name'],
                        'shipping_district':order.get('shipping')['address']['district'],
                        'shipping_company_tracking':order.get('shipping')['method']['tracking']['number'],
                        'order_currency': order.get('currency')['order_currency']['code'],
                        'client_order_ref': order.get('customer')['name'],
                        'qitaf_value': qitaf_value}
                    if self.delivery_warehosue:
                        vals['warehouse_id'] = self.delivery_warehosue.id
                    if warehouse_id:
                        vals['warehouse_id'] = warehouse_id.id
                    if location_id:
                        vals['warehouse_id'] = location_id.warehouse_id.id
                    if self.sh_zid_id_appear_in_order:
                        vals.update({
                            'name': zid_id,
                        })
                    _logger.info(return_lines)
                    # returned_products = json.loads(return_lines)
                    # =====================================================================
                    # Crate or update order with order_line and auto sale order work flow
                    # =====================================================================
                    if already_imported:
                        if already_imported.state == 'draft':
                            already_imported.action_confirm()
                        if order_status == 'cancelled':
                            _logger.info("Cancelling already imported order with zid id:")
                            already_imported._action_cancel()
                        if order_status == 'ready':
                            already_imported.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                        if order_status == 'indelivery':
                            already_imported.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                            already_imported.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                        if order_status in ['delivered']:
                            already_imported.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                            already_imported.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                        
                        invoices = already_imported.invoice_ids or already_imported._create_invoices()
                        invoices.update({
                                    'order_status': order_status
                                })
                        invoices.filtered(lambda invoice: not invoice.date_config).update({
                                    'date_config': fields.Date.today(),
                                })
                        if order_status in ['indelivery', 'delivered']:
                            invoices.filtered(lambda invoice: invoice.state != 'posted').update({
                                    'date': fields.Date.today(),
                                    'invoice_date': fields.Date.today(),
                                    'invoice_date_due': fields.Date.today(),
                                    'delivery_date': fields.Date.today(),
                                })
                            invoices.filtered(lambda invoice: invoice.state != 'posted').action_post()
                        if order_status == 'reverse_in_progress':
                            self.env['stock.return.picking'].sudo().new({
                                'picking_id': already_imported.picking_ids[0].id,
                                'sale_order_id': already_imported.id,
                                'product_return_moves': [
                                    (0, 0, {
                                        'product_id': self.env['product.product'].search([('barcode', '=', line['sku'])]).id,
                                        'quantity': line['quantity'],
                                        'to_refund': True,
                                        
                                        }) for line in returned_products
                                ]
                            }).action_create_returns()
                        if order_status == 'reversed':
                            already_imported.picking_ids.button_validate()
                            
                        vals = {
                            'order_status': order_status or order.get('order_status')['name'],
                        }
                        already_imported.write(vals)
                        one_count += 1
                    else:
                        one_count += 1
                        new_sale_order = self.env['sale.order'].create(vals)
                        if self.is_rasma:
                            new_sale_order.is_rasma = True
                        if self.is_aromatic:
                            new_sale_order.is_aromatic = True
                        
                        price_tax = 0.0
                        for line in new_sale_order.order_line:
                            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
                            taxes = line.tax_id.compute_all(price, line.order_id.currency_id, line.product_uom_qty,
                                                            product=line.product_id,
                                                            partner=line.order_id.partner_shipping_id)
                            price_tax = sum(t.get('amount', 0.0) for t in taxes.get('taxes', []))
                            value = price_tax
                            decimals = 2
                            new_value = 0.0
                            value = float(value)

                            factor = 10 ** decimals
                            temp_value = value * factor
                            # Get the integer part and the decimal part separately
                            int_part = int(temp_value)
                            decimal_part = temp_value - int_part

                            # Check the third decimal place
                            third_decimal = int((decimal_part * 10) % 10)

                            # Apply the custom rounding rule
                            if third_decimal >= 5:
                                new_price_tax = (int_part + 1) / factor
                            else:
                                new_price_tax = int_part / factor
                            line.update({
                                'price_tax': new_price_tax,
                                'price_total': taxes['total_included'],
                                'price_subtotal':taxes['total_excluded'],
                            })
                        if order.get('order_status')['code'] not in ['cancelled','reversed']:
                            new_sale_order.action_confirm()
                            if order_status == 'ready':
                                new_sale_order.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                            if order_status in ['indelivery']:
                                new_sale_order.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                                new_sale_order.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                            if order_status in ['delivered']:
                                new_sale_order.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                                new_sale_order.picking_ids.filtered(lambda p: p.state not in ['done', 'cancel']).button_validate()
                            invoices = new_sale_order._create_invoices()
                            invoices.update({'date_config': fields.Date.today()})
                            if order_status in ['indelivery', 'delivered']:
                                invoices.update({
                                    'date': fields.Date.today(),
                                    'invoice_date': fields.Date.today(),
                                    'invoice_date_due': fields.Date.today(),
                                    'delivery_date': fields.Date.today(),
                                })
                                invoices.action_post()
                    if one_count > 0:
                        domain = [('sh_order_id', '=', import_values),
                                    ('queue_type', '=', 'sale_order')]
                        find_queue = self.env['sh.zid.queue'].search(domain)
                        if find_queue:
                            find_queue.write({
                                'sh_current_state': 'done'
                            })
        # ==================================================================
        # Manage log to display message to user
        # ==================================================================
        except Exception as e:
            self.env.cr.rollback()
            queue_error = str(e)
            queue.write({
                'sh_note': str(e),
                'sh_current_state' : 'error'
            })
            if self.manage_log_order:
                vals = {
                    "name": self.name,
                    "state": "error",
                    "base_config_id": self.id,
                    "field_type": "sale_order",
                    "error": e,
                    "datetime": datetime.now(),
                    "operation": "import"
                }
                self.env['sh.zid.base.log'].create(vals)
