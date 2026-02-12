from odoo import models, fields, api
from odoo.exceptions import UserError

class StockPicking(models.Model):
    _inherit = 'stock.picking'
    
    outgoing_picking = fields.Boolean(string='Outgoing Picking for Requisition', default=False)
    eligible_for_approving = fields.Boolean(compute='compute_eligible_for_approving')
    allowed_location_ids = fields.Many2many('stock.location', compute='get_allowed_locations', precompute=True)
    
    @api.depends_context('uid')
    @api.depends('state', 'custom_requisition_id.employee_id.user_id', 'outgoing_picking')
    def compute_eligible_for_approving(self):
        for rec in self:
            rec.eligible_for_approving = False
            if not rec.custom_requisition_id:
                rec.eligible_for_approving = True
                continue
            if rec.outgoing_picking:
                
                if self.env.user == rec.custom_requisition_id.employee_id:
                    rec.eligible_for_approving = True
            else:
                if self.env.user.employee_id == rec.custom_requisition_id.employee_id:
                    rec.eligible_for_approving = True
                    
    @api.depends_context('uid')
    @api.depends('picking_type_id')
    def get_allowed_locations(self):
        for rec in self:
            location_ids = self.env['stock.location'].search([('user_ids', 'in', self.env.user.id)])
            rec.allowed_location_ids = location_ids
            
    def button_validate(self):
        res = super().button_validate()
        for rec in self:
            if rec.outgoing_picking and rec.custom_requisition_id:
                if not self.env.user in rec.custom_requisition_id.location_id.responsible_user_ids:
                    raise UserError('You are not allowed to validata this transfer.')
                requisition_id = rec.custom_requisition_id
                picking_vals = {
                            # 'partner_id' : rec.employee_id.sudo().address_home_id.id,
                            'partner_id': requisition_id.employee_id.sudo().user_partner_id.id,
                            #'min_date' : fields.Date.today(),
                            # 'location_id' : requisition_id.location_id.id,
                            # 'location_dest_id' : requisition_id.dest_location_id and requisition_id.dest_location_id.id or requisition_id.employee_id.dest_location_id.id or requisition_id.employee_id.department_id.dest_location_id.id,
                            'picking_type_id' : requisition_id.second_picking_type_id.id,#internal_obj.id,
                            'note' : requisition_id.reason,
                            'custom_requisition_id' : requisition_id.id,
                            'origin' : requisition_id.name,
                            'company_id' : requisition_id.company_id.id,
                            
                        }
                if requisition_id.delivery_picking_id.state == 'done':
                    picking_id = self.env['stock.picking'].sudo().create(picking_vals)
                    for line in rec.move_ids_without_package:
                        picking_line_vals = rec._prepare_pick_vals(line, picking_id)
                        self.env['stock.move'].sudo().create(picking_line_vals)
                    picking_id.sudo().action_confirm()
                    requisition_id.update({'second_delivery_picking_id': picking_id})
                    requisition_id.update({'state': 'stock_final'})
            if not rec.outgoing_picking and rec.custom_requisition_id:
                if not self.env.user in rec.custom_requisition_id.dest_location_id.responsible_user_ids:
                    raise UserError('You are not allowed to validata this transfer.')
                rec.custom_requisition_id.state = 'receive'
        return res
    
    def _prepare_pick_vals(self, line, stock_id):
        pick_vals = {
            'product_id' : line.product_id.id,
            'product_uom_qty' : line.quantity,
            'product_uom' : line.product_uom.id,
            'location_id' : stock_id.location_id.id,
            'location_dest_id' : stock_id.location_dest_id.id,
            'name' : line.product_id.name,
            'picking_type_id' : self.custom_requisition_id.second_picking_type_id.id,
            'picking_id' : stock_id.id,
            'custom_requisition_line_id' : line.custom_requisition_line_id.id,
            'company_id' : self.custom_requisition_id.company_id.id,
        }
        return pick_vals
            
    