# Part of Odoo. See LICENSE file for full copyright and licensing details.
import heapq
import logging
from collections import namedtuple

from ast import literal_eval
from collections import defaultdict
from markupsafe import escape
from psycopg2 import Error

from odoo import _, api, fields, models, SUPERUSER_ID
from odoo.exceptions import UserError, ValidationError
from odoo.osv import expression
from odoo.tools import SQL, check_barcode_encoding, format_list, groupby
from odoo.tools.float_utils import float_compare, float_is_zero

import datetime
import calendar
import time

class StockLocation(models.Model):
    _inherit = 'stock.location'    
    
    user_id = fields.Many2one('res.users', "Counted User")

class StockRequestCountInherit(models.TransientModel):
    _inherit = 'stock.request.count'
    
    def _get_default_accounting_date(self):
        today = datetime.datetime.today()
        return datetime.datetime(today.year,today.month,1) + datetime.timedelta(days=calendar.monthrange(today.year,today.month)[1] - 1)
        
    accounting_date = fields.Date('Accounting Date', default=lambda self: self._get_default_accounting_date())

class StockQuant(models.Model):
    _inherit = 'stock.quant'
    
    user_approved = fields.Boolean("User Approved", default=False,readonly=True)
    direct_manager_approved = fields.Boolean("Manager Approved", default=False,readonly=True)
    direct_manager_user_id = fields.Many2one('res.users',string="Direct Manager", compute="_get_direct_manager")
    state = fields.Selection([('draft','Draft'),
                              ('user_approval','User Approval'),('direct_manager_approval','Direct Manager Approval'),
                              ('to_applied','To be Posted'),
                              ('applied','Posted')], 
                             string="Status",
                             readonly=True, 
                             copy=False, 
                             index=True,
                             tracking=3,
                             default='draft')
    force_date = fields.Datetime("Force Date")
    counted_qty_1 = fields.Float(string='Counted Qty')
    differece_qty_1 = fields.Float(string='Difference Qty', compute='_compute_difference_qty_1', store=True)
    inventory_quantity_set2 = fields.Boolean("Inventory Quantity Set 2", default=False)
    can_edit_inventory = fields.Boolean("Can Edit Inventory")
    
    @api.depends('location_id')
    def _can_edit_inventory(self):
        for rec in self:
            if self.env.user.has_group('base.group_system'):
                rec.can_edit_inventory = True
            elif self.env.user.has_group('stock.group_stock_user'):
                if self.location_id.user_id == self.env.user or self.location_id.user_id.employee_id.coach_id.user_id == self.env.user:
                    rec.can_edit_inventory = True
                else:
                    rec.can_edit_inventory = False
            else:
                rec.can_edit_inventory = False
    
    def write(self, vals):
        res = super(StockQuant, self).write(vals)
        for rec in self:
            # if 'inventory_quantity' in vals:
            #     rec.state = 'to_applied'
            if 'counted_qty_1' in vals:
                rec.inventory_quantity_set2 = True
        return res
    
    @api.depends('counted_qty_1','quantity')
    def _compute_difference_qty_1(self):
        for rec in self:
            rec.differece_qty_1 = rec.counted_qty_1 - rec.quantity

    @api.onchange("location_id")
    def onchange_location_id(self):
        self.user_id = self.location_id.user_id.id
        
    
    @api.depends('user_id')
    def _get_direct_manager(self):
        for rec in self:
            rec.direct_manager_user_id = rec.user_id.employee_id.coach_id.user_id.id
    
    def action_user_confirm(self):
        for rec in self:
            # time.sleep(3)
            # print("Processing Record ID: ", rec.id)
            # continue
            if rec.inventory_quantity_set2:
                rec.user_approved = True
                rec.state = "direct_manager_approval"
            else:
                raise UserError('Some records are not counted, Please Counted it first')
            
    def action_direct_manager_confirm(self):
        for rec in self:
            # time.sleep(3)
            # continue
            current_user_id = rec.user_id
            current_employee_id = current_user_id.employee_id
            current_coach_id = current_employee_id.coach_id
            coach_related_user_id = current_coach_id.user_id
            if coach_related_user_id:
                if not rec.direct_manager_approved and rec.user_approved:
                    rec.direct_manager_approved = True
                    rec.state = "to_applied"
                    rec.write({'inventory_quantity': rec.counted_qty_1, 'inventory_quantity_set': True})
                else:
                    raise UserError(_("Some records have not yet been approved by user"))
            else:
                raise UserError(_("You are not a direct manager of resposible user"))
    
    def _domain_location_id(self):
        if self.env.user.has_group('stock.group_stock_user'):
            return "[('usage', 'in', ['internal', 'transit'])] if context.get('inventory_mode') else []"
        return "[]"
    
    @api.model
    def action_view_inventory_custom(self):
        """ Similar to _get_quants_action except specific for inventory adjustments (i.e. inventory counts). """
        self = self._set_view_context()
        if not self.env['ir.config_parameter'].sudo().get_param('stock.skip_quant_tasks'):
            self._quant_tasks()

        ctx = dict(self.env.context or {})
        ctx['no_at_date'] = True
        ctx['stock_counting'] = True
        ctx['default_location_id'] = self.env['stock.location'].search([('user_id','=',self.env.uid)],limit=1).id
        if self.env.user.has_group('custom_stock_adjustment.show_room_manager_group') and not self.env.user.has_group('stock.group_stock_manager'):
            ctx['search_default_direct_manager_approval'] = True
        view_id = self.env.ref('custom_stock_adjustment.custom_view_stock_quant_tree_inventory_editable').id
        domain = ['|', '|','&', ('location_id.adjustment_user_ids', 'in', self.env.uid), ('location_id.usage', 'in', ['internal', 'transit']),('location_id.user_id','=',self.env.uid),('location_id.user_id.employee_id.coach_id.user_id','=',self.env.uid)]

        if self.env.user.has_group('base.group_system'):
            domain = [('location_id.usage', 'in', ['internal', 'transit'])]
        action = {
            'name': _('Inventory Counting'),
            'view_mode': 'list',
            'res_model': 'stock.quant',
            'type': 'ir.actions.act_window',
            'context': ctx,
            'domain': domain,
            'views': [(view_id, 'list')],
            'help': """
                <p class="o_view_nocontent_smiling_face">
                    {}
                </p>
                <p>
                    {} <span class="fa fa-cog"/>
                </p>
                """.format(escape(_('Your stock is currently empty')),
                           escape(_('Press the "New" button to define the quantity for a product in your stock or import quantities from a spreadsheet via the Actions menu'))),
        }
        return action
    
    def backdated_stock_quantity(self):
        move_line_ids = self.env['stock.move.line'].search([('quant_id','=',6)])
        for line in move_line_ids:
            line.write({'date': self.force_date if self.force_date else fields.Datetime.now()})
            # line.move_id.write({date: self.force_date if self.force_date else fields.Datetime.now()})
    
    def action_apply_inventory(self):
        res = super(StockQuant, self).action_apply_inventory()
        for rec in self:
            rec.write({'state': 'applied','inventory_date': rec.force_date if rec.force_date else fields.Datetime.now(), 'counted_qty_1': 0.0, 'differece_qty_1': 0.0})
            self.env.cr.commit()
            rec.write({'inventory_quantity_set2': False})
            # rec.backdated_stock_quantity()
        return res
    
    def action_clear_inventory_quantity2(self):
        # res = super(StockQuant, self).action_clear_inventory_quantity()
        for rec in self:
            rec.write({'state':'draft','user_approved':False,'direct_manager_approved':False,'user_id':rec.location_id.user_id.id})
        # return res
    
    @api.model
    def _get_inventory_fields_write(self):
        """ Returns a list of fields user can edit when he want to edit a quant in `inventory_mode`.
        """
        fields = ['inventory_quantity', 'inventory_quantity_auto_apply', 'inventory_diff_quantity',
                  'inventory_date', 'user_id', 'inventory_quantity_set', 'is_outdated', 'lot_id',
                  'location_id', 'package_id','state','user_approved','direct_manager_approved','direct_manager_user_id','force_date', 'counted_qty_1']
        return fields

 