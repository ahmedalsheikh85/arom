# -*- coding: utf-8 -*-
import functools
import http.client
import json
import logging
import re
from datetime import datetime
from pathlib import Path

import dateutil.relativedelta as relativedelta
import requests
from werkzeug import urls

from odoo import models, fields, _, tools, SUPERUSER_ID
from odoo.http import content_disposition

_logger = logging.getLogger(__name__)

try:
    from jinja2.sandbox import SandboxedEnvironment

    mako_template_env = SandboxedEnvironment(
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="${",
        variable_end_string="}",
        comment_start_string="<%doc>",
        comment_end_string="</%doc>",
        line_statement_prefix="%",
        line_comment_prefix="##",
        trim_blocks=True,  # do not output newline after blocks
        autoescape=True,  # XML/HTML automatic escaping
    )
    mako_template_env.globals.update(
        {
            "str": str,
            "quote": urls.url_quote,
            "urlencode": urls.url_encode,
            "datetime": datetime,
            "len": len,
            "abs": abs,
            "min": min,
            "max": max,
            "sum": sum,
            "filter": filter,
            "reduce": functools.reduce,
            "map": map,
            "round": round,
            "relativedelta": lambda *a, **kw: relativedelta.relativedelta(*a, **kw),
        }
    )
except ImportError:
    _logger.warning("jinja2 not available, templating features will not work!")


class whatsappBase(models.Model):
    _name = 'whatsapp.base'
    _inherit = ['mail.thread']

    _description = ''

    name = fields.Char()
    url = fields.Char(string='URL')
    token = fields.Char(string='Token', )
    template = fields.Char(string='Template ID', required=True)
    report_template_id = fields.Many2one('ir.actions.report', 'Invoice Template')
    channel_id = fields.Integer(string='Channel ID')
    # channel_id = fields.Many2one('whatsapp.sender', string='Channel ID')
    state = fields.Selection(string='Status', selection=[(
        'active', 'Active'), ('disactive', 'Disactive')], default='disactive')
    test_number = fields.Char(string='Test Number')
    history_ids = fields.One2many(
        'whatsapp.history', 'base_id',
        string="History", readonly=True,
    )



    def _open_connction(self):
        url = self.url
        connection = http.client.HTTPSConnection(url)
        return connection

    def get_invoice_report(self, order_id):
        odoo_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        inv_report = odoo_base_url + '/my/invoices/' + str(order_id.id)
        return inv_report

    def get_sale_report(self, order_id):
        pdf_link = order_id.get_portal_url(report_type='pdf', download=True)
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        link = base_url + pdf_link
        return link

    def sendMsg(self, body, phone, order_id):
        print(">>>>>>>>>>> here <<<<<<<<<<")

        logging.info("Sending message to %s", phone)
        whatsapp = self

        odoo_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        path = str(odoo_base_url) + f'/my/pos/{order_id.id}/PosReceipt.pdf'
        if whatsapp.state == 'active':
            print("PPPPPPP ", phone)
            logging.info("Whatsapp STATE")
            logging.info(whatsapp.state)
            logging.info("whatsapp URL")
            # phone = str('966' + str(phone)[-9:])
            phone = str('966' + str(phone)[-9:])
            url = whatsapp.url
            odoo_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            invoice_file = str(odoo_base_url) + f'/my/pos/{order_id.id}/PosReceipt.pdf'

            payload = json.dumps({
                "Token": whatsapp.token,
                "Mobile": phone,
                "TemplateId": whatsapp.template,
                "HeaderUrl": invoice_file,
                # "HeaderUrl": "https://media.smsalaty.net/7Q009W3/INV_2023_62361.pdf",
                "FileName": order_id.pos_reference,
                "Params": [
                    "توّ ما نوّرت *%s* 😍" %('اروما' if not order_id.config_id.is_rasma else 'رسمة'),
                    order_id.partner_id.name,
                    order_id.config_id.location_map,
                    body + '\n' + 'ترى من حيث انتهت صناعة العطور بدأت رسمة' if order_id.config_id.is_rasma else '',
                ],
                "Schedule": "",
                "ObjectId": 3,
                "OrderId": 3,
                "SyncToVars": True,
                "Fields": [
                    {
                        "Key": "ObjectId",
                        "Value": order_id.id
                    },
                    {
                        "Key": "BranchNo",
                        "Value": order_id.company_id.id
                    },
                    {
                        "Key": "BranchName",
                        "Value": order_id.company_id.name
                    },
                    {
                        "Key": "EmployeeId",
                        "Value": order_id.user_id.id
                    },
                    {
                        "Key": "EmployeeName",
                        "Value": order_id.user_id.name
                    },
                    {
                        "Key": "CustomerName",
                        "Value": order_id.partner_id.name
                    }
                ]
            })
            logging.info("Payload")
            logging.info(payload)
            headers = {
                'Content-Type': 'application/json'
            }
            response = requests.request("POST", url, headers=headers, data=payload)
            logging.info("===============Response===================")
            print(response)
            if response.status_code == 200:
                order_id.sent = True
            self.register_logs(order_id, response.text, response.status_code )
            return True

    def register_logs(self, order, message, status_code):
        response = json.loads(message)
        vals = {}
        vals['base_id'] = self.id
        vals['success'] = True if int(status_code) == 200 else False
        vals['recipient'] = order.partner_id.name
        vals['date'] = datetime.now().strftime('%Y-%m-%d %H:%M')
        vals['message'] = message
        vals['response'] = response['Response'] if 'Response' in message else message
        
        self.env['whatsapp.history'].sudo().create(vals)

    def view_history(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('SMS History'),
            'res_model': 'whatsapp.history',
            'view_mode': 'list',
            'view_id': self.env.ref('whatsapp_connector.whatsapp_history_view_list').id
        }

    def send_via_whatsap(self, rec, phone, msg):
        rendered_content = self.render_template(msg, rec, )
        self.sendMsg(rendered_content, phone, rec)

    def render_template(self, template, res_id):
        template = mako_template_env.from_string(str(template))
        user = self.env.user
        record = res_id
        variables = {"user": user, "object": record}
        try:
            render_result = template.render(variables)
        except Exception:
            _logger.error("Failed to render template %r using values %r" % (template, variables))
            render_result = ""
        if render_result == "False":
            render_result = ""

        return render_result

    def prepare_my_invoice_detail(self, invoice_id, report_type='pdf'):
        invoice_sudo = self.env['account.move'].sudo().browse(invoice_id)
        if report_type in ("html", "pdf", "text"):
            return self._show_report_action(
                model=invoice_sudo,
                report_type='pdf',
                report_ref="account.account_invoices",
            )

    def _show_report_action(self, model, report_type, report_ref):
        report_sudo = self.env.ref(report_ref).with_user(SUPERUSER_ID)
        if hasattr(model, 'company_id'):
            report_sudo = report_sudo.with_company(model.company_id)
        method_name = '_render_qweb_%s' % (report_type)
        report = getattr(report_sudo, method_name)([model.id], data={'report_type': report_type})[0]
        reporthttpheaders = [
            ('Content-Type', 'application/pdf' if report_type == 'pdf' else 'text/html'),
            ('Content-Length', len(report)),
        ]
        if report_type == 'pdf':
            filename = "%s.pdf" % (re.sub('\W+', '-', model._get_report_base_filename()))
            reporthttpheaders.append(('Content-Disposition', content_disposition(filename)))
            parent_path = Path(__file__).parent.parent
            path = str(parent_path) + '/static/invoice.pdf'
            try:
                f = open(path, 'rb+')
            except:
                f = open(path, 'w')
                f = open(path, 'rb+')
            f.seek(0)
            f.write(report)
            return report


class WhatsappHistory(models.Model):
    _name = 'whatsapp.history'
    _order = 'id desc'

    base_id = fields.Many2one('whatsapp.base', string='Instance')
    recipient = fields.Char(string='Recipient')
    message = fields.Char(string='Message')
    response = fields.Char(string='Response')
    code = fields.Integer(string='Code')
    date = fields.Datetime(string='Date')
    check_code = fields.Boolean(string='', compute="get_status_code")
    success = fields.Boolean()

    def get_status_code(self):
        for rec in self:
            rec.check_code = False
            if 200 <= rec.code <= 299:
                rec.check_code = True
