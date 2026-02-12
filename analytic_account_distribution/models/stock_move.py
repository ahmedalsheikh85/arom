from odoo import models


class StockMove(models.Model):
    _inherit = 'stock.move'
    
    def _generate_valuation_lines_data(self, partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description):
        res = super()._generate_valuation_lines_data(partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description)
        
        if self.sale_line_id and self.sale_line_id.analytic_account_id:
            res['credit_line_vals']['analytic_account_id'] = self.sale_line_id.analytic_account_id.id
            res['debit_line_vals']['analytic_account_id'] = self.sale_line_id.analytic_account_id.id
        return res