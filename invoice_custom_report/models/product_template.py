# product_template.py
from odoo import models, fields

class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_kit_report = fields.Boolean(
        string="Treat as KIT in Custom Report",
        help="If enabled, this product will be treated as KIT in the custom invoice report."
    )
    
    product_type = fields.Selection([
        ('liquid', 'زيت/سائل'),
        ('unit', 'قطعة/جهاز'),
        ('other', 'أخرى')
    ], string='نوع المنتج', default='unit')
    
    conversion_factor = fields.Float(
        string='معامل التحويل للتر',
        default=1.0,
        help='1.0 للقطع، 0.1 لـ100ml، 0.5 لـ500ml، 1.0 لـ1000ml'
    )
    
    def get_product_name_with_variant(self, product_id):
        if product_id:
            variant = product_id.product_template_attribute_value_ids._get_combination_name()
            name = variant and "%s (%s)" % (product_id.name, variant) or product_id.name
            return name
        return ''