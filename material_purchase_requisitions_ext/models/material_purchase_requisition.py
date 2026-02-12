from odoo import models, fields, api, _
from datetime import datetime, date
# from odoo.exceptions import Warning, UserError
from odoo.exceptions import UserError

class MaterialPurchaseRequisition(models.Model):
    _inherit = 'material.purchase.requisition'

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company or self.env.user.company_id,
        required=True,
        copy=True,
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee',
        default=lambda self: self.env['hr.employee'].search([('user_id', '=', self.env.uid), ('company_id', '=', self.env.company.id)], limit=1),
        required=True,
        copy=False,
    )

    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        required=True,
        copy=False,
    )
    
    state = fields.Selection([
        ('draft', 'New'),
        ('dept_confirm', 'Waiting Department Approval'),
        ('ir_approve', 'Waiting IR Approval'),
        ('approve', 'Approved'),
        ('stock', 'First Picking Created'),
        ('stock_final', 'Second Picking Ctrated'),
        ('receive', 'Received'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected')],
        default='draft',
        # tracking=True,
        tracking=True
    )
    delivery_picking_id = fields.Many2one(
        'stock.picking',
        string='Fisrt Internal Picking',
        readonly=True,
        copy=False,
    )
    second_delivery_picking_id = fields.Many2one(
        'stock.picking',
        string='Second Internal Picking',
        readonly=True,
        copy=False,
    )
    first_picking_type_id = fields.Many2one('stock.picking.type', string='Outgoing Picking Type')
    second_picking_type_id = fields.Many2one('stock.picking.type', string='Incoming Picking Type')
    is_manager = fields.Boolean(compute='compute_is_manager')
    is_second_manager = fields.Boolean(compute='compute_is_manager')
    exhibit_name = fields.Many2one('hr.employee', string='Exhibition Name')
    allowed_location_ids = fields.Many2many('stock.location', compute='get_allowed_locations', precompute=True)
    driver_id = fields.Many2one('res.partner', string='Driver', readonly=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Car', tracking=True)

    def default_get(self, fields):
        res = super().default_get(fields)
        if 'employee_id' in fields:
            employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid), ('company_id', '=', self.env.company.id)], limit=1)
            if employee:
                res.update({'department_id': employee.department_id.id})
        return res
    
    
    @api.depends_context('uid')
    @api.depends('employee_id')
    def compute_is_manager(self):
        for rec in self:
            if rec.employee_id and rec.employee_id.requisition_first_approver == self.env.user.employee_id:
                rec.is_manager = True
            else:
                rec.is_manager = False
            
            if rec.employee_id and rec.employee_id.requisition_second_approver == self.env.user.employee_id:
                rec.is_second_manager = True
            else:
                rec.is_second_manager = False
                    
    @api.depends_context('uid')
    @api.depends('employee_id')
    def get_allowed_locations(self):
        for rec in self:
            location_ids = self.env['stock.location'].search([('user_ids', 'in', self.env.user.id)])
            rec.allowed_location_ids = location_ids
    
            
    @api.onchange('location_id')
    def onchange_location_id(self):
        if self.location_id:
            transit_location_id = self.company_id.internal_transit_location_id
            first_picking_type_id = self.env['stock.picking.type'].search([('default_location_src_id', '=', self.location_id.id), ('default_location_dest_id', '=', transit_location_id.id), ('code', '=', 'internal')], limit=1)
            if not first_picking_type_id:
                raise UserError(_('No suitable outgoing picking type was found for the selected source location. Please configure one first.'))
            self.first_picking_type_id = first_picking_type_id
            
    @api.onchange('dest_location_id')
    def onchange_dest_location_id(self):
        if self.dest_location_id:
            transit_location_id = self.company_id.internal_transit_location_id
            second_picking_type_id = self.env['stock.picking.type'].search([('default_location_src_id', '=', transit_location_id.id), ('default_location_dest_id', '=', self.dest_location_id.id), ('code', '=', 'internal')], limit=1)
            if not second_picking_type_id:
                raise UserError(_('No suitable incoming picking type was found for the selected source location. Please configure one first.'))
            self.second_picking_type_id = second_picking_type_id
    
    @api.onchange('vehicle_id')
    def onchange_vehicle_id(self):
        self.driver_id = self.vehicle_id.driver_id
        
    @api.model
    def _prepare_pick_vals(self, line=False, stock_id=False):
        pick_vals = {
            'product_id' : line.product_id.id,
            'product_uom_qty' : line.qty,
            'product_uom' : line.uom.id,
            'location_id' : self.location_id.id,
            'location_dest_id' : stock_id.location_dest_id.id,
            'name' : line.product_id.name,
            'picking_type_id' : self.custom_picking_type_id.id,
            'picking_id' : stock_id.id,
            'custom_requisition_line_id' : line.id,
            'company_id' : line.requisition_id.company_id.id,
        }
        return pick_vals
            
    def request_stock(self):
        stock_obj = self.env['stock.picking']
        move_obj = self.env['stock.move']
        #internal_obj = self.env['stock.picking.type'].search([('code','=', 'internal')], limit=1)
        #internal_obj = self.env['stock.location'].search([('usage','=', 'internal')], limit=1)
        purchase_obj = self.env['purchase.order']
        purchase_line_obj = self.env['purchase.order.line']
#         if not internal_obj:
#             raise UserError(_('Please Specified Internal Picking Type.'))
        for rec in self:
            if not rec.requisition_line_ids:
#                raise UserError(_('Please create some requisition lines.'))
                raise UserError(_('Please create some requisition lines.'))
            if any(line.requisition_type =='internal' for line in rec.requisition_line_ids):
                if not rec.location_id.id:
#                        raise UserError(_('Select Source location under the picking details.'))
                    raise UserError(_('Select Source location under the picking details.'))
                if not rec.dest_location_id:
#                    raise UserError(_('Select Destination location under the picking details.'))
                    raise UserError(_('Select Destination location under the picking details.'))
#                 if not rec.employee_id.dest_location_id.id or not rec.employee_id.department_id.dest_location_id.id:
#                     raise UserError(_('Select Destination location under the picking details.'))
                picking_vals = {
                        # 'partner_id' : rec.employee_id.sudo().address_home_id.id,
                        'partner_id': rec.employee_id.sudo().user_partner_id.id,
                        #'min_date' : fields.Date.today(),
                        'location_id' : rec.first_picking_type_id.default_location_src_id.id,
                        'location_dest_id' : rec.first_picking_type_id.default_location_dest_id.id,
                        'picking_type_id' : rec.first_picking_type_id.id,#internal_obj.id,
                        'note' : rec.reason,
                        'custom_requisition_id' : rec.id,
                        'origin' : rec.name,
                        'company_id' : rec.company_id.id,
                        'outgoing_picking': True,
                        
                    }
                print(picking_vals)
                stock_id = stock_obj.sudo().create(picking_vals)
                delivery_vals = {
                        'delivery_picking_id' : stock_id.id,
                    }
                rec.write(delivery_vals)
                
            po_dict = {}
            for line in rec.requisition_line_ids:
                if line.requisition_type =='internal':
                    pick_vals = rec._prepare_pick_vals(line, stock_id)
                    move_id = move_obj.sudo().create(pick_vals)
                #else:
                if line.requisition_type == 'purchase': #10/12/2019
                    if not line.partner_id:
                        raise UserError(_('Please enter atleast one vendor on Requisition Lines for Requisition Action Purchase'))
#                        raise UserError(_('Please enter atleast one vendor on Requisition Lines for Requisition Action Purchase'))
                    for partner in line.partner_id:
                        if partner not in po_dict:
                            po_vals = {
                                'partner_id':partner.id,
                                'currency_id':rec.env.user.company_id.currency_id.id,
                                'date_order':fields.Date.today(),
#                                'company_id':rec.env.user.company_id.id,
                                'company_id':rec.company_id.id,
                                'custom_requisition_id':rec.id,
                                'origin': rec.name,
                            }
                            purchase_order = purchase_obj.create(po_vals)
                            po_dict.update({partner:purchase_order})
                            po_line_vals = rec.with_context(partner_id=partner)._prepare_po_line(line, purchase_order)
#                            {
#                                     'product_id': line.product_id.id,
#                                     'name':line.product_id.name,
#                                     'product_qty': line.qty,
#                                     'product_uom': line.uom.id,
#                                     'date_planned': fields.Date.today(),
#                                     'price_unit': line.product_id.lst_price,
#                                     'order_id': purchase_order.id,
#                                     'account_analytic_id': rec.analytic_account_id.id,
#                            }
                            purchase_line_obj.sudo().create(po_line_vals)
                        else:
                            purchase_order = po_dict.get(partner)
                            po_line_vals = rec.with_context(partner_id=partner)._prepare_po_line(line, purchase_order)
#                            po_line_vals =  {
#                                 'product_id': line.product_id.id,
#                                 'name':line.product_id.name,
#                                 'product_qty': line.qty,
#                                 'product_uom': line.uom.id,
#                                 'date_planned': fields.Date.today(),
#                                 'price_unit': line.product_id.lst_price,
#                                 'order_id': purchase_order.id,
#                                 'account_analytic_id': rec.analytic_account_id.id,
#                            }
                            purchase_line_obj.sudo().create(po_line_vals)
                stock_id.action_confirm()
                rec.state = 'stock'


class purhase_Requisitions_Lins_custom(models.Model):
    _inherit = 'material.purchase.requisition.line'

    requisition_type = fields.Selection(
        selection=[
            ('internal', 'Internal Picking'),
            ('purchase', 'Purchase Order'),
        ],
         default='internal',
     )
    available_qty = fields.Float(string='Avaialable Quantity', compute='get_available_qty')
    delivered_qty = fields.Float(string='First Delivered Quantity', compute='get_delivered_qty')
    second_delivered_qty = fields.Float(string='Second Delivered Quantity', compute='get_second_delivered_qty')
    
    
    @api.depends('product_id', 'requisition_id.location_id')
    def get_available_qty(self):
        for rec in self:
            quant = self.env['stock.quant'].search([('product_id', '=', rec.product_id.id), ('location_id', '=', rec.requisition_id.dest_location_id.id)], limit=1)
            if quant:
                rec.available_qty = quant.quantity
            else:
                rec.available_qty = 0
    
    @api.depends('requisition_id.delivery_picking_id.move_ids')
    def get_delivered_qty(self):
        for rec in self:
            rec.delivered_qty = sum(rec.requisition_id.delivery_picking_id.move_ids.filtered(lambda x: x.product_id == rec.product_id and x.state == 'done').mapped('quantity'))
            
    @api.depends('requisition_id.second_delivery_picking_id.move_ids')
    def get_second_delivered_qty(self):
        for rec in self:
            rec.second_delivered_qty = sum(rec.requisition_id.second_delivery_picking_id.move_ids.filtered(lambda x: x.product_id == rec.product_id and x.state == 'done').mapped('quantity'))
