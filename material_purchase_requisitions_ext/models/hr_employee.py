from odoo import models, fields, api

class HrEmployee(models.Model):
    _inherit = 'hr.employee'
    
    requisition_first_approver = fields.Many2one('hr.employee', string='First Requisition Approver')
    requisition_second_approver = fields.Many2one('hr.employee', string='Second Requisition Approver')
    
    
class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'
    
    requisition_first_approver = fields.Many2one('hr.employee', string='First Requisition Approver')
    requisition_second_approver = fields.Many2one('hr.employee', string='Second Requisition Approver')
    
