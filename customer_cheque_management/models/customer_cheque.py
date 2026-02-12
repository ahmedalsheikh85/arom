from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)

class CustomerCheque(models.Model):
    _name = 'customer.cheque'
    _description = 'Collection Management'
    _order = 'create_date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Receipt Number', tracking=True, default=_('New'))
    ref = fields.Char(string='Reference', tracking=True, copy=False)
    payment_type = fields.Selection([
        ('cheque', 'Cheque'),
        ('transfer', 'Bank Transfer'),
        ('cash', 'Cash'),
        ('network', 'Network')
    ], string='Payment Type', default='cheque', required=True, tracking=True, copy=True)
    payment_reason = fields.Selection([
        ('contract_initiation', 'Contract Initiation'),
        ('monthly_refill', 'Monthly Refill'),
        ('contract_addendum', 'Contract Addendum'),
        ('direct_sale', 'Direct Sale')
    ], string='Payment Reason', default='contract_initiation', required=True, tracking=True, copy=True)

    partner_id = fields.Many2one('res.partner', string='Customer', required=True, domain=[('customer_rank', '>', 0)], tracking=True)
    sale_representative_id = fields.Many2one('hr.employee', related='partner_id.sale_representative_id', store=True)
    service_representative_id = fields.Many2one('hr.employee', related='partner_id.service_representative_id', store=True)
    collect_representative_id = fields.Many2one('hr.employee', related='partner_id.collect_representative_id', store=True)
    
    bank_id = fields.Many2one('res.bank', string='Customer Bank', tracking=True, copy=False)
    journal_id = fields.Many2one('account.journal', string='Journal', tracking=True, copy=False)
    cheque_date = fields.Date(string='Document Date', tracking=True, copy=False)
    amount = fields.Monetary(string='Amount', currency_field='currency_id', tracking=True, copy=False)
    number_to_words = fields.Char(string="Amount in Words", compute='_compute_amount_in_words')
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id, copy=False)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string='Company', required=True)

    collector_id = fields.Many2one('res.users', string='Collector')
    auditor_id = fields.Many2one('res.users', string='Auditor')
    accountant_id = fields.Many2one('res.users', string='Accountant')

    
    
    state = fields.Selection([
    ('received', 'Received'),
    ('deposited', 'Deposited'),
    ('audited', 'Audited'),
    ('collected', 'Collected'),
    ('rejected', 'Rejected'),
    ('bounced', 'Bounced')
        ], default='received', string='Status', tracking=True)


    first_move_id = fields.Many2one('account.move', string='First Journal Entry', readonly=True, copy=False)
    second_move_id = fields.Many2one('account.move', string='Final Journal Entry', readonly=True, copy=False)
    notes = fields.Text(string='Notes', copy=False)

    # Tracking Dates
    deposit_date = fields.Date(string='Deposit Date', readonly=True, copy=False)
    collect_date = fields.Date(string='Collection Date', readonly=True, copy=False)
    bounce_date = fields.Date(string='Bounce Date', readonly=True, copy=False)
    audit_date = fields.Date(string='Audit Date', readonly=True, copy=False)
    reject_date = fields.Date(string='Rejection Date', readonly=True, copy=False)

   

    @api.depends('amount')
    def _compute_amount_in_words(self):
        from . import money_to_text_ar

        for r in self:
            r.number_to_words = money_to_text_ar.amount_to_text_arabic(r.amount, r.currency_id.name)
            
    @api.onchange('payment_type')
    def _onchange_payment_type(self):
        if self.payment_type == 'cash':
            self.bank_id = False
            
                
    def create(self, vals):
        res = super().create(vals)
        for receipt in res:
            name = self._generate_receipt_number()
            receipt.update({'name': name})
            
        return res
    
    def unlink(self):
        for rec in self:
            if rec.state != 'received':
                raise UserError(_('Only receipts in "Received" state can be deleted.'))
        return super().unlink()
    
    def get_date(self): 
        return fields.Date.today()
    
    def get_type(self):
        type_dict = {
            'cheque': 'شيك',
            'transfer': 'تحويل بنكي',
            'cash': 'نقدي',
            'network': 'شبكة'
        }
        return type_dict.get(self.payment_type, '')
    
    def get_payment_reason(self):
        reason_dict = {
            'contract_initiation': 'بدء عقد',
            'monthly_refill': 'تعبئة شهرية',
            'contract_addendum': 'ملحق عقد',
            'direct_sale': 'بيع مباشر'
        }
        return reason_dict.get(self.payment_reason, '')

    def action_deposit(self):
        for rec in self:
            if rec.state != 'received':
                raise UserError(_('Only receipts in "Received" state can be changed to "Deposited".'))

        
            
            
            rec.write({
                'state': 'deposited',
                'deposit_date': fields.Date.context_today(rec),
                'collector_id': self.env.user.id,
            })

            # إنشاء نشاط متابعة
            summary = _('إيداع: %s %s') % (rec.payment_type, rec.name)
            model = self.env['ir.model'].search([('model', '=', self._name)], limit=1)
            if model:
                self.env['mail.activity'].create({
                    'res_model_id': model.id,
                    'res_id': rec.id,
                    'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    'summary': summary,
                    'note': _('تم إيداع %s. المتابعة على تاريخ التحصيل: %s') % (rec.payment_type, rec.cheque_date),
                    'date_deadline': rec.cheque_date,
                    'user_id': rec._get_responsible_user().id,
                })

            # إشعار المستخدم
            rec.message_post(
                body=_("تم إيداع %s بنجاح وإنشاء القيد المحاسبي.") % rec.payment_type,
                subject=_("تم الإيداع - %s") % rec.name
            )
        return True


    def _create_cash_entry(self):
        journal = self.journal_id
        
        if not journal:
            raise UserError(_("You must specify a journal."))

        if not journal.default_account_id:
            raise UserError(_("The specified journal (%s) does not have a default account.") % (journal.name or ''))

        receivable = self.partner_id.property_account_receivable_id
        if not receivable:
            raise UserError(_("The customer %s does not have a defined receivable account.") % self.partner_id.name)

        move_vals = {
            'move_type': 'entry',
            'partner_id': self.partner_id.id,
            'journal_id': journal.id,
            'date': self.cheque_date,
            'ref': _('إيداع نقدي - %s') % self.name,
            'line_ids': [
                (0, 0, {
                    'account_id': receivable.id,
                    'partner_id': self.partner_id.id,
                    'debit': self.amount,
                    'credit': 0,
                    'name': _('إيداع نقدي - %s') % self.name,
                }),
                (0, 0, {
                    'account_id': journal.default_account_id.id,
                    'partner_id': self.partner_id.id,
                    'debit': 0,
                    'credit': self.amount,
                    'name': _('إيداع نقدي - %s') % self.name,
                }),
            ],
        }

        move = self.env['account.move'].create(move_vals)
        move.action_post()
        return move

    def _create_cheque_transfer_entry(self):
        journal = self.journal_id
        
        if not journal:
            raise UserError(_("You must specify a journal."))

        if not journal.default_account_id:
            raise UserError(_("The specified journal (%s) does not have a default account.") % (journal.name or ''))

        receivable = self.partner_id.property_account_receivable_id
        if not receivable:
            raise UserError(_("The customer %s does not have a defined receivable account.") % self.partner_id.name)

        move_vals = {
            'move_type': 'entry',
            'partner_id': self.partner_id.id,
            'journal_id': journal.id,
            'date': self.cheque_date,
            'ref': _('%s إيداع - %s') % (self.payment_type, self.name),
            'line_ids': [
                (0, 0, {
                    'account_id': self.journal_id.suspense_account_id.id,
                    'partner_id': self.partner_id.id,
                    'debit': self.amount,
                    'credit': 0,
                    'name': _('إيداع %s - %s') % (self.payment_type, self.name),
                }),
                (0, 0, {
                    'account_id': receivable.id,
                    'partner_id': self.partner_id.id,
                    'debit': 0,
                    'credit': self.amount,
                    'name': _('إيداع %s - %s') % (self.payment_type, self.name),
                }),
            ],
        }

        move = self.env['account.move'].create(move_vals)
        move.action_post()
        return move

    def action_audit(self):
        """تدقيق المحاسب للعملية"""
        for rec in self:
            if rec.state != 'deposited':
                raise UserError(_('Only deposited items can be audited.'))
            move = False
            if rec.payment_type == 'cash':
                pass
            else:
                move = rec._create_cheque_transfer_entry()
            rec.write({
                'first_move_id': move.id if move else False,
                'state': 'audited',
                'audit_date': fields.Date.context_today(rec),
                'auditor_id': self.env.user.id,
            })

            # إشعار المستخدم
            rec.message_post(
                body=_("تم تدقيق %s بنجاح من قبل المحاسب.") % rec.payment_type,
                subject=_("تم التدقيق - %s") % rec.name
            )
        return True

    def action_collect(self):
        for rec in self:
            if rec.state != 'audited':
                raise UserError(_('Only audited items can be collected.'))

            if rec.payment_type in ['cash', 'network']:
                receipt = rec._create_final_entry()
                rec.write({
                    'second_move_id': receipt.id,
                    'state': 'collected',
                    'collect_date': fields.Date.context_today(rec),
                })
            else:
                receipt = rec._create_final_entry()

                rec.write({
                    'second_move_id': receipt.id,
                    'state': 'collected',
                    'collect_date': fields.Date.context_today(rec),
                    'accountant_id': self.env.user.id,
                })

            # إشعار المستخدم
            rec.message_post(
                body="تم التحصيل بنجاح",
                subject=_("تم التحصيل - %s") % rec.name
            )
            
        return True

    def _create_final_entry(self):
        """إنشاء القيد النهائي للشيك والتحويل: الحساب الوسيط → البنك أو العميل → الصندوق للكاش"""
        journal = self.journal_id
        
        if not journal:
            raise UserError(_("You must specify a journal."))

        if not journal.default_account_id:
            raise UserError(_("The specified journal (%s) does not have a default account.") % (journal.name or ''))

        move_vals = {
            'move_type': 'entry',
            'partner_id': self.partner_id.id,
            'journal_id': journal.id,
            'date': self.cheque_date,
            'ref': _('تحصيل %s - %s') % (self.payment_type, self.name),
            'line_ids': [],
        }

        if self.payment_type in ['cash', 'network']:
            receivable = self.partner_id.property_account_receivable_id
            if not receivable:
                raise UserError(_("The customer %s does not have a defined receivable account.") % self.partner_id.name)

            move_vals['line_ids'] = [
                (0, 0, {
                    'account_id': journal.default_account_id.id,
                    'partner_id': self.partner_id.id,
                    'debit': self.amount,
                    'credit': 0,
                    'name': _('تحصيل نقدي - %s') % self.name,
                }),
                (0, 0, {
                    'account_id': receivable.id,
                    'partner_id': self.partner_id.id,
                    'debit': 0,
                    'credit': self.amount,
                    'name': _('تحصيل نقدي - %s') % self.name,
                }),
            ]
        else:
            

            move_vals['line_ids'] = [
                (0, 0, {
                    'account_id': journal.default_account_id.id,
                    'partner_id': self.partner_id.id,
                    'debit': self.amount,
                    'credit': 0,
                    'name': _('تحصيل %s - %s') % (self.payment_type, self.name),
                }),
                (0, 0, {
                    'account_id': self.journal_id.suspense_account_id.id,
                    'partner_id': self.partner_id.id,
                    'debit': 0,
                    'credit': self.amount,
                    'name': _('تحصيل %s - %s') % (self.payment_type, self.name),
                }),
            ]

        receipt = self.env['account.move'].create(move_vals)
        receipt.action_post()
        return receipt

        

    def action_reject(self):
        return {
            'name': 'Reason',
            'type': 'ir.actions.act_window',
            'res_model': 'refusal',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_type': 'refusal'
            }
            
        }

   
    def _generate_receipt_number(self):
        """توليد رقم إيصال فريد"""
        today = fields.Date.context_today(self)
        year = today.strftime('%Y')        
        
        # البحث عن آخر رقم إيصال لهذا العام
        receipts = self.sudo().search([
        ], order='create_date desc')
        last_receipt = False
        if receipts:
            last_receipt = receipts[1]
        
        
        if last_receipt and last_receipt.name:
            try:
                last_number = int(last_receipt.name.split('/')[-1])
                new_number = last_number + 1
            except:
                new_number = 1
        else:
            new_number = 1
            
        return f"RC/{year}/{new_number:05d}"

    def action_bounce(self):
        return {
            'name': 'Reason',
            'type': 'ir.actions.act_window',
            'res_model': 'refusal',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_type': 'return'
            }
            
        }

    

    def _get_responsible_user(self):
        """الحصول على المستخدم المسؤول عن الأنشطة"""
        if self.partner_id.user_id:
            return self.partner_id.user_id
        if self.partner_id.parent_id and self.partner_id.parent_id.user_id:
            return self.partner_id.parent_id.user_id
        return self.env.user
