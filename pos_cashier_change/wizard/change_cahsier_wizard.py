from odoo import models, fields, api


class ChangeCashier(models.TransientModel):
    _name = 'cashier.change.wizard'
    _description = 'Casheir Change'
    
    order_id = fields.Many2one('pos.order', string='Order')
    old_cashier_id = fields.Many2one('hr.employee', string='Current Cashier')
    new_cashier_id = fields.Many2one('hr.employee', string='New Cashier')
    allowed_employee_ids = fields.Many2many('hr.employee')
    

    
    def action_change_cashier(self):
        self.order_id.update({'employee_id': self.new_cashier_id.id})