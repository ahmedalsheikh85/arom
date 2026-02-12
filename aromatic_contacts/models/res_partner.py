from odoo import models, fields, api, _
from odoo.exceptions import UserError
import re

class ResPartner(models.Model):
    _inherit = 'res.partner'
    
    
    same_phone_partner_id = fields.Many2one('res.partner', string='Partner with same Phone', compute='_compute_same_phone_partner_id', store=False)
    is_scenting_customer = fields.Boolean()
    sale_representative_id = fields.Many2one(comodel_name='hr.employee', string='Sale Representative')
    service_representative_id = fields.Many2one(comodel_name='hr.employee', string='Service Representative')
    collect_representative_id = fields.Many2one(comodel_name='hr.employee', string='Collect Representative')
    is_pos_customer = fields.Boolean(default=False, string='Is POS Customer')
    is_gov = fields.Boolean(default=False, string='Is Government')
    cr_expiry_date = fields.Date(string='CR Expiry Date')
    # name = fields.Char(related='partner_id.name', string='Company Name', required=True, store=True, readonly=False, translate=True)    
    # display_name = fields.Char(compute='_compute_display_name', recursive=True, store=True, index=True, translate=True)
    
    @api.model
    def create(self, vals):
        action = False
        if 'state' in vals and 'is_pos_customer' in vals and vals['is_pos_customer']:
            vals.update({'state': 'approved'})
        if 'params' in self.env.context:
            action = self.env.context['params']['action']
        is_company = action and action == 'companies'
        if is_company:
            return super().create(vals)
        else:
            if 'company_type' in vals and vals['company_type'] == 'company' and not is_company and 'country_id' in vals:
                country_id = self.env['res.country'].browse(vals['country_id'])
                if country_id and country_id.code == 'SA' and (not vals['street'] or not vals['street2'] or not vals['state_id'] or not vals['city'] or not vals['zip'] or not vals['country_id']):
                    raise UserError('Address fields should all be filled')
        res = super().create(vals)
        return res

    def write(self, vals):
        action = False
        res = super().write(vals)
        if 'params' in self.env.context:
            action = self.env.context['params']['action']
        is_company = action and action == 'companies'
        for rec in self:
            
            
            if rec.company_type == 'company' and self.env.context.get('active_model') == 'res.partner' and rec.country_id.code == 'SA':
                if not rec.street or not rec.street2 or not rec.state_id or not rec.city or not rec.zip or not rec.country_id:
                    raise UserError('Address fields should all be filled')
        return res
    
    @api.depends('complete_name', 'email', 'vat', 'state_id', 'country_id', 'commercial_company_name')
    @api.depends_context('show_address', 'partner_show_db_id', 'address_inline', 'show_email', 'show_vat', 'lang')
    def _compute_display_name(self):
        for partner in self:
            name = partner.with_context(lang=self.env.lang)._get_complete_name()
            if partner._context.get('show_address'):
                name = name + "\n" + partner._display_address(without_company=True)
            name = re.sub(r'\s+\n', '\n', name)
            if partner._context.get('partner_show_db_id'):
                name = f"{name} ({partner.id})"
            if partner._context.get('address_inline'):
                splitted_names = name.split("\n")
                name = ", ".join([n for n in splitted_names if n.strip()])
            if partner._context.get('show_email') and partner.email:
                name = f"{name} <{partner.email}>"
            if partner._context.get('show_vat') and partner.vat:
                name = f"{name} ‒ {partner.vat}"
            if partner.ref:
                name = '[%s]'%partner.ref + ' ' + name
            partner.display_name = name.strip()

    @api.constrains('vat')



    def check_vat(self):
        for rec in self:
            if rec.vat and rec.country_id and rec.country_id.code == 'SA' and rec.company_type == 'company':
                if len(rec.vat) != 15:
                    raise UserError(_('VAT number should be 15 digits long.'))
                    
    @api.constrains('company_registry')
    def check_cr(self):
        for rec in self:
            if rec.company_registry and rec.country_id and rec.country_id.code == 'SA' and rec.company_type == 'company':
                if len(rec.company_registry) != 10:
                    raise UserError(_('CR Number should be 10 digits long.'))
                
    
    def default_get(self, fields):
        is_from_pos = self._is_context_from_pos()
        defaults = super().default_get(fields)
        defaults['company_id'] = self.env.company.id
        defaults['country_id'] = self.env.company.country_id.id
        defaults['phone'] = "+" + str(self.env.company.country_id.phone_code)
        if is_from_pos:
            defaults['is_pos_customer'] = True
            defaults['state'] = 'second_approval'
        return defaults
    
    @api.depends('phone', 'company_id', 'company_registry')
    def _compute_same_phone_partner_id(self):
        for partner in self:
            # use _origin to deal with onchange()
            partner_id = partner._origin.id
            #active_test = False because if a partner has been deactivated you still want to raise the error,
            #so that you can reactivate it instead of creating a new one, which would loose its history.
            Partner = self.with_context(active_test=False).sudo()
            domain = []
            if partner.company_id:
                domain += [('company_id', 'in', [False, partner.company_id.id])]
            if partner_id:
                domain += [('id', '!=', partner_id), '!', ('id', 'child_of', partner_id), ('employee_ids', '=', False)]
            # For VAT number being only one character, we will skip the check just like the regular check_vat
            should_check_phone = partner.phone and len(partner.phone) != 1
            partner.same_phone_partner_id = should_check_phone and not partner.parent_id and Partner.search(domain, limit=1).filtered(lambda contact: contact.phone and contact.phone.replace(' ', '') == partner.phone.replace(' ', ''))
            
    @api.onchange('country_id')
    def oncnahge_country_id_field(self):
        # if self.country_id and self.country_id != self.env.company.country_id and self.is_company:
        #     raise UserError(_('You cannot change the country of a customer when the customer type is "Company".'))
        if self.country_id:
            self.phone = '+' + str(self.country_id.phone_code)
        
    @api.onchange('is_company')
    def onchange_is_company(self):
        if self.is_company:
            self.country_id = self.company_id.country_id
            
    @api.constrains('phone')
    def check_phone(self):
        for rec in self:
            from_employee = self.env.context.get('from_employee', False)
            if from_employee:
                continue
            from_user = self.env.context.get('show_user_group_warning', False)
            if from_user:
                continue
            from_company = 'default_parent_id' in self.env.context or ('params' in self.env.context and 'action' in self.env.context.get('params') and self.env.context.get('params')['action'] == 'companies')
            if from_company:
                continue
            if rec.phone and not from_employee:
                self.env.cr.execute("""
                    SELECT id FROM res_partner 
                    WHERE id != %s AND REPLACE(phone, ' ', '') = %s
                    AND company_id in %s
                """, (rec.id, rec.phone.replace(' ', ''), tuple(self.env.context.get('allowed_company_ids'))))
                other_contacts = self.env.cr.fetchall()
                if other_contacts and not self.env.context.get('active_model') == 'res.users':
                    raise UserError(_('Phone numbers should be unique.'))
                if (len(rec.phone.replace(' ', '')) != 13 and rec.country_id and rec.country_id.code == 'SA') :
                    raise UserError(_('The phone number should be with the format: +%sXXXXXXXXX.'%str(rec.country_id.phone_code)))
                # if (len(rec.phone.replace(' ', '')) != 12 and rec.country_id and rec.country_id.code in ['QA', 'KW']) or not rec.phone.startswith('+' + str(rec.country_id.phone_code)):
                #     raise UserError(_('The phone number should be with the format: +%sXXXXXXXX.'%str(rec.country_id.phone_code)))

    
                
    def _is_context_from_pos(self, ctx=None):
        ctx = ctx or self.env.context
        pos_keys = {'lang', 'tz', 'uid', 'allowed_company_ids'}
        return set(ctx.keys()) <= pos_keys

class CountryState(models.Model):
    _inherit = 'res.country.state'

    name = fields.Char(string='State Name', required=True, translate=True,
               help='Administrative divisions of a country. E.g. Fed. State, Departement, Canton')

                
            
