# product_product.py
from odoo import models, fields, api

class ProductProduct(models.Model):
    _inherit = "product.product"
    
    conversion_factor = fields.Float(
        string='معامل التحويل للتر',
        default=1.0,
        help='1.0 للقطع، 0.1 لـ100ml، 0.5 لـ500ml، 1.0 لـ1000ml'
    )
    
    product_type = fields.Selection([
        ('liquid', 'زيت/سائل'),
        ('unit', 'قطعة/جهاز'),
        ('other', 'أخرى')
    ], string='نوع المنتج', default='unit',
    help='يحدد كيفية حساب الكميات في التقارير الموحدة')
    
    @api.model
    def create(self, vals):
        """تعيين معامل التحويل تلقائياً عند إنشاء منتج جديد"""
        record = super(ProductProduct, self).create(vals)
        record._auto_set_conversion_factor()
        return record
    
    @api.model
    def _auto_set_conversion_factor(self):
        """تعيين معامل التحويل تلقائياً من اسم المنتج"""
        for product in self:
            name = product.name or ''
            display_name = product.display_name or ''
            
            # البحث في الاسم وعرض الاسم
            full_name = f"{name} {display_name}"
            
            if '1000' in full_name or '1لتر' in full_name or '1 لتر' in full_name:
                product.conversion_factor = 1.0
                product.product_type = 'liquid'
            elif '500' in full_name or '500مل' in full_name or '500 مل' in full_name:
                product.conversion_factor = 0.5
                product.product_type = 'liquid'
            elif '100' in full_name or '100مل' in full_name or '100 مل' in full_name:
                product.conversion_factor = 0.1
                product.product_type = 'liquid'
            else:
                # إذا كان جهاز أو منتج عادي
                product.conversion_factor = 1.0
                product.product_type = 'unit'