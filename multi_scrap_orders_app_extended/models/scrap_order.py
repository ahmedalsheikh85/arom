from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError
import logging


_logger = logging.getLogger(__name__)
class ScrapOrderInheritance(models.Model):
    _name = 'stock.scrap.orders'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'stock.scrap.orders'] 
    
    
    s_location_id = fields.Many2one('stock.location', string="Source Location", domain="[('usage','in',['internal'])]")
    allowed_location_ids = fields.Many2many('stock.location', compute='get_allowed_locations')
    state = fields.Selection(selection_add=[
        ('department_manager_approve', 'Department Manager Approve'),
        ('to_approve','Manager Approval'),
        ('done',),
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    department_manager_id = fields.Many2one('res.users', compute="_get_department_manager")
    company_id = fields.Many2one(
    'res.company',
    string='Company',
    index=True,
    default=lambda self: self.env.company
    )
    
    @api.depends('create_uid')
    def _get_department_manager(self):
        for rec in self:
            rec.department_manager_id = rec.create_uid.employee_id.parent_id.user_id.id
            
    @api.depends_context('uid')
    @api.depends('name')
    def get_allowed_locations(self):
        for rec in self:
            location_ids = self.env['stock.location'].search([('user_ids', 'in', self.env.user.id)])
            rec.allowed_location_ids = location_ids
    
    order_type = fields.Selection([('gift','Gift'),('scrap','Scrap')], string="Order Type")
    
    @api.onchange('s_location_id')
    def _onchange_s_location_id(self):
        for line in self.scrap_line_ids:
            line.location_id = self.s_location_id.id
    
    
    
    def sent_to_direct_manager(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'department_manager_approve'
            
    def direct_manager_approve(self):
        for rec in self:
            if rec.state == 'department_manager_approve':
                rec.state = 'to_approve'
            
    def reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'
            
    def action_validate(self):
        self = self.with_context(type=self.order_type)
        for rec in self:
            if self.env.user not in rec.s_location_id.responsible_user_ids:
                raise UserError(_("You are not allowed to do this"))
        return super(ScrapOrderInheritance,self).action_validate()
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                if vals.get('order_type','scrap') == 'scrap':
                    vals['name'] = self.env['ir.sequence'].next_by_code('multi.stock.scrap') or _('New')
                else:
                    vals['name'] = self.env['ir.sequence'].next_by_code('multi.stock.gift') or _('New')
        return super(ScrapOrderInheritance, self).create(vals_list)

    
class ScrapOrderLineInheritance(models.Model):
    _inherit = 'stock.scrap.orders.line'

            
            

    
    
    
