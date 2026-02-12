# product_summary_wizard.py
from odoo import models, fields, api
from odoo.exceptions import UserError
import io
import base64
from datetime import datetime
import re

class ProductSummaryWizard(models.TransientModel):
    _name = 'product.summary.wizard'
    _description = 'Product Sales Summary Report'

    date_from = fields.Date(string='From', required=True)
    date_to = fields.Date(string='To', required=True)
    company_ids = fields.Many2many(
        'res.company', 
        string='Companies',
        required=True,
        default=lambda self: self._default_company_ids()
    )
    analytic_account_ids = fields.Many2many(
        'account.analytic.account',
        string='Analytic Accounts',
        help="Select analytic accounts. Leave empty to include all."
    )
    product_ids = fields.Many2many(
        'product.product',
        string='Products',
        help="Select specific products. Leave empty to include all."
    )

    @api.model
    def _default_company_ids(self):
        return self.env.user.company_ids

    def _get_user_language(self):
        """Get current user's language"""
        user_lang = self.env.user.lang or 'en_US'
        if user_lang.startswith('ar'):
            return 'ar'
        elif user_lang.startswith('en'):
            return 'en'
        else:
            return 'en'

    def _extract_translated_text(self, text_dict, preferred_lang=None):
        """Extract translated text based on user language"""
        if not text_dict:
            return ""
        
        if isinstance(text_dict, str):
            return text_dict
            
        if isinstance(text_dict, dict):
            if preferred_lang is None:
                preferred_lang = self._get_user_language()
            
            if preferred_lang == 'ar':
                lang_priority = ['ar_001', 'ar', 'en_US', 'en']
            else:
                lang_priority = ['en_US', 'en', 'ar_001', 'ar']
            
            for lang in lang_priority:
                if lang in text_dict and text_dict[lang]:
                    return text_dict[lang]
            
            for value in text_dict.values():
                if value:
                    return value
        
        return str(text_dict)

    def _clean_text(self, text):
        """Clean text from non-printable characters"""
        if not text:
            return ""
        
        if isinstance(text, dict):
            text = self._extract_translated_text(text)
        
        cleaned = re.sub(r'[^\x20-\x7E\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', '', str(text))
        return cleaned.strip()

    def _get_report_data(self):
        """Get product summary data grouped by product.product مع معالجة KIT صحيحة"""
        
        where_conditions = [
            "am.state = 'posted'",
            "am.move_type IN ('out_invoice', 'out_refund')"
        ]
        params = []
        
        if self.date_from:
            where_conditions.append("am.invoice_date >= %s")
            params.append(self.date_from)
        
        if self.date_to:
            where_conditions.append("am.invoice_date <= %s")
            params.append(self.date_to)
        
        if self.company_ids:
            company_ids = tuple(self.company_ids.ids)
            if len(company_ids) == 1:
                where_conditions.append("am.company_id = %s")
                params.append(company_ids[0])
            else:
                where_conditions.append("am.company_id IN %s")
                params.append(company_ids)
        
        if self.analytic_account_ids:
            analytic_ids = tuple(self.analytic_account_ids.ids)
            if len(analytic_ids) == 1:
                where_conditions.append("aml.analytic_account_id = %s")
                params.append(analytic_ids[0])
            else:
                where_conditions.append("aml.analytic_account_id IN %s")
                params.append(analytic_ids)
                
        if self.product_ids:
            product_ids = tuple(self.product_ids.ids)
            if len(product_ids) == 1:
                where_conditions.append("aml.product_id = %s")
                params.append(product_ids[0])
            else:
                where_conditions.append("aml.product_id IN %s")
                params.append(product_ids)
        
        where_clause = " AND ".join(where_conditions)
        
        # استعلام أساسي للحصول على البيانات الخام
        sql_query = f"""
        SELECT 
            aml.id as line_id,
            pp.id as product_id,
            pp.default_code as internal_reference,
            pt.name as product_name,
            pt.is_kit_report as is_kit,
            pt.id as template_id,
            aml.quantity as quantity,
            aml.price_subtotal as price_without_tax,
            aml.price_total as price_with_tax,
            am.move_type as move_type,
            am.id as move_id
        FROM account_move_line aml
        INNER JOIN account_move am ON aml.move_id = am.id
        INNER JOIN product_product pp ON aml.product_id = pp.id
        INNER JOIN product_template pt ON pp.product_tmpl_id = pt.id
        WHERE {where_clause}
        ORDER BY pp.default_code, pt.name
        """
        
        self.env.cr.execute(sql_query, params)
        raw_results = self.env.cr.dictfetchall()
        
        # معالجة الـ KIT بشكل صحيح
        processed_results = self._process_kit_products(raw_results)
        
        # التجميع النهائي على مستوى product.product
        aggregated_data = {}
        for line in processed_results:
            product_id = line['product_id']
            if product_id not in aggregated_data:
                aggregated_data[product_id] = {
                    'product_id': product_id,
                    'internal_reference': line['internal_reference'],
                    'product_name': line['product_name'],
                    'total_quantity': 0,
                    'total_without_tax': 0,
                    'total_with_tax': 0,
                    'invoice_count': set(),
                    'refund_quantity': 0,
                    'refund_amount': 0,
                    'total_quantity_for_avg': 0  # لحساب متوسط السعر
                }
            
            aggregated_data[product_id]['total_quantity'] += line['quantity']
            aggregated_data[product_id]['total_without_tax'] += line['price_without_tax']
            aggregated_data[product_id]['total_with_tax'] += line['price_with_tax']
            aggregated_data[product_id]['invoice_count'].add(line['move_id'])
            aggregated_data[product_id]['total_quantity_for_avg'] += line['quantity']
            
            if line['move_type'] == 'out_refund':
                aggregated_data[product_id]['refund_quantity'] += line['quantity']
                aggregated_data[product_id]['refund_amount'] += line['price_with_tax']
        
        # تحويل البيانات للصيغة النهائية
        results = []
        for product_id, data in aggregated_data.items():
            # حساب متوسط سعر الوحدة
            if data['total_quantity_for_avg'] > 0:
                avg_unit_price = data['total_without_tax'] / data['total_quantity_for_avg']
            else:
                avg_unit_price = 0
            
            results.append({
                'product_id': product_id,
                'internal_reference': data['internal_reference'],
                'product_name': data['product_name'],
                'total_quantity': data['total_quantity'],
                'avg_unit_price': avg_unit_price,
                'total_without_tax': data['total_without_tax'],
                'total_with_tax': data['total_with_tax'],
                'invoice_count': len(data['invoice_count']),
                'refund_quantity': data['refund_quantity'],
                'refund_amount': data['refund_amount']
            })
        
        return results

    def _process_kit_products(self, raw_results):
        """معالجة منتجات الـ KIT بشكل صحيح لمنع التكرار"""
        processed_results = []
        
        for line in raw_results:
            # إذا كان المنتج KIT، نبحث عن مكوناته
            if line['is_kit']:
                bom_components = self._get_kit_components(line['template_id'])
                
                if bom_components:
                    # فك الـ KIT إلى مكوناته
                    kit_quantity = line['quantity']
                    kit_total_price_with_tax = line['price_with_tax']
                    kit_total_price_without_tax = line['price_without_tax']
                    
                    # حساب إجمالي سعر المكونات لتوزيع السعر بشكل متناسب
                    total_component_price = sum(
                        comp['component_price'] * comp['bom_quantity'] 
                        for comp in bom_components
                    )
                    
                    for component in bom_components:
                        # حساب كمية المكون
                        component_quantity = kit_quantity * component['bom_quantity']
                        
                        # توزيع السعر بشكل متناسب مع سعر المكون
                        if total_component_price > 0:
                            price_ratio = (component['component_price'] * component['bom_quantity']) / total_component_price
                            component_price_with_tax = kit_total_price_with_tax * price_ratio
                            component_price_without_tax = kit_total_price_without_tax * price_ratio
                        else:
                            component_price_with_tax = kit_total_price_with_tax / len(bom_components)
                            component_price_without_tax = kit_total_price_without_tax / len(bom_components)
                        
                        processed_results.append({
                            'product_id': component['product_id'],
                            'internal_reference': component['component_code'],
                            'product_name': component['component_name'],
                            'quantity': component_quantity,
                            'price_without_tax': component_price_without_tax,
                            'price_with_tax': component_price_with_tax,
                            'move_type': line['move_type'],
                            'move_id': line['move_id']
                        })
                else:
                    # إذا لم توجد مكونات، نضيف الـ KIT كما هو
                    processed_results.append(line)
            else:
                # إذا كان منتج عادي، نضيفه كما هو
                processed_results.append(line)
        
        return processed_results

    def _get_kit_components(self, template_id):
        """الحصول على مكونات الـ KIT"""
        bom_query = """
        SELECT 
            pp.id as product_id,
            pp.default_code as component_code,
            pt.name as component_name,
            mbl.product_qty as bom_quantity,
            pt.list_price as component_price
        FROM mrp_bom mb
        INNER JOIN mrp_bom_line mbl ON mb.id = mbl.bom_id
        INNER JOIN product_product pp ON mbl.product_id = pp.id
        INNER JOIN product_template pt ON pp.product_tmpl_id = pt.id
        WHERE mb.product_tmpl_id = %s AND mb.type = 'phantom'
        """
        
        self.env.cr.execute(bom_query, (template_id,))
        return self.env.cr.dictfetchall()

    def action_export_excel(self):
        """Export product summary report as Excel"""
        try:
            if not self.company_ids:
                user_lang = self._get_user_language()
                if user_lang == 'ar':
                    raise UserError("يجب اختيار شركة واحدة على الأقل.")
                else:
                    raise UserError("At least one company must be selected.")
            
            report_data = self._get_report_data()
            
            if not report_data:
                user_lang = self._get_user_language()
                if user_lang == 'ar':
                    raise UserError("لا توجد بيانات متاحة للتقرير بناءً على معايير التصفية المحددة.")
                else:
                    raise UserError("No data available for the report based on the selected filters.")
            
            return self._generate_excel_report(report_data)
            
        except Exception as e:
            raise UserError(f"Error exporting report: {str(e)}")

    def _generate_excel_report(self, report_data):
        """Generate Excel report for product summary"""
        import xlsxwriter
        from odoo import fields
        from datetime import datetime
        
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Product Sales Summary')
        
        user_lang = self._get_user_language()
        
        if user_lang == 'ar':
            headers = [
                'المرجع الداخلي',
                'اسم المنتج', 
                'الكمية الإجمالية',
                'متوسط سعر الوحدة (بدون ضريبة)',
                'المجموع الإجمالي (بدون ضريبة)',
                'المجموع الإجمالي (بضريبة)',
                'عدد الفواتير',
                'كمية المرتجعات',
                'قيمة المرتجعات'
            ]
            title = 'تقرير إجمالي مبيعات المنتجات'
            info_labels = {
                'companies': 'الشركات المحددة:',
                'date_from': 'من تاريخ:',
                'date_to': 'إلى تاريخ:',
                'records': 'عدد السجلات:',
                'report_date': 'تاريخ التقرير:',
                'stats': 'ملخص التقرير',
                'total_lines': 'إجمالي السجلات:',
                'total_quantity': 'إجمالي الكمية:',
                'total_with_tax': 'المجموع الكلي (بضريبة):',
                'total_without_tax': 'المجموع الكلي (بدون ضريبة):',
                'total_refunds': 'إجمالي المرتجعات:'
            }
        else:
            headers = [
                'Internal Reference',
                'Product Name', 
                'Total Quantity',
                'Average Unit Price (Without Tax)',
                'Total Amount (Without Tax)',
                'Total Amount (With Tax)',
                'Invoice Count',
                'Refund Quantity',
                'Refund Amount'
            ]
            title = 'Product Sales Summary Report'
            info_labels = {
                'companies': 'Selected Companies:',
                'date_from': 'Date From:',
                'date_to': 'Date To:',
                'records': 'Total Records:',
                'report_date': 'Report Date:',
                'stats': 'Report Summary',
                'total_lines': 'Total Lines:',
                'total_quantity': 'Total Quantity:',
                'total_with_tax': 'Total Amount (With Tax):',
                'total_without_tax': 'Total Amount (Without Tax):',
                'total_refunds': 'Total Refunds:'
            }
        
        # التنسيقات
        header_format = workbook.add_format({
            'bold': True, 
            'bg_color': '#2c3e50',
            'font_color': 'white',
            'border': 1,
            'align': 'center'
        })
        
        number_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        title_format = workbook.add_format({'bold': True, 'font_size': 16, 'align': 'center'})
        info_format = workbook.add_format({'bold': True, 'font_color': '#2c3e50'})
        stats_header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#34495e',
            'font_color': 'white',
            'border': 1
        })
        
        # العنوان
        worksheet.merge_range('A1:I1', title, title_format)
        
        # معلومات التقرير
        current_date = fields.Datetime.context_timestamp(self, datetime.now()).strftime('%Y-%m-%d %H:%M:%S')
        company_names = ", ".join([company.name for company in self.company_ids])
        
        worksheet.write('A3', info_labels['companies'], info_format)
        worksheet.write('B3', company_names)
        worksheet.write('A4', info_labels['date_from'], info_format)
        worksheet.write('B4', self.date_from.strftime('%Y-%m-%d'))
        worksheet.write('A5', info_labels['date_to'], info_format)
        worksheet.write('B5', self.date_to.strftime('%Y-%m-%d'))
        worksheet.write('A6', info_labels['records'], info_format)
        worksheet.write('B6', len(report_data))
        worksheet.write('A7', info_labels['report_date'], info_format)
        worksheet.write('B7', current_date)
        
        # الرؤوس
        for col, header in enumerate(headers):
            worksheet.write(9, col, header, header_format)
        
        # البيانات
        product_ids_dict = {}
        for row, line in enumerate(report_data, 10):
            internal_ref = self._extract_translated_text(line['internal_reference'])
            
            # استخدام نفس طريقة استرجاع اسم المنتج كما في التقرير السابق
            product_id = line['product_id']
            if product_id not in product_ids_dict:
                product_obj = self.env['product.product'].browse(product_id)
                product_ids_dict[product_id] = product_obj
            else:
                product_obj = product_ids_dict[product_id]
            
            product_name = self.env['product.template'].with_context(lang=self.env.user.lang).get_product_name_with_variant(product_obj)
            
            worksheet.write(row, 0, self._clean_text(internal_ref or ''))
            worksheet.write(row, 1, self._clean_text(product_name or ''))
            worksheet.write(row, 2, line['total_quantity'] or 0, number_format)
            worksheet.write(row, 3, line['avg_unit_price'] or 0, number_format)
            worksheet.write(row, 4, line['total_without_tax'] or 0, number_format)
            worksheet.write(row, 5, line['total_with_tax'] or 0, number_format)
            worksheet.write(row, 6, line['invoice_count'] or 0)
            worksheet.write(row, 7, line['refund_quantity'] or 0, number_format)
            worksheet.write(row, 8, line['refund_amount'] or 0, number_format)
        
        # تعديل عرض الأعمدة
        worksheet.set_column('A:A', 20)
        worksheet.set_column('B:B', 35)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:F', 18)
        worksheet.set_column('G:G', 12)
        worksheet.set_column('H:I', 15)
        
        # إضافة ملخص التقرير
        last_row = len(report_data) + 10
        stats_row = last_row + 2
        
        # حساب الإحصائيات
        total_with_tax = sum(line['total_with_tax'] for line in report_data)
        total_without_tax = sum(line['total_without_tax'] for line in report_data)
        total_quantity = sum(line['total_quantity'] for line in report_data)
        total_refund_amount = sum(line['refund_amount'] for line in report_data)
        
        # عنوان الملخص
        worksheet.merge_range(f'A{stats_row}:I{stats_row}', info_labels['stats'], stats_header_format)
        
        # بيانات الملخص
        if user_lang == 'ar':
            summary_data = [
                [info_labels['total_lines'], len(report_data)],
                [info_labels['total_quantity'], total_quantity],
                [info_labels['total_with_tax'], total_with_tax],
                [info_labels['total_without_tax'], total_without_tax],
                [info_labels['total_refunds'], total_refund_amount]
            ]
        else:
            summary_data = [
                [info_labels['total_lines'], len(report_data)],
                [info_labels['total_quantity'], total_quantity],
                [info_labels['total_with_tax'], total_with_tax],
                [info_labels['total_without_tax'], total_without_tax],
                [info_labels['total_refunds'], total_refund_amount]
            ]
        
        for i, (label, value) in enumerate(summary_data):
            worksheet.write(stats_row + i + 1, 0, label, info_format)
            if isinstance(value, (int, float)):
                worksheet.write(stats_row + i + 1, 1, value, number_format)
            else:
                worksheet.write(stats_row + i + 1, 1, value)
        
        workbook.close()
        output.seek(0)
        
        excel_file = base64.b64encode(output.read())
        filename = f"product_sales_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'datas': excel_file,
            'res_model': self._name,
            'res_id': self.id
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }