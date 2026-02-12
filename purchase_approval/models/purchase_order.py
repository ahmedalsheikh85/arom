# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class HrDepartment(models.Model):
    _inherit = 'hr.department'
    
    procurement_types = fields.Selection([('not_procurement','Other Department type'),('employee_expense','Employee Expense')], "PO Expense")


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    dim_approved = fields.Boolean('Direct Manager Approved',compute='_get_dim_approve', store=True)
    dep_approved = fields.Boolean('Department Manager Approved',compute='_get_approve', store=True)
    current_emp_id = fields.Many2one('hr.employee', string="Current Employee",readonly=True,default=lambda self: self.env.user.employee_id.id)
    department_id = fields.Many2one('hr.department', string="Department",readonly=True,default=lambda self: self.env.user.employee_id.department_id.id)
    
    ########## Coach from Employee profile
    department_coach_id = fields.Many2one('res.users', string="Direct Manager", related='current_emp_id.coach_id.user_id')
    ######### From department form
    department_manager_id = fields.Many2one('res.users', string="Department Manager", related='department_id.manager_id.user_id')
    
    state = fields.Selection(selection_add=[
        #########Direct Manager State
        ('direct_manager_approve', 'Direct Manager Approve'),
        #########Department manager state
        ('department_manager_approve', 'Department Manager Approve'),
        ('sent',),
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """ If you want to create PO With user have no manager or department manager """
        for vals in vals_list:
            current_user_id = self.env.user
            current_departmnet_id = current_user_id.department_id
            if current_departmnet_id.procurement_types == 'not_procurement':
                vals['name'] = self.env['ir.sequence'].next_by_code('other.purchase.order')
            elif current_departmnet_id.procurement_types == 'employee_expense':
                vals['name'] = self.env['ir.sequence'].next_by_code('other.purchase.order.employee')
            if not  self.env.user.employee_id.department_id.manager_id and not  self.env.user.employee_id.department_id.manager_id.user_id:
                raise ValidationError(_('Maybe department does not linked to manager or maybe department manager does not linked to user; Please add Department Manager of this Employee or check if the department manager linked to user'))
            elif not self.env.user.employee_id.coach_id and not self.env.user.employee_id.coach_id.user_id:
                raise ValidationError(_('Maybe Employee does not linked to Coach or maybe employee coach does not linked to user; Please add Coach of this Employee or check if the Coach of employeelinked to user'))
        return super(PurchaseOrder, self).create(vals_list)

########################################################################################
# 1- draft state: submit to direct manager approve => convert to state of direct_manager_approve
# 2- direct_manager_approve state: direct_manager_approval button=> add coach and return true then covert dim_approve field to true
# 3- direct_manager_approve state: if dm_approve == True (action_dm_submit button)=> will convert state to department_manager_approve
# 4- direct_manager_approve state: action_submit button=> convert state to department_manager_approve
# 5- department_manager_approve state: manager_approval button => add department manager then return true
# 6- department_manager_approve state: _get_approve button => convert dep_Approve to true
# 7- 

###################################################################################
#################Direct manager Approval###########################################
###################################################################################
    def action_dm_submit(self):
        self.state = 'direct_manager_approve'
        # else:
        #     raise ValidationError(_('You can not submit order has already been approved by direct manager or department manager, to direct manager'))

    def direct_manager_approval(self):
        for rec in self:
            ###########
            rec.department_coach_id = rec.env.user.id
            rec.action_submit()
            return True
    @api.depends('department_coach_id')
    def _get_dim_approve(self):
        for rec in self:
            rec.dim_approved = False
            if rec.department_coach_id.id == self.env.user.id:
                rec.dim_approved = True
                
                

###################################################################################
#################Department manager Approval###########################################
###################################################################################
        
    def manager_approval(self):
        for rec in self:
            rec.department_manager_id = rec.env.user.id
            rec.action_confirm()
                
            return True

    @api.depends('department_manager_id')
    def _get_approve(self):
        for rec in self:
            rec.dep_approved = False
            if rec.department_manager_id.id == self.env.user.id:
                rec.dep_approved = True

    def action_submit(self):
        self.state = 'department_manager_approve'
       
    def action_confirm_mg(self):
        for rec in self:
            rec.button_confirm()

    def action_confirm(self):
        for rec in self:
            if rec.dep_approved == False:
                raise ValidationError(_("You do not have the authority to approve this document"))
            else:
             rec.button_confirm()

    #Reach here
    
    def button_confirm(self):
        for order in self:
            if order.state not in ['draft', 'sent','direct_manager_approve','department_manager_approve']:
                continue
            order._add_supplier_to_product()
            # Deal with double validation process
            if order._approval_allowed():
                order.button_approve()
            else:
                order.write({'state': 'to approve'})
            if order.partner_id not in order.message_partner_ids:
                order.message_subscribe([order.partner_id.id])
        return True
class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    current_emp_id = fields.Many2one('hr.employee', string="Current Employee",readonly=True,default=lambda self: self.env.user.employee_id.id)
    department_id = fields.Many2one('hr.department', string="Department",readonly=True,default=lambda self: self.env.user.employee_id.department_id.id)
    department_coach_id = fields.Many2one('res.users', string="Direct Manager", related='current_emp_id.coach_id.user_id')
    department_manager_id = fields.Many2one('res.users', string="Department Manager", related='department_id.manager_id.user_id')
    