from odoo import fields, models, api


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'
    
    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account', tracking=True)
    
    @api.onchange('analytic_account_id')
    def _onchange_analytic_account(self):
        if self.analytic_account_id:
            self.analytic_distribution = {self.analytic_account_id.id: 100}
        else:
            self.analytic_distribution = {}
            
    @api.onchange('analytic_distribution')
    def onchange_analytic_ditribution(self):
        if self.analytic_distribution:
            if len(self.analytic_distribution) == 1:
                analytic_id = list(self.analytic_distribution.keys())[0]
                if analytic_id.isdigit():
                    analytic_account_id = self.env['account.analytic.account'].browse(int(analytic_id))
                    self.analytic_account_id = analytic_account_id
                else:
                    self.analytic_account_id = False
            else:
                self.analytic_account_id = False
        else:
            self.analytic_account_id = False