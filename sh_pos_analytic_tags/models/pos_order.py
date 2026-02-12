# Copyright (C) Softhealer Technologies.
# Part of Softhealer Technologies.

from odoo import api, fields, models, Command, _
from odoo.tools import float_repr, float_compare, formatLang, SQL
from odoo.exceptions import UserError

class PosOrderInherit (models.Model):
    _inherit = 'pos.order'

    sh_pos_order_analytic_account = fields.Many2one(
        'account.analytic.account', string="Analytic Account")
    hour = fields.Selection([
        ('00', '00'), ('01', '01'), ('02', '02'), ('03', '03'),
        ('04', '04'), ('05', '05'), ('06', '06'), ('07', '07'),
        ('08', '08'), ('09', '09'), ('10', '10'), ('11', '11'),
        ('12', '12'), ('13', '13'), ('14', '14'), ('15', '15'),
        ('16', '16'), ('17', '17'), ('18', '18'), ('19', '19'),
        ('20', '20'), ('21', '21'), ('22', '22'), ('23', '23')
    ], string='Hour', default='00')
    
    partner_country_id = fields.Many2one(
        'res.country',
        string='Country',
        readonly=True,
    )
    
    # uncomment this later if needed
    
    @api.model
    def create(self, vals):
        # check if the order is a refund order and check if the original order contains reward lines
        # if yes then make sure that all the lines in the refund order are the same as the original order
        print(vals)
        res = super().create(vals)
        for order in res:
            # assign an hour based on create date
            if order.partner_id:
                order.partner_country_id = order.partner_id.country_id.id
            if order.create_date:
                user_tz = self.env.user.tz or 'UTC'
                create_date = fields.Datetime.context_timestamp(order, order.create_date)
                order.hour = str(create_date.hour).zfill(2)
                
            has_reward = False
            if order.refunded_order_id and order.refunded_order_id.lines:
                for line in order.refunded_order_id.lines:
                    if line.reward_identifier_code:
                        has_reward = True
                        break
            if order.refunded_order_id and has_reward:
                # check if all the products in the refund order are the same as the original order and their quantities
                original_products = []
                refund_products = []
                for line in order.refunded_order_id.lines:
                    original_products.append((line.product_id.id, abs(line.qty)))
                for line in order.lines:
                    refund_products.append((line.product_id.id, abs(line.qty)))
                if set(original_products) != set(refund_products):
                    raise UserError("لا يمكنك استرداد طلب يحتوي على نقاط مكافأة وتغيير المنتجات في طلب الاسترداد. يجب أن تكون المنتجات في طلب الاسترداد مطابقة للطلب الأصلي.")
        return res
    
    

    @api.model
    def _order_fields(self, ui_order):
        res = super()._order_fields(ui_order)
        # pass analytic accuount data in pos order
        if res:
            if ui_order.get('sh_pos_order_analytic_account'):
                res.update({'sh_pos_order_analytic_account': ui_order.get(
                    'sh_pos_order_analytic_account')})
          
        return res

    def _payment_fields(self, order, ui_paymentline):
        # pass analyic account data  in payment lines.
        res = super()._payment_fields(order, ui_paymentline)
        res['sh_analytic_account'] = ui_paymentline.get('sh_analytic_account')
        return res
    
    def _prepare_invoice_lines(self):
        """ Prepare a list of orm commands containing the dictionaries to fill the
        'invoice_line_ids' field when creating an invoice.

        :return: A list of Command.create to fill 'invoice_line_ids' when calling account.move.create.
        """
        line_values_list = self._prepare_tax_base_line_values()
        invoice_lines = []
        for line_values in line_values_list:
            line = line_values['record']
            invoice_lines_values = self._get_invoice_lines_values(line_values, line)
            invoice_lines_values.update({
                'pos_order_line_id': line.id,
                'combo_parent_id': line.combo_parent_id.id,
                'combo_parent_product_id': line.combo_parent_id.product_id.id,
            })
            if line.product_id.type == 'combo':
                quantity = int(invoice_lines_values['quantity']) if invoice_lines_values['quantity'] == int(invoice_lines_values['quantity']) else invoice_lines_values['quantity']
                invoice_lines.append(Command.create({
                    'display_type': 'line_section',
                    'name': f'{line.product_id.name} x {quantity}',
                }))
                continue

            invoice_lines.append((0, None, invoice_lines_values))
            is_percentage = self.pricelist_id and any(
                self.pricelist_id.item_ids.filtered(
                    lambda rule: rule.compute_price == "percentage")
            )
            if is_percentage and float_compare(line.price_unit, line.product_id.lst_price, precision_rounding=self.currency_id.rounding) < 0:
                invoice_lines.append((0, None, {
                    'name': _('Price discount from %(original_price)s to %(discounted_price)s',
                              original_price=float_repr(line.product_id.lst_price, self.currency_id.decimal_places),
                              discounted_price=float_repr(line.price_unit, self.currency_id.decimal_places)),
                    'display_type': 'line_note',
                }))
            if line.customer_note:
                invoice_lines.append((0, None, {
                    'name': line.customer_note,
                    'display_type': 'line_note',
                }))

        if self.general_note:
            invoice_lines.append((0, None, {
                'name': self['general_note'],
                'display_type': 'line_note',
            }))
        lines = invoice_lines
        new_lines = []
        
        discount_line = next(
        (l for l in lines if isinstance(l[2], dict) and l[2].get("price_unit", 0) < 0),
        None
        )
        discount_value = abs(discount_line[2]["price_unit"]) if discount_line else 0

        total = sum(
            l[2]["price_unit"] * l[2].get("quantity", 0)
            for l in lines
            if isinstance(l[2], dict) and l[2].get("price_unit", 0) > 0 and "product_id" in l[2]
        )

        if total == 0 or discount_value == 0:
            return [l for l in lines if not (isinstance(l[2], dict) and l[2].get("price_unit", 0) < 0)]

        discount_rate = discount_value / total

        for l in lines:
            if isinstance(l[2], dict):
                if "display_type" in l[2]:
                    new_lines.append(l)
                elif l[2].get("price_unit", 0) > 0 and "product_id" in l[2]:
                    old_price = l[2]["price_unit"]
                    new_price = round(old_price * (1 - discount_rate), 6)
                    new_line = (l[0], l[1], {**l[2], "price_unit": new_price})
                    new_lines.append(new_line)
            else:
                new_lines.append(l)

        return new_lines


class PosOrderlineInherit(models.Model):
    _inherit = 'pos.order.line'

    sh_pos_order_analytic_account = fields.Many2one(
        'account.analytic.account',
         related='order_id.sh_pos_order_analytic_account', string="Analytic Account",readonly=False)


