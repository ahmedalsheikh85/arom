# payment_request.py
import logging
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

class PaymentRequest(models.Model):
    _name = "payment.request"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "id desc"
    _description = "Payment Request"

    name = fields.Char(string='Reference', default='New', copy=False, readonly=True)
    order_date = fields.Date(string='Order Date', default=fields.Date.context_today, tracking=True)
    approve_date = fields.Date(string='Approve Date', tracking=True)

    by_employee = fields.Boolean(string='By Employee', default=False, tracking=True)
    requester_emp_id = fields.Many2one('hr.employee', string='Employee Requester', tracking=True)
    requester_partner_id = fields.Many2one('res.partner', string='Partner Requester', tracking=True)
    user_id = fields.Many2one('res.users', string='User', default=lambda self: self.env.user, tracking=True)
    
    amount = fields.Monetary(string='Amount', required=True, tracking=True, currency_field='currency_id')
    
    
    payment_state = fields.Selection([
        ('no', 'Not Paid'),
        ('partial', 'Partially Paid'),
        ('full', 'Fully Paid')],
        string='Payment Status', default='no', compute='_compute_payment_status', store=True, tracking=True
    )
    
    request_type = fields.Selection([
        ('po', 'Purchase Order Payment'),
        ('other', 'Other Payment'),
    ], string="Request Type", default="other", required=True, tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('deb_approval', 'Department Approval'),
        ('purchase_order_check', 'Purchase Order Check'),
        ('account_review', 'Auditor Review'),
        ('account_confirm', 'Bank Confirmation'),
        ('approval', 'Ready for Payment'),
        ('done', 'Done'),
        ('reject', 'Rejected')],
        string='Status', default='draft', tracking=True
    )
    
    payment_count = fields.Integer(string="Payments", compute='_compute_payment_count')
    paid_amount = fields.Monetary(string="Paid Amount", compute='_compute_payment_count', currency_field='currency_id')
    remaining_amount = fields.Monetary(string="Remaining Amount", compute='_compute_payment_count', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    note = fields.Html(string='Notes')
    hide_button = fields.Boolean(string='Hide Payment Button', compute='_compute_hide_button')

    payment_ids = fields.One2many('account.payment', 'request_id', string='Related Payments')

    dep_approved = fields.Boolean(string='Department Approved', compute='_compute_dep_approve', tracking=True)
    department_id = fields.Many2one('hr.department', tracking=True, string="Department", 
                                    readonly=True, default=lambda self: self._get_default_department())
    department_manager_id = fields.Many2one('res.users', string="Department Manager", 
                                            related='department_id.manager_id.user_id', tracking=True, store=True)
    
    company_id = fields.Many2one('res.company', string='Company', 
                                default=lambda self: self.env.company, required=True)
    
    # الحقول الجديدة للتكامل مع المشتريات
    purchase_order_id = fields.Many2one(
        'purchase.order', 
        string='Purchase Order',
        domain="[('state', 'in', ['purchase', 'done'])]",
        tracking=True
    )
    eligible_purchase_orders_ids = fields.Many2many(
        'purchase.order',
        string='Eligible Purchase Orders',
    )

    po_remaining_invoice_amount = fields.Monetary(
        string='PO Remaining Invoice Amount',
        compute='_compute_po_amounts',
        currency_field='currency_id',
        tracking=True
    )
    
    po_total_amount = fields.Monetary(
        string='PO Total Amount', 
        compute='_compute_po_amounts',
        currency_field='currency_id',
        tracking=True
    )
    
    is_po_linked = fields.Boolean(
        string='Linked to PO',
        compute='_compute_po_amounts'
    )
    can_submit = fields.Boolean(
        string='Can Submit',
        compute='_compute_can_submit'
    )
    can_approve = fields.Boolean(
        string='Can Approve',
        compute='_compute_can_approve'
    )
    
    @api.depends_context('uid')
    @api.depends('state', 'name')
    def _compute_can_submit(self):
        user = self.env.user
        for rec in self:
            rec.can_submit = user == rec.create_uid or rec.name == 'New'
            
    @api.depends_context('uid')
    @api.depends('state')
    def _compute_can_approve(self):
        user = self.env.user
        is_payment_request_manager = user.has_group('payment_request.groups_manager_payment_approval')
        for rec in self:
            if is_payment_request_manager:
                rec.can_approve = True
                continue
            if rec.state == 'deb_approval':
                rec.can_approve = user.has_group('payment_request.groups_payment_department_approval') and rec.department_id.manager_id.user_id == self.env.user
            elif rec.state == 'account_review':
                rec.can_approve = user.has_group('payment_request.groups_auditor_payment_approval')
            elif rec.state == 'purchase_order_check':
                rec.can_approve = user.has_group('payment_request.groups_manager_payment_approval')
            elif rec.state == 'account_confirm':
                rec.can_approve = user.has_group('payment_request.groups_bank_payment_approval')
            elif rec.state == 'approval':
                rec.can_approve = user.has_group('payment_request.groups_manager_payment_approval')
            else:
                rec.can_approve = False
            
    
    @api.depends('purchase_order_id')
    def _compute_po_amounts(self):
        for rec in self:
            if rec.purchase_order_id:
                # حساب المبلغ المتبقي في أمر الشراء
                po = rec.purchase_order_id
                amount_residual = sum(po.invoice_ids.filtered(
                    lambda inv: inv.state in ('posted')
                ).mapped('amount_residual'))
                
                rec.po_total_amount = po.amount_total
                rec.po_remaining_invoice_amount = amount_residual
                rec.is_po_linked = True
            else:
                rec.po_total_amount = 0.0
                rec.po_remaining_invoice_amount = 0.0
                rec.is_po_linked = False
                
    @api.onchange('request_type')
    def _onchange_request_type(self):
        if self.request_type == 'po':
            purchase_order_ids = self.env['purchase.order'].search([
                ('state', 'in', ['purchase', 'done']),
                ('invoice_ids', '!=', False)
            ]).filtered(lambda po: sum(po.mapped('invoice_ids').mapped('amount_residual')) > 0)
            self.eligible_purchase_orders_ids = purchase_order_ids

    @api.onchange('purchase_order_id')
    def _onchange_purchase_order_id(self):
        """تعبئة المبلغ تلقائياً عند اختيار أمر شراء"""
        if self.purchase_order_id and self.po_remaining_invoice_amount > 0:
            # تعبئة المبلغ بالمبلغ المتبقي تلقائياً
            self.amount = self.po_remaining_invoice_amount
            self.requester_partner_id = self.purchase_order_id.partner_id
            self.by_employee = False
            self.requester_emp_id = False
            self.currency_id = self.purchase_order_id.currency_id
            return {
                'warning': {
                    'title': _('Amount Auto-filled'),
                    'message': _('Amount has been set to the remaining PO balance: %s') % self.po_remaining_invoice_amount
                }
            }
        elif self.purchase_order_id:
            # إذا لا يوجد مبلغ متبقي، إظهار تحذير
            return {
                'warning': {
                    'title': _('No Remaining Amount'),
                    'message': _('This PO has no remaining amount to pay.')
                }
            }
            
    @api.constrains('paid_amount', 'amount')
    def _check_paid_amount_vs_amount(self):
        """يتأكد أن المبلغ المدفوع لا يتجاوز المبلغ المطلوب"""
        for rec in self:
            if rec.paid_amount > (rec.amount or 0.0):
                raise ValidationError(_(
                    "Paid amount (%s) cannot exceed the requested amount (%s)!"
                ) % (rec.paid_amount, rec.amount))

    @api.model
    def _get_default_department(self):
        employee = self.env.user.employee_id
        return employee.department_id.id if employee else False

    @api.depends('department_manager_id')
    def _compute_dep_approve(self):
        for rec in self:
            rec.dep_approved = bool(rec.department_manager_id and rec.department_manager_id.id == self.env.user.id)

    @api.depends('payment_ids.amount', 'payment_ids.state', 'amount')
    def _compute_payment_count(self):
        for rec in self:
            payments = rec.payment_ids.filtered(lambda p: p.state in ('paid'))
            paid_amount = sum(payments.mapped('amount'))
            rec.payment_count = len(payments)
            rec.paid_amount = paid_amount
            rec.remaining_amount = (rec.amount or 0.0) - paid_amount

    @api.depends('paid_amount', 'amount', 'state')
    def _compute_payment_status(self):
        for rec in self:
            if rec.state in ['done', 'approval'] and rec.paid_amount >= (rec.amount or 0.0):
                rec.payment_state = 'full'
            elif rec.paid_amount > 0 and rec.paid_amount < (rec.amount or 0.0):
                rec.payment_state = 'partial'
            else:
                rec.payment_state = 'no'
            
            # تحديث تلقائي للحالة عند اكتمال الدفع
            if rec.payment_state == 'full' and rec.state == 'approval':
                rec.write({'state': 'done', 'approve_date': fields.Date.context_today(self)})

    @api.depends('payment_state', 'state')
    def _compute_hide_button(self):
        for rec in self:
            rec.hide_button = rec.payment_state == 'full' or rec.state != 'approval'

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if rec.amount is None or rec.amount <= 0:
                raise ValidationError(_("Payment amount must be greater than zero."))

    @api.constrains('amount', 'purchase_order_id')
    def _check_amount_vs_po(self):
        """يتأكد أن المبلغ لا يتجاوز المتبقي في PO"""
        for rec in self:
            if rec.purchase_order_id and rec.amount > rec.po_remaining_invoice_amount:
                raise ValidationError(_(
                    "Amount (%s) cannot exceed PO remaining amount (%s)!"
                ) % (rec.amount, rec.po_remaining_invoice_amount))

    @api.model_create_multi
    def create(self, vals_list):
        
        res = super().create(vals_list)
        for rec in res:
            if rec.name == 'New':
                rec.name = self.env['ir.sequence'].next_by_code('payment.request') or 'New'
        return res

    def open_payment(self):
        self.ensure_one()
        return {
            'name': _('Payments'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'view_mode': 'list,form',
            'domain': [('request_id', '=', self.id)],
            'context': {'create': False},
            'target': 'current'
        }

    def open_po(self):
        """فتح أمر الشراء المرتبط"""
        self.ensure_one()
        if not self.purchase_order_id:
            raise UserError(_("No Purchase Order linked to this request."))
        
        return {
            'name': _('Purchase Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': self.purchase_order_id.id,
            'target': 'current',
            'context': {'create': False, 'edit': False}
        }

    @api.onchange('requester_emp_id')
    def _onchange_requester_emp_id(self):
        if self.requester_emp_id:
            if not self.requester_emp_id.work_contact_id:
                self.requester_emp_id = False
                return {'warning': {'title': _("Warning"), 'message': _('Please add private contact for this employee.')}}
            self.requester_partner_id = self.requester_emp_id.work_contact_id
        else:
            self.requester_partner_id = False

    @api.onchange('by_employee')
    def _onchange_by_employee(self):
        if not self.by_employee:
            self.requester_emp_id = False
        else:
            self.requester_partner_id = False

    # Actions
    def action_submit(self):
        for rec in self:
            rec._check_can_submit()
            rec.state = 'deb_approval'

    def action_dp_submit(self):
        for rec in self:
            rec._check_can_approve(expected_stage='deb_approval')
            if rec.request_type == 'po':
                rec.state = 'purchase_order_check'
            else:
                rec.state = 'account_review'

    def action_audit_submit(self):
        for rec in self:
            if rec.state == 'purchase_order_check':
                rec._check_can_approve(expected_stage='purchase_order_check')
                rec.state = 'account_review'
            elif rec.state == 'account_review':
                rec._check_can_approve(expected_stage='account_review')
                rec.state = 'account_confirm'
            else:
                raise UserError(_("Invalid state for audit submission."))

    def action_bank_submit(self):
        for rec in self:
            rec._check_can_approve(expected_stage='account_confirm')
            rec.state = 'approval'

    def action_po_check_submit(self):
        """Move from PO check to account confirm"""
        for rec in self:
            rec._check_can_approve(expected_stage='purchase_order_check')
            rec.state = 'account_review'
            
    def create_payment(self):
        self.ensure_one()
        self._check_can_create_payment()
        
        # البحث عن الشريك بشكل صحيح
        partner_id = False
        if self.by_employee and self.requester_emp_id:
            partner_id = self.requester_emp_id.work_contact_id.id
        else:
            partner_id = self.requester_partner_id.id
            
        if not partner_id:
            raise UserError(_("Please select a valid requester with partner address."))
        
        # البحث عن Journal المناسب
        journal = self.env['account.journal'].search([
            ('type', 'in', ['bank', 'cash']),
            ('company_id', '=', self.company_id.id)
        ], limit=1)
        
        if not journal:
            raise UserError(_("No payment journal found. Please configure a bank or cash journal."))
        
        default_amount = self.remaining_amount or self.amount
        
        return {
            'name': _('Create Payment'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_payment_type': 'outbound',
                'default_partner_id': partner_id,
                'default_partner_type': 'supplier',
                'default_amount': default_amount,
                'default_request_id': self.id,
                'default_journal_id': journal.id,
                'default_ref': _('Payment for %s') % self.name,
                'default_company_id': self.company_id.id,
                'default_date': fields.Date.context_today(self),
                'default_currency_id': self.currency_id.id,
                'default_field_is_readonly': True,
            }
        }

    def action_approve(self):
        for rec in self:
            rec._check_can_approve(expected_stage='approval')
            rec.write({'state': 'done', 'approve_date': fields.Date.context_today(self)})

    def action_reject(self):
        for rec in self:
            rec._check_can_reject()
            rec.state = 'reject'

    def action_draft(self):
        for rec in self:
            rec._check_can_reset()
            rec.state = 'draft'

    def action_done(self):
        for rec in self:
            rec._check_can_mark_done()
            rec.state = 'done'

    # Validation Methods
    def _check_can_submit(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only draft requests can be submitted."))
            if not rec.requester_partner_id and not rec.requester_emp_id:
                raise UserError(_("Please select a requester before submitting."))

    def _check_can_approve(self, expected_stage=None):
        user = self.env.user
        is_payment_request_manager = user.has_group('payment_request.groups_manager_payment_approval')
        if is_payment_request_manager:
            return  # المدير يمكنه الموافقة في أي مرحلة
        for rec in self:
            if rec.state != expected_stage:
                raise UserError(_("Request is not in the correct state for this approval."))

            if expected_stage == 'deb_approval':
                if not user.has_group('payment_request.groups_payment_department_approval'):
                    raise UserError(_("You don't have permission to approve as Department Manager."))
            elif expected_stage == 'account_review':
                if not user.has_group('payment_request.groups_auditor_payment_approval'):
                    raise UserError(_("You don't have permission to approve as Auditor."))
            elif expected_stage == 'purchase_order_check':
                if not user.has_group('payment_request.groups_manager_payment_approval'):
                    raise UserError(_("You don't have permission to approve PO requests."))
            elif expected_stage == 'account_confirm':
                if not user.has_group('payment_request.groups_bank_payment_approval'):
                    raise UserError(_("You don't have permission to approve as Bank/Confirm."))
            elif expected_stage == 'approval':
                if not user.has_group('payment_request.groups_manager_payment_approval'):
                    raise UserError(_("You don't have permission to finalize approval."))



    def _check_can_reject(self):
        allowed_states = ['deb_approval', 'account_review', 'account_confirm', 'approval']
        for rec in self:
            if rec.state not in allowed_states:
                raise UserError(_("Cannot reject request in current state."))

    def _check_can_reset(self):
        allowed_states = ['deb_approval', 'account_review', 'account_confirm', 'approval', 'reject']
        for rec in self:
            if rec.state not in allowed_states:
                raise UserError(_("Cannot reset to draft from current state."))

    def _check_can_mark_done(self):
        for rec in self:
            if rec.state != 'approval':
                raise UserError(_("Only requests in approval state can be marked as done."))

    def _check_can_create_payment(self):
        for rec in self:
            if rec.state != 'approval':
                raise UserError(_("Payments can only be created for approved requests."))
            if rec.payment_state == 'full':
                raise UserError(_("Full payment has already been made for this request."))


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    request_id = fields.Many2one('payment.request', string='Payment Request', ondelete='restrict')
    field_is_readonly = fields.Boolean(string='Field is Readonly', default=False)

    def action_post(self):
        """Override to update payment request when payment is posted"""
        result = super().action_post()
        for payment in self:
            if payment.request_id:
                # إعادة حساب جميع الحقول المرتبطة
                payment.request_id._compute_payment_count()
                payment.request_id._compute_payment_status()
                payment.request_id._compute_hide_button()
                # link the payment with the bills related to purchase_order_id
                if payment.request_id.purchase_order_id:
                    amount = payment.amount
                    bills = payment.request_id.purchase_order_id.mapped('invoice_ids').filtered(lambda bill: bill.amount_residual != 0)
                    for bill in bills:
                        amount = amount - bill.amount_residual
                        self.reconcile_payment_with_move(payment.id, bill.id)
                        if amount <= 0:
                            break
                            
    def reconcile_payment_with_move(self, payment, move, extra_context=None):
        """Reconcile a payment (account.payment or id) with a move (account.move or id).

        :param payment: record or id of account.payment
        :param move: record or id of account.move (invoice/journal entry)
        :param extra_context: optional dict to pass to reconcile (e.g. {'forced_rate_from_register_payment': rate})
        :return: True if reconciliation attempted
        """
        payment = self.env['account.payment'].browse(payment)
        move = self.env['account.move'].browse(move)
        if not payment or not move:
            raise UserError(_("Payment and Move must be provided."))

        domain = [
            ('parent_state', '=', 'posted'),
            ('reconciled', '=', False),
            ('account_type', 'in', self.env['account.payment']._get_valid_payment_account_types()),
        ]
        payment_lines = payment.move_id.line_ids.filtered_domain(domain)

        if not payment_lines:
            raise UserError(_("No valid posted payment journal items found to reconcile."))

        for account in payment_lines.mapped('account_id'):
            pay_lines_for_account = payment_lines.filtered(lambda l, a=account: l.account_id == a)
            move_lines_for_account = move.line_ids.filtered(lambda l, a=account: l.account_id == a and l.parent_state == 'posted' and not l.reconciled)
            if not move_lines_for_account:
                continue

            lines_to_reconcile = (pay_lines_for_account + move_lines_for_account).with_context(**(extra_context or {}))
            lines_to_reconcile.reconcile()

        move.matched_payment_ids |= payment

        return True

     

    def write(self, vals):
        """Override to update payment request when payment is modified"""
        result = super().write(vals)
        if 'state' in vals or 'amount' in vals:
            for payment in self:
                if payment.request_id:
                    payment.request_id._compute_payment_count()
                    payment.request_id._compute_payment_status()
                    payment.request_id._compute_hide_button()
        return result

    @api.model_create_multi
    def create(self, vals_list):
        """Override to update payment request when payment is created"""
        payments = super().create(vals_list)
        for payment in payments:
            if payment.request_id:
                payment.request_id._compute_payment_count()
                payment.request_id._compute_payment_status()
                payment.request_id._compute_hide_button()
        return payments

    def unlink(self):
        """Override to update payment request when payment is deleted"""
        requests = self.mapped('request_id')
        result = super().unlink()
        for request in requests:
            request._compute_payment_count()
            request._compute_payment_status()
            request._compute_hide_button()
        return result