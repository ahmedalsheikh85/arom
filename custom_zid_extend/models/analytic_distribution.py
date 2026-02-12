from odoo import models, fields, api
class AnalyticDistribution(models.Model):
    _inherit = 'account.analytic.distribution.model'
    
    zid_config_id = fields.Many2one("zid.config", string="Zid Configuration")
    @api.model
    def _get_default_search_domain_vals(self):
        res = super(AnalyticDistribution, self)._get_default_search_domain_vals()
        res['zid_config_id'] = False
        return res
    
    def _create_domain(self, fname, value):
        if fname != 'zid_config_id':
            if fname == 'partner_category_id':
                value += [False]
                return [(fname, 'in', value)]
            else:
                return [(fname, 'in', [value, False])]
        else:
            return [(fname, 'in', [value, False])]
    
class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"
    
    fixed_discount_amount = fields.Float("Fixed Disc.")
    
    @api.depends('order_id.partner_id', 'product_id','order_id.zid_id')
    def _compute_analytic_distribution(self):
        for line in self:
            if not line.display_type:
                distribution = line.env['account.analytic.distribution.model']._get_distribution({
                    "product_id": line.product_id.id,
                    "product_categ_id": line.product_id.categ_id.id,
                    "partner_id": line.order_id.partner_id.id,
                    "partner_category_id": line.order_id.partner_id.category_id.ids,
                    "company_id": line.company_id.id,
                    "zid_config_id":line.order_id.zid_config_id.id,
                })
                line.analytic_distribution = distribution or line.analytic_distribution
                