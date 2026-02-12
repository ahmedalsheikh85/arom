from collections import OrderedDict
from pathlib import Path
import re
import os.path

from odoo import http, _, SUPERUSER_ID
from odoo.http import content_disposition, request
from odoo.addons.account.controllers.portal import PortalAccount
from odoo.addons.portal.controllers.portal import pager as portal_pager
from odoo.tools import float_compare
from odoo.exceptions import AccessError, MissingError

class AccountPortalCustomisation(PortalAccount):

    @http.route(["/my/pos/<int:pos_id>/PosReceipt.pdf"], type="http", auth="public", website=True)
    def portal_my_pos_sudo_pdf(self, pos_id, report_type='pdf', **kw):
        pos_sudo = request.env['pos.order'].sudo().browse(pos_id)
        if not pos_sudo.exists():
            return request.not_found()

        # Ensure reports exist before trying to use them
        create_missing_whatsapp_reports()

        xml_id = "account.report_invoice"
        if pos_sudo.config_id.is_rasma:
            xml_id = "account_custom.account_invoices_rasam"

        # Try to render directly with the XML ID
        try:
            pdf_content, content_type = request.env['ir.actions.report'].sudo()._render_qweb_pdf(xml_id, [pos_sudo.account_move.id])
        except Exception as e:
            # Fallback to search and render
            report = request.env['ir.actions.report'].sudo().search([('report_name', '=', xml_id)], limit=1)
            if not report:
                return request.not_found()
            pdf_content, content_type = request.env['ir.actions.report']._render_qweb_pdf(report.id, [pos_sudo.account_move.id])

        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', str(len(pdf_content))),
            ('Content-Disposition', content_disposition(f"{pos_sudo.name}.pdf"))
        ]
        return request.make_response(pdf_content, headers=headers)

class DownloadInvoiceReport(http.Controller):

    def get_export_mime_type(self, file_type):
        type_mapping = {
            "xlsx": "application/vnd.ms-excel",
            "pdf": "application/pdf",
            "xml": "application/xml",
            "xaf": "application/vnd.sun.xml.writer",
            "txt": "text/plain",
            "csv": "text/csv",
            "zip": "application/zip",
        }
        return type_mapping.get(file_type, False)

    @http.route(["/download/invoice/report"], type="http", auth="user", website=True)
    def action_proceed(self, filterby=None, invoice_tab="own", **kw):
        user = request.env.user
        data = {"partner_id": user.partner_id}
        report_obj = request.env["report.portal_invoice_customisations.invoice_report"]
        response = request.make_response(
            None,
            headers=[
                ("Content-Type", self.get_export_mime_type("xlsx")),
                ("Content-Disposition", content_disposition("Invoices.xlsx")),
            ],
        )
        if filterby == "all":
            move_types = ("out_invoice", "out_refund", "in_invoice", "in_refund", "out_receipt", "in_receipt")
        elif filterby == "bills":
            move_types = ("in_invoice", "in_refund")
        else:
            move_types = ("out_invoice", "out_refund")

        response.stream.write(report_obj.generate_xlsx_report(data, move_types, invoice_tab))
        return response

# Utility function to auto-create missing reports if needed
def create_missing_whatsapp_reports():
    env = request.env if hasattr(request, 'env') else http.request.env
    Report = env['ir.actions.report'].sudo()

    # For the first report
    report1 = Report.search([('report_name', '=', 'whatsapp_connector.pos_template_id')], limit=1)
    if not report1:
        Report.create({
            'name': 'POS Receipt',
            'model': 'pos.order',
            'report_type': 'qweb-pdf',
            'report_name': 'whatsapp_connector.pos_template_id',
            'report_file': 'whatsapp_connector.pos_template_id',
            'binding_model_id': env.ref('point_of_sale.model_pos_order').id,
            'binding_type': 'report',
        })

    # For the second report
    report2 = Report.search([('report_name', '=', 'whatsapp_connector.report_invoice_2')], limit=1)
    if not report2:
        Report.create({
            'name': 'POS Receipt Rasma',
            'model': 'pos.order',
            'report_type': 'qweb-pdf',
            'report_name': 'whatsapp_connector.report_invoice_2',
            'report_file': 'whatsapp_connector.report_invoice_2',
            'binding_model_id': env.ref('point_of_sale.model_pos_order').id,
            'binding_type': 'report',
        })

# Ensure this runs when the module loads
def post_init_hook(cr, registry):
    """Create WhatsApp connector reports if they don't exist."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    Report = env['ir.actions.report'].sudo()
    
    # For the first report
    report1 = Report.search([('report_name', '=', 'whatsapp_connector.pos_template_id')], limit=1)
    if not report1:
        Report.create({
            'name': 'POS Receipt',
            'model': 'pos.order',
            'report_type': 'qweb-pdf',
            'report_name': 'whatsapp_connector.pos_template_id',
            'report_file': 'whatsapp_connector.pos_template_id',
            'binding_model_id': env.ref('point_of_sale.model_pos_order').id,
            'binding_type': 'report',
        })

    # For the second report
    report2 = Report.search([('report_name', '=', 'whatsapp_connector.report_invoice_2')], limit=1)
    if not report2:
        Report.create({
            'name': 'POS Receipt Rasma',
            'model': 'pos.order',
            'report_type': 'qweb-pdf',
            'report_name': 'whatsapp_connector.report_invoice_2',
            'report_file': 'whatsapp_connector.report_invoice_2',
            'binding_model_id': env.ref('point_of_sale.model_pos_order').id,
            'binding_type': 'report',
        })
