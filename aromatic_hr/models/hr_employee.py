from odoo import models, fields, api
from odoo.exceptions import ValidationError

class HrEmployee(models.Model):
    _name = 'hr.employee'
    _inherit = 'hr.employee'
    _rec_names_search = ['name', 'employee_number']

    # Add your custom fields and methods here
    employee_number = fields.Char(string='Employee Number', required=True)


    @api.constrains('employee_number')
    def _check_employee_number(self):
        for record in self:
            if record.employee_number:
                # Check if employee_number already exists using sql
                query = "SELECT COUNT(*) FROM hr_employee WHERE employee_number = %s AND id != %s"
                self.env.cr.execute(query, (record.employee_number, record.id))
                count = self.env.cr.fetchone()[0]
                if count > 0:
                    raise ValidationError("Employee Number must be unique.")

    @api.constrains('pin')
    def _check_pin(self):
        for record in self:
            if record.pin:
                # Check if pin already exists using sql
                query = "SELECT COUNT(*) FROM hr_employee WHERE pin = %s AND id != %s"
                self.env.cr.execute(query, (record.pin, record.id))
                count = self.env.cr.fetchone()[0]
                if count > 0:
                    raise ValidationError("PIN must be unique.")
                
class HrEmployeePublic(models.Model):
    _name = 'hr.employee.public'
    _inherit = 'hr.employee.public'
    _rec_names_search = ['name', 'employee_number']

    employee_number = fields.Char(string='Employee Number', required=True)
    
    @api.constrains('employee_number')
    def _check_employee_number(self):
        for record in self:
            if record.employee_number:
                # Check if employee_number already exists using sql
                query = "SELECT COUNT(*) FROM hr_employee WHERE employee_number = %s AND id != %s"
                self.env.cr.execute(query, (record.employee_number, record.id))
                count = self.env.cr.fetchone()[0]
                if count > 0:
                    raise ValidationError("Employee Number must be unique.")