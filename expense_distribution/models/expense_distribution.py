from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import date

class ExpenseDistribution(models.Model):
    _name = 'expense.distribution'
    _description = 'Expense Distribution'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string="Reference", copy=False, readonly=True, default=lambda self: _('New'))
    date_from = fields.Date(string="From Date", copy=False, required=True, default=lambda self: fields.Date.today().replace(day=1))
    date_to = fields.Date(string="To Date", copy=False, required=True, default=lambda self: fields.Date.today())
    expense_account_id = fields.Many2one('account.account', string="Expense Account", required=True, domain="[('internal_group', '=', 'expense')]")
    analytic_account_id = fields.Many2one('account.analytic.account', string="Analytic Account (Expense)", required=True)
    product_id = fields.Many2one('product.product', string='Product', copy=False)
    expense_amount = fields.Float(string="Expense Amount", readonly=True, copy=False)
    distribution_method = fields.Selection([
        ('revenue', 'By Revenue'),
        ('even', 'Even Distribution'),
        ('employees', 'By Number of Employees'),
        ('area', 'By Area'),
        ('manual', 'Manual'),
    ], string="Distribution Method", default='revenue', required=True, tracking=True)
    description = fields.Char(string="Discription", required=True)
    journal_id = fields.Many2one('account.journal', string='Journal', domain="[('is_expense_distribution_journal', '=', True)]", required=True)
    revenue_account_ids = fields.Many2many('account.account', string="Revenue Accounts", domain="[('internal_group', '=', 'income')]")
    distribution_lines = fields.One2many('expense.distribution.line', 'distribution_id', string="Distribution Lines", copy=True)
    move_id = fields.Many2one('account.move', string='Journal Entry', readonly=True, copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('computed', 'Expense Computed'),
        ('distributed', 'Distributed'),
        ('posted', 'Posted'),
    ], string="Status", default='draft', readonly=True, tracking=True)

            
    @api.onchange('distribution_method')
    def _onchange_distribution_method(self):
        # Clear all values when changing the distribution method
        self.distribution_lines.write({
            'distribution_percentage': 0.0,
            'distribution_amount': 0.0,
            'revenue_amount': 0.0
        })
        if self.state == 'distributed':
            self.state = 'computed'
        # Update revenue accounts only for the revenue method
        if self.distribution_method == 'revenue':
            self.revenue_account_ids = self.env['account.account'].search([('internal_group', '=', 'income')])
        else:
            self.revenue_account_ids = False

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('expense.distribution') or _('New')
        return super().create(vals)

    def unlink(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError("You can only delete distributions in draft state.")
            if rec.move_id:
                raise ValidationError("Cannot delete a distribution that has an accounting entry.")
        return super().unlink()

    def write(self, vals):
        res = super().write(vals)
        if 'distribution_method' in vals:
            self.action_calculate_distribution()
        return res

    def action_compute_expense(self):
        self.ensure_one()
        domain = [
            ('account_id', '=', self.expense_account_id.id),
            ('analytic_account_id', '=', self.analytic_account_id.id),
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
        ]
        if self.product_id:
            domain.append(('product_id', '=', self.product_id.id))
        aml = self.env['account.move.line'].search(domain)
        aml = aml.filtered(lambda line: line.name != 'Rounding difference' or (line.name == 'Rounding difference' and line.debit > 0))
        total = sum(aml.mapped('debit')) - sum(aml.mapped('credit'))
        if abs(total) < 0.0001:
            raise ValidationError("No expenses found in the selected period.")
        self.expense_amount = total
        self.state = 'computed'
        return True

    def action_calculate_distribution(self):
        self.ensure_one()
        if not self.expense_amount or abs(self.expense_amount) < 0.0001:
            raise ValidationError("Compute the expense amount first before calculating the distribution.")
        if not self.distribution_lines and self.distribution_method != 'revenue':
            raise ValidationError("Add analytic accounts first.")

        self._check_duplicate_analytic_accounts()

        # Reset values before recalculation (except for manual)
        if self.distribution_method != 'manual':
            self.distribution_lines.write({
                'revenue_amount': 0.0,
                'distribution_percentage': 0.0,
                'distribution_amount': 0.0,
            })

        if self.distribution_method == 'revenue':
            self._distribute_by_revenue()
        elif self.distribution_method == 'even':
            self._distribute_evenly()
        elif self.distribution_method == 'employees':
            self._distribute_by_employees()
        elif self.distribution_method == 'area':
            self._distribute_by_area()
        elif self.distribution_method == 'manual':
            for line in self.distribution_lines:
                # Manual: if percentage is entered, compute amount; if amount entered, compute percentage
                if line.distribution_percentage not in (0.0, None):
                    line.distribution_amount = (line.distribution_percentage / 100.0) * self.expense_amount
                elif line.distribution_amount not in (0.0, None) and abs(self.expense_amount) > 0.000001:
                    line.distribution_percentage = (line.distribution_amount / self.expense_amount) * 100.0
                else:
                    line.distribution_percentage = 0.0
                    line.distribution_amount = 0.0
            self._validate_manual_distribution()

        self.state = 'distributed'
        return True

    def _check_duplicate_analytic_accounts(self):
        analytic_ids = self.distribution_lines.mapped('analytic_account_id').ids
        if len(analytic_ids) != len(set(analytic_ids)):
            duplicates = [line.analytic_account_id.name for line in self.distribution_lines if analytic_ids.count(line.analytic_account_id.id) > 1]
            raise ValidationError("Duplicate analytic accounts found in distribution lines: %s" % ", ".join(set(duplicates)))

    def _distribute_by_revenue(self):
        if not self.revenue_account_ids:
            self.revenue_account_ids = self.env['account.account'].search([('internal_group', '=', 'income')])
        if not self.distribution_lines:
            self._auto_populate_all_analytic_with_revenue()
        target_ids = self.distribution_lines.mapped('analytic_account_id').ids
        if not target_ids:
            raise ValidationError("No analytic accounts with revenue found in the selected period.")
        domain = [
            ('account_id', 'in', self.revenue_account_ids.ids),
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('analytic_account_id', 'in', target_ids)
        ]
        grouped = self.env['account.move.line'].read_group(domain, ['analytic_account_id', 'credit', 'debit'], ['analytic_account_id'], lazy=False)
        revenues = {g['analytic_account_id'][0]: g.get('credit', 0.0) - g.get('debit', 0.0)
                    for g in grouped if g.get('analytic_account_id') and g.get('credit', 0.0) - g.get('debit', 0.0) > 0}
        total_rev = sum(revenues.values())
        if not revenues:
            raise ValidationError("No positive revenues found in the selected period.")
        for line in self.distribution_lines:
            rev = revenues.get(line.analytic_account_id.id, 0.0)
            pct = rev / total_rev if total_rev > 0 else 0.0
            line.write({'revenue_amount': rev, 'distribution_percentage': pct * 100, 'distribution_amount': self.expense_amount * pct})

    def _auto_populate_all_analytic_with_revenue(self):
        self.distribution_lines.unlink()
        domain = [
            ('account_id', 'in', self.revenue_account_ids.ids),
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('analytic_account_id', '!=', False)
        ]
        grouped = self.env['account.move.line'].read_group(domain, ['analytic_account_id', 'credit', 'debit'], ['analytic_account_id'], lazy=False)
        positive_ids = [g['analytic_account_id'][0] for g in grouped if g.get('credit', 0.0) - g.get('debit', 0.0) > 0]
        if not positive_ids:
            raise ValidationError("No analytic accounts with positive revenues found.")
        self.write({'distribution_lines': [(0, 0, {'analytic_account_id': aid}) for aid in positive_ids]})

    def _distribute_evenly(self):
        n = len(self.distribution_lines)
        if n == 0:
            return
        share = self.expense_amount / n
        pct = 100.0 / n
        for line in self.distribution_lines:
            line.write({'distribution_amount': share, 'distribution_percentage': pct, 'revenue_amount': 0.0})

    def _distribute_by_employees(self):
        total_emp = sum(line.analytic_account_id.employee_count or 0 for line in self.distribution_lines)
        if total_emp == 0:
            raise ValidationError("Employee counts are not defined.")
        for line in self.distribution_lines:
            pct = (line.analytic_account_id.employee_count or 0) / total_emp
            line.write({'distribution_amount': self.expense_amount * pct, 'distribution_percentage': pct * 100, 'revenue_amount': 0.0})

    def _distribute_by_area(self):
        total_area = sum(line.analytic_account_id.area_sqm or 0 for line in self.distribution_lines)
        if total_area == 0:
            raise ValidationError("Areas are not defined.")
        for line in self.distribution_lines:
            pct = (line.analytic_account_id.area_sqm or 0) / total_area
            line.write({'distribution_amount': self.expense_amount * pct, 'distribution_percentage': pct * 100, 'revenue_amount': 0.0})

    def _validate_manual_distribution(self):
        total_pct = sum(line.distribution_percentage for line in self.distribution_lines)
        total_amt = sum(line.distribution_amount for line in self.distribution_lines)
        if total_pct > 100.01:
            raise ValidationError("Total percentage (%.2f%%) cannot exceed 100%%" % total_pct)
        # if abs(total_amt - self.expense_amount) > 0.01:
        #     raise ValidationError("Total distributed amount (%.2f) does not match total expense (%.2f)" % (total_amt, self.expense_amount))


    def action_create_move(self):
        self.ensure_one()
        if not self.distribution_lines:
            raise ValidationError("No distribution lines to create a journal entry.")
        if self.distribution_method == 'manual':
            for line in self.distribution_lines:
                if line.distribution_percentage not in (0.0, None):
                    line.distribution_amount = (line.distribution_percentage / 100.0) * self.expense_amount
                elif line.distribution_amount not in (0.0, None) and abs(self.expense_amount) > 0.000001:
                    line.distribution_percentage = (line.distribution_amount / self.expense_amount) * 100.0
                else:
                    line.distribution_percentage = 0.0
                    line.distribution_amount = 0.0
            self._validate_manual_distribution()
        lines_vals = [(0, 0, {
            'name': self.description,
            'account_id': self.expense_account_id.id,
            'analytic_account_id': self.analytic_account_id.id,
            'credit': self.expense_amount,
            'debit': 0.0
        })]
        for line in self.distribution_lines:
            lines_vals.append((0, 0, {
                'name': self.description,
                'account_id': self.expense_account_id.id,
                'analytic_account_id': line.analytic_account_id.id,
                'debit': line.distribution_amount,
                'credit': 0.0
            }))
        lines_vals = self.balance(lines_vals)
        move_vals = {
            'move_type': 'entry',
            'date': self.date_to or date.today(),
            'line_ids': lines_vals,
            'journal_id': self.journal_id.id,
            'ref': _('Expense Distribution - %s') % self.name
        }
        mv = self.env['account.move'].create(move_vals)
        mv.action_post()
        self.move_id = mv.id
        self.state = 'posted'
        self.message_post(body="Accounting entry %s created by %s" % (mv.name, self.env.user.name))
        return {'type': 'ir.actions.act_window', 'res_model': 'account.move', 'res_id': mv.id, 'view_mode': 'form', 'target': 'current'}

    def action_reset_to_draft(self):
        for rec in self:
            if rec.state == 'draft':
                continue
            rec.distribution_lines.write({
                'revenue_amount': 0.0,
                'distribution_percentage': 0.0,
                'distribution_amount': 0.0,
            })
            rec.move_id.button_draft()
            rec.move_id.unlink()
            rec.update({'state': 'draft'})
            
    def balance(self, lines):
        lines_vals = []
        credit_line = lines[0]
        credit = round(credit_line[2]['credit'], 2)
        debit = 0
        lines_vals.append(credit_line)
        
        debit_lines = lines[1:]
        
        for line in debit_lines:
            debit += round(line[2].get('debit', 0), 2)
        
        diff = round(debit - credit, 2)
        print(diff)
        
        if abs(diff) < 0.001:
            return lines
        if diff > 0:
            new_credit_line = (0, 0, {'name': 'Rounding difference', 'account_id': credit_line[2]['account_id'], 'analytic_account_id': credit_line[2]['analytic_account_id'], 'credit': diff, 'debit': 0.0})
            return [credit_line] + [new_credit_line] + debit_lines
        elif diff < 0:
            new_debit_line = new_credit_line = (0, 0, {'name': 'Rounding difference', 'account_id': credit_line[2]['account_id'], 'analytic_account_id': credit_line[2]['analytic_account_id'], 'credit': 0.0, 'debit': abs(diff)})
            return [credit_line] + [new_debit_line] + debit_lines
        
        return [credit_line] + debit_lines


            
        
class ExpenseDistributionLine(models.Model):
    _name = 'expense.distribution.line'
    _description = 'Distribution Line'

    distribution_id = fields.Many2one('expense.distribution', string="Distribution", required=True, ondelete='cascade')
    analytic_account_id = fields.Many2one('account.analytic.account', string="Analytic Account", required=True)
    revenue_amount = fields.Float(string="Revenue", readonly=True)
    distribution_percentage = fields.Float(string="Percentage %", digits=(5, 2), compute='get_percentage', inverse='set_percentage', store=True)
    distribution_amount = fields.Float(string="Expense Share", digits=(16, 2), compute='set_percentage', inverse='get_percentage', store=True)
    employee_count = fields.Integer(related='analytic_account_id.employee_count', string="Number of Employees", readonly=True)
    area_sqm = fields.Float(related='analytic_account_id.area_sqm', string="Area (sqm)", readonly=True)
    distribution_method = fields.Selection(related='distribution_id.distribution_method', string="Distribution Method", readonly=True)

    @api.constrains('distribution_id', 'analytic_account_id')
    def _check_analytic_unique(self):
        for rec in self:
            if rec.distribution_id and rec.analytic_account_id:
                if self.search([('distribution_id', '=', rec.distribution_id.id), ('analytic_account_id', '=', rec.analytic_account_id.id), ('id', '!=', rec.id)], limit=1):
                    raise ValidationError("The analytic account '%s' is duplicated in the same distribution." % rec.analytic_account_id.name)

    @api.constrains('distribution_percentage', 'distribution_amount')
    def _check_manual_distribution_values(self):
        for rec in self:
            if rec.distribution_id and rec.distribution_id.distribution_method == 'manual':
                if rec.distribution_percentage < 0 or rec.distribution_percentage > 100:
                    raise ValidationError("Percentage must be between 0% and 100%.")
                if rec.distribution_amount < 0:
                    raise ValidationError("Expense share must be a positive value.")

    @api.depends('distribution_amount', 'distribution_id.expense_amount')
    def get_percentage(self):
        for rec in self:
            if rec.distribution_id and rec.distribution_id.expense_amount and abs(rec.distribution_id.expense_amount) > 0.000001:
                rec.distribution_percentage = (rec.distribution_amount / rec.distribution_id.expense_amount) * 100.0
            else:
                rec.distribution_percentage = 0.0
    
    @api.depends('distribution_percentage', 'distribution_id.expense_amount')                
    def set_percentage(self):
        for rec in self:
            if rec.distribution_id and rec.distribution_id.expense_amount and abs(rec.distribution_id.expense_amount) > 0.000001:
                rec.distribution_amount = (rec.distribution_percentage / 100.0) * rec.distribution_id.expense_amount
            else:
                rec.distribution_amount = 0.0
