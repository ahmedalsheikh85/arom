from odoo import models, fields, api
from datetime import date
from odoo.exceptions import ValidationError

class ExpenseDistributionWizard(models.TransientModel):
    _name = 'expense.distribution.wizard'
    _description = 'Expense Distribution Wizard Step 1'

    date_from = fields.Date(string="من تاريخ")
    date_to = fields.Date(string="إلى تاريخ")
    expense_account_id = fields.Many2one('account.account', string="حساب المصروف", required=True)
    analytic_account_id = fields.Many2one('account.analytic.account', string="الحساب التحليلي (مصروف)", required=True)
    expense_amount = fields.Float(string="قيمة المصروف", readonly=True)

    def action_next(self):
        aml = self.env['account.move.line'].search([
            ('account_id', '=', self.expense_account_id.id),
            ('analytic_account_id', '=', self.analytic_account_id.id),
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted')
        ])
        total = sum(aml.mapped('debit')) - sum(aml.mapped('credit'))
        
        if total == 0:
            raise ValidationError("لا يوجد مصروفات في الفترة المحددة.")

        return {
            'type': 'ir.actions.act_window',
            'name': 'توزيع الإيرادات',
            'res_model': 'expense.revenue.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_date_from': self.date_from,
                'default_date_to': self.date_to,
                'default_expense_account_id': self.expense_account_id.id,
                'default_analytic_account_id': self.analytic_account_id.id,
                'default_expense_amount': total,
            }
        }


class ExpenseRevenueWizard(models.TransientModel):
    _name = 'expense.revenue.wizard'
    _description = 'Expense Distribution Wizard Step 2'

    date_from = fields.Date()
    date_to = fields.Date()
    expense_account_id = fields.Many2one('account.account')
    analytic_account_id = fields.Many2one('account.analytic.account')
    expense_amount = fields.Float(string="قيمة المصروف", readonly=True)
    journal_id = fields.Many2one('account.journal', string='دفتر اليومية', required=True)
    
    distribution_method = fields.Selection([
        ('revenue', 'حسب الإيرادات'),
        ('even', 'توزيع بالتساوي'),
        ('employees', 'حسب عدد الموظفين'),
        ('area', 'حسب المساحة'),
        ('manual', 'يدوي')], string="طريقة التوزيع", default='revenue', required=True)

    revenue_account_ids = fields.Many2many('account.account', string="حسابات الإيرادات",
    domain="[('internal_group', '=', 'income')]" )
    
    # one2many to lines model
    distribution_lines = fields.One2many('expense.revenue.line', 'wizard_id', string="التوزيع")

    @api.onchange('distribution_method')
    def _onchange_distribution_method(self):
        """تحديد حسابات الإيرادات تلقائيًا في الويزارد"""
        if self.distribution_method == 'revenue':
            revenue_accounts = self.env['account.account'].search([
                ('internal_group', '=', 'income')
            ])
            self.revenue_account_ids = revenue_accounts
        else:
            self.revenue_account_ids = False

    def action_calculate_distribution(self):
        if self.distribution_lines:
            domain = [
                ('account_id', 'in', self.revenue_account_ids.ids),
                ('date', '>=', self.date_from),
                ('date', '<=', self.date_to),
                ('move_id.state', '=', 'posted'),
                ('analytic_account_id', 'in', self.distribution_lines.mapped('analytic_account_id').ids),
            ]
        else:
            # If there are no lines, keep the original functionality
            domain = [
                ('account_id', 'in', self.revenue_account_ids.ids),
                ('date', '>=', self.date_from),
                ('date', '<=', self.date_to),
                ('move_id.state', '=', 'posted'),
            ]
        amls = self.env['account.move.line'].search(domain)

        analytic_totals = {}
        for line in amls:
            aid = line.analytic_account_id.id if line.analytic_account_id else False
            if not aid:
                continue
            analytic_totals.setdefault(aid, 0)
            analytic_totals[aid] += (line.credit or 0.0) - (line.debit or 0.0)

        total_revenue = sum(analytic_totals.values()) or 1.0

        # clear existing lines
        self.distribution_lines.unlink()

        # create new lines
        for analytic_id, value in analytic_totals.items():
            percent = value / total_revenue
            expense_share = (self.expense_amount or 0.0) * percent
            self.env['expense.revenue.line'].create({
                'wizard_id': self.id,
                'analytic_account_id': analytic_id,
                'revenue_amount': value,
                'distribution_amount': expense_share,
            })

        # return wizard window again (keep it open)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'expense.revenue.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_create_move(self):
        # Create a balanced account.move
        lines_vals = []
        # credit the original analytic (move out)
        lines_vals.append((0, 0, {
            'name': 'توزيع مصروف',
            'account_id': self.expense_account_id.id,
            'analytic_account_id': self.analytic_account_id.id,
            'credit': self.expense_amount or 0.0,
            'debit': 0.0,
        }))
        # debit the distributed parts
        for ln in self.distribution_lines:
            lines_vals.append((0, 0, {
                'name': 'حصة من المصروف',
                'account_id': self.expense_account_id.id,
                'analytic_account_id': ln.analytic_account_id.id,
                'debit': ln.distribution_amount or 0.0,
                'credit': 0.0,
            }))

        move_vals = {
            'move_type': 'entry',
            'date': self.date_to or date.today(),
            'line_ids': lines_vals,
            'journal_id': self.journal_id.id,
        }
        mv = self.env['account.move'].create(move_vals)
        return mv


class ExpenseRevenueLine(models.TransientModel):
    _name = 'expense.revenue.line'
    _description = 'Distribution Line'

    wizard_id = fields.Many2one('expense.revenue.wizard', string="Wizard")
    analytic_account_id = fields.Many2one('account.analytic.account', string="الحساب التحليلي")
    revenue_amount = fields.Float(string="إيراد")
    distribution_amount = fields.Float(string="حصة المصروف")
    distribution_percentage = fields.Float(string="النسبة %")  # أضف هذا الحقل
    analytic_account_ids = fields.Many2many('account.analytic.account', string="الحسابات التحليلية للتوزيع", required=True)  

    @api.onchange('distribution_percentage')
    def _onchange_distribution_percentage(self):
        """عند تغيير النسبة - حساب حصة المصروف تلقائيًا"""
        if self.distribution_percentage and self.wizard_id and self.wizard_id.expense_amount:
            self.distribution_amount = (self.distribution_percentage / 100) * self.wizard_id.expense_amount
    
    @api.onchange('distribution_amount')
    def _onchange_distribution_amount(self):
        """عند تغيير حصة المصروف - حساب النسبة تلقائيًا"""
        if self.distribution_amount and self.wizard_id and self.wizard_id.expense_amount:
            if self.wizard_id.expense_amount > 0:
                self.distribution_percentage = (self.distribution_amount / self.wizard_id.expense_amount) * 100
            else:
                self.distribution_percentage = 0.0
    
    @api.constrains('wizard_id', 'analytic_account_id')
    def check_analytic_unique(self):
        for rec in self:
            if rec.wizard_id and rec.analytic_account_id:
                existing = self.search([
                    ('wizard_id', '=', rec.wizard_id.id),
                    ('analytic_account_id', '=', rec.analytic_account_id.id),
                    ('id', '!=', rec.id)
                ])
                if existing:
                    raise ValidationError("الحساب التحليلي يجب أن يكون فريدًا في خطوط التوزيع.")