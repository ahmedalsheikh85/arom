from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    allowed_company_ids = fields.Many2many(
        'res.company',
        string="Allowed Companies",
        help="حدد الشركات المسموح لها باستخدام هذا المنتج"
    )

    @api.constrains('company_id', 'allowed_company_ids')
    def _check_allowed_companies_required(self):
        for product in self:
            if not product.company_id and not product.allowed_company_ids:
                raise UserError(_(
                    "يجب تحديد الشركات المسموح بها عندما لا يتم تحديد شركة أساسية."
                ))