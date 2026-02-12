from odoo import models


class StockMove(models.Model):
    _inherit = 'account.move'
    
    def create(self, vals):
        order_type = self.env.context.get('type', False)
        
        res = super().create(vals)
        for move in res:
            analytic_account_id = False
            if not move.stock_move_id:
                continue
            if order_type == 'scrap':
                analytic_account_id = move.stock_move_id.location_id.analytic_account_id
            elif order_type == 'gift':
                analytic_account_id = move.stock_move_id.location_dest_id.analytic_account_id
            else:
                if move.stock_move_id.location_id.usage == 'inventory' or move.stock_move_id.location_dest_id.usage == 'inventory':
                    analytic_account_id = False
                    if move.stock_move_id.location_id.usage != 'inventory':
                        analytic_account_id = move.stock_move_id.location_id.analytic_account_id
                    elif move.stock_move_id.location_dest_id.usage != 'inventory':
                        analytic_account_id = move.stock_move_id.location_dest_id.analytic_account_id
            if analytic_account_id:
                for line in move.line_ids:
                    line.update({'analytic_distribution': {str(analytic_account_id.id): 100}, 'analytic_account_id': analytic_account_id.id})
        return res
                    