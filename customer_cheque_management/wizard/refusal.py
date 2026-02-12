from odoo import models, api, fields, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class RefusalReason(models.TransientModel):
    _name = 'refusal'
    _description = 'Refusal Reason'
    
    
    reason = fields.Text(string='Reason', required=True)
    type = fields.Selection([
        ('return', 'Return'),
        ('refusal', 'Refusal')
    ], string='Type', required=True)
    
    
    def action_confirm(self):
        model = self.env['ir.model'].search([('model', '=', 'customer.cheque')], limit=1)
        record = self.env['customer.cheque'].browse(self.env.context.get('active_id'))
        if self.type == 'refusal':
            if record.state not in ['deposited', 'audited']:
                raise UserError(_('يمكن فقط رفض العناصر المودعة أو التي تم تدقيقها.'))

            record.write({
                'state': 'rejected',
                'reject_date': fields.Date.context_today(record),
            })
            
            record.first_move_id.button_draft()
            record.second_move_id.button_draft()
            
            record.first_move_id.unlink()
            record.second_move_id.unlink()

            if model:
                self.env['mail.activity'].create({
                    'res_model_id': model.id,
                    'res_id': record.id,
                    'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    'summary': _('مرفوض: %s %s') % (record.payment_type, record.name),
                    'note': _('تم رفض %s. يرجى تصحيح الأخطاء والمتابعة.') % record.payment_type,
                    'date_deadline': fields.Date.context_today(record),
                    'user_id': record._get_responsible_user().id,
                })

            record.message_post(
                body=self.reason,
                subject=_('Rejected - %s') % record.name
            )
            
        else:
            if record.payment_type not in ['cheque', 'transfer']:
                raise UserError(_('يمكن فقط ارتداد الشيكات والتحويل البنكي.'))
                
        

            # إنشاء حركة عكسية إذا كان هناك سند قبض مرتبط
            record.first_move_id.button_draft()
            record.second_move_id.button_draft()
            
            record.first_move_id.unlink()
            record.second_move_id.unlink()



            record.write({
                'state': 'bounced',
                'bounce_date': fields.Date.context_today(record),
            })

            summary = _('مرتجع: %s %s') % (record.payment_type, record.name)
            record.message_post(
                body=self.reason, 
                subject=summary,
                
            )

            # إنشاء نشاط متابعة
            if model:
                self.env['mail.activity'].create({
                    'res_model_id': model.id,
                    'res_id': record.id,
                    'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    'summary': _('متابعة على %s مرتجع') % record.payment_type,
                    'note': _('%s %s قد ارتد. يرجى المتابعة مع العميل.') % (record.payment_type, record.name),
                    'date_deadline': fields.Date.context_today(record),
                    'user_id': record._get_responsible_user().id,
                })