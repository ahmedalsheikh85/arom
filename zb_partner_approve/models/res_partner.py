# -*- encoding: utf-8 -*-
##############################################################################
#
#    Copyright (c) 2024 ZestyBeanz Technologies
#    (http://wwww.zbeanztech.com)
#    contact@zbeanztech.com
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('first_approval', 'First Approval'),
        ('second_approval', 'Second Approval'),
        ('final_approval', 'Final Approval'),
        ('approved', 'Approved')
    ], string="Approval Status", default="draft", tracking=True)

    creator_id = fields.Many2one(
        'res.users',
        string="Created By",
        default=lambda self: self.env.user,
        readonly=True
    )


    @api.model
    def create(self, vals):
        vals['creator_id'] = self.env.user.id
        return super().create(vals)

    @api.model
    def _get_view(self, view_id=None, view_type='form', **options):
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == "form":
            for node in arch.xpath("//field"):
                node.set("readonly", "state == 'approved'")
        return arch, view
    
    def write(self, vals):
        if 'active' in vals and vals['active'] == True and not self.env.user.has_group('zb_partner_approve.group_verify_partner'):
            raise UserError('You are not allowed to unarchive this contact.')
        if 'active' in vals and vals['active'] == True and self.env.user.has_group('zb_partner_approve.group_verify_partner'):
            vals['state'] = 'approved'
            
        res = super().write(vals)
        
        return res

    def unlink(self):
        if any(rec.state == 'approved' for rec in self):
            raise UserError(_("You cannot delete an approved contact."))
        return super().unlink()

    # ---- Approval Actions ----
    def action_send_to_first_approval(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Contact must be in Draft to send for first approval."))
            rec.state = 'first_approval'
            rec._notify_group('zb_partner_approve.group_contact_first_approval', _("Contact requires first approval."))

    def action_first_approve(self):
        group = self.env.ref('zb_partner_approve.group_contact_first_approval')
        if not group or group not in self.env.user.groups_id:
            raise UserError(_("You are not allowed to perform first approval."))
        for rec in self:
            if rec.state != 'first_approval':
                raise UserError(_("Contact must be in First Approval state."))
            rec.state = 'second_approval'
            rec._notify_group('zb_partner_approve.group_contact_second_approval', _("Contact requires second approval."))

    def action_second_approve(self):
        group = self.env.ref('zb_partner_approve.group_contact_second_approval')
        if not group or group not in self.env.user.groups_id:
            raise UserError(_("You are not allowed to perform second approval."))
        for rec in self:
            if rec.state != 'second_approval':
                raise UserError(_("Contact must be in Second Approval state."))
            rec.state = 'final_approval'
            rec._notify_group('zb_partner_approve.group_verify_partner', _("Contact requires Final approval."))

    def action_final_approve(self):
        group = self.env.ref('zb_partner_approve.group_verify_partner')
        if not group or group not in self.env.user.groups_id:
            raise UserError(_("You are not allowed to perform final approval."))
        for rec in self:
            if rec.state != 'final_approval':
                raise UserError(_("Contact must be in Final Approval state."))
            rec.state = 'approved'
            rec.active = True  # unarchive
            rec._notify_user(rec.creator_id, _("Your contact has been approved."))
            
    def action_reset_to_draft(self):
        if not self.env.user.has_group('zb_partner_approve.group_reset_to_draft'):
            raise UserError(_("You are not allowed to reset this contact to draft."))
        for rec in self:
            if rec.state != 'approved':
                raise UserError(_("Contact must be in Approved state to reset to Draft."))
            rec.state = 'draft'
            rec.active = False

    # ---- Notifications ----
    def _notify_group(self, group_xml_id, message):
        # For later
        return
        group = self.env.ref(group_xml_id, raise_if_not_found=False)
        if not group:
            return
        model_id = self.env['ir.model']._get_id(self._name)
        activity_type = self.env.ref('mail.mail_activity_data_todo')

        # clear old activities for this document
        self.env['mail.activity'].search([
            ('res_model_id', '=', model_id),
            ('res_id', '=', self.id),
            ('activity_type_id', '=', activity_type.id),
        ]).unlink()
        for user in group.users:
            if not user.partner_id:
                continue
            self.env['mail.activity'].create({
                'res_model_id': self.env['ir.model']._get_id(self._name),
                'res_id': self.id,
                'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,  # or a custom activity type
                'user_id': user.id,
                'note': message,
            })

    def _notify_user(self, user, message):
        # For later
        return
        if not user or not user.partner_id:
            return
        model_id = self.env['ir.model']._get_id(self._name)
        activity_type = self.env.ref('mail.mail_activity_data_todo')

        # clear old activities for this document
        self.env['mail.activity'].search([
            ('res_model_id', '=', model_id),
            ('res_id', '=', self.id),
            ('activity_type_id', '=', activity_type.id),
        ]).unlink()
        self.env['mail.activity'].create({
            'res_model_id': self.env['ir.model']._get_id(self._name),
            'res_id': self.id,
            'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,  # or a custom activity type
            'user_id': user.id,
            'note': message,
        })

