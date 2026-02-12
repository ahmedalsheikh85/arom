from odoo import models, fields, _
from odoo.exceptions import UserError

class PosOrder(models.Model):
    _inherit = 'pos.order'
    
    employee_id = fields.Many2one('hr.employee', tracking=True)
    
    def action_change_cashier(self):
        if self.session_id.state == 'closed':
            raise UserError(_('You cannot change the cashier because the session has been closed.'))
        
        employee_ids = self.env['hr.employee']
        employee_ids |= self.session_id.config_id.basic_employee_ids
        employee_ids |= self.session_id.config_id.advanced_employee_ids
        return {
            'name': _('Change Cashier'),
            'type': 'ir.actions.act_window',
            'res_model': 'cashier.change.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_order_id': self.id,
                'default_old_cashier_id': self.employee_id.id,
                'default_allowed_employee_ids': [(6, 0, employee_ids.ids)]
            }
        }