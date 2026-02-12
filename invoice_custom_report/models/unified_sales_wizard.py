# unified_sales_wizard.py
from odoo import models, fields, api
from odoo.exceptions import UserError
import io
import base64
from datetime import datetime
import re

class UnifiedSalesWizard(models.TransientModel):
    _name = 'unified.sales.wizard'
    _description = 'تقرير مبيعات المنتجات بالوحدات الموحدة'

    date_from = fields.Date(string='من تاريخ', required=True)
    date_to = fields.Date(string='إلى تاريخ', required=True)
    company_ids = fields.Many2many(
        'res.company', 
        string='الشركات',
        required=True,
        default=lambda self: self._default_company_ids()
    )
    analytic_account_ids = fields.Many2many(
        'account.analytic.account',
        string='الحسابات التحليلية',
        help="اختر الحسابات التحليلية. اترك فارغاً ليشمل الكل."
    )
    product_template_ids = fields.Many2many(
        'product.template',
        string='المنتجات',
        help="اختر منتجات محددة. اترك فارغاً ليشمل الكل."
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

    def _process_kit_products(self, raw_results):
        """فك منتجات الـ KIT إلى مكوناتها"""
        processed_results = []
        
        for line in raw_results:
            # التحقق إذا كان المنتج KIT
            if line.get('is_kit'):
                # الحصول على مكونات الـ KIT من BOM
                bom_query = """
                SELECT 
                    pt.id as template_id,
                    pt.name as product_name,
                    pp.product_type as product_type,
                    pp.conversion_factor as conversion_factor,
                    mbl.product_qty as bom_quantity
                FROM mrp_bom mb
                INNER JOIN mrp_bom_line mbl ON mb.id = mbl.bom_id
                INNER JOIN product_product pp ON mbl.product_id = pp.id
                INNER JOIN product_template pt ON pp.product_tmpl_id = pt.id
                WHERE mb.product_tmpl_id = %s AND mb.type = 'phantom'
                """
                
                self.env.cr.execute(bom_query, (line['template_id'],))
                bom_components = self.env.cr.dictfetchall()
                
                if bom_components:
                    # فك الـ KIT إلى مكوناته
                    for component in bom_components:
                        # حساب الكمية المحولة للمكون
                        component_quantity = line['quantity'] * component['bom_quantity']
                        if component['product_type'] == 'liquid':
                            converted_quantity = component_quantity * component['conversion_factor']
                        else:
                            converted_quantity = component_quantity
                        
                        # توزيع السعر على المكونات
                        component_price_with_tax = line['price_with_tax'] / len(bom_components)
                        component_price_without_tax = line['price_without_tax'] / len(bom_components)
                        
                        processed_results.append({
                            'template_id': component['template_id'],
                            'product_name': component['product_name'],
                            'product_type': component['product_type'],
                            'conversion_factor': component['conversion_factor'],
                            'quantity': converted_quantity,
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

    def _get_report_data(self):
        """Get unified sales data grouped by product template with unit conversion"""
        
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
                
        if self.product_template_ids:
            template_ids = tuple(self.product_template_ids.ids)
            if len(template_ids) == 1:
                where_conditions.append("pt.id = %s")
                params.append(template_ids[0])
            else:
                where_conditions.append("pt.id IN %s")
                params.append(template_ids)
        
        where_clause = " AND ".join(where_conditions)
        
        # استعلام مفصل للحصول على كل السطور ثم التجميع يدوياً
        sql_query = f"""
        SELECT 
            pt.id as template_id,
            pt.name as product_name,
            pt.is_kit_report as is_kit,
            pp.product_type as product_type,
            pp.conversion_factor as conversion_factor,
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
        ORDER BY pt.name
        """
        
        self.env.cr.execute(sql_query, params)
        raw_results = self.env.cr.dictfetchall()
        
        # فك الـ KIT إلى مكوناتها
        processed_results = self._process_kit_products(raw_results)
        
        # التجميع يدوياً على مستوى الـ template
        aggregated_data = {}
        for line in processed_results:
            template_id = line['template_id']
            if template_id not in aggregated_data:
                aggregated_data[template_id] = {
                    'product_name': line['product_name'],
                    'product_type': line['product_type'],
                    'total_quantity': 0,
                    'total_without_tax': 0,
                    'total_with_tax': 0,
                    'refund_quantity': 0,
                    'refund_amount': 0,
                    'invoice_ids': set(),
                    'total_quantity_units': 0  # لحساب متوسط السعر
                }
            
            # تطبيق معامل التحويل على كل سطر قبل الجمع
            if line['product_type'] == 'liquid':
                converted_quantity = line['quantity'] * line['conversion_factor']
            else:
                converted_quantity = line['quantity']
            
            aggregated_data[template_id]['total_quantity'] += converted_quantity
            aggregated_data[template_id]['total_without_tax'] += line['price_without_tax']
            aggregated_data[template_id]['total_with_tax'] += line['price_with_tax']
            aggregated_data[template_id]['invoice_ids'].add(line['move_id'])
            aggregated_data[template_id]['total_quantity_units'] += line['quantity']  # الكمية الأصلية لحساب المتوسط
            
            if line['move_type'] == 'out_refund':
                aggregated_data[template_id]['refund_quantity'] += converted_quantity
                aggregated_data[template_id]['refund_amount'] += line['price_with_tax']
        
        # تحويل البيانات للصيغة النهائية
        results = []
        for template_id, data in aggregated_data.items():
            # حساب متوسط سعر الوحدة
            if data['total_quantity'] > 0:
                avg_unit_price = data['total_without_tax'] / data['total_quantity']
            else:
                avg_unit_price = 0
            
            results.append({
                'template_id': template_id,
                'product_name': data['product_name'],
                'product_type': data['product_type'],
                'converted_quantity': data['total_quantity'],
                'avg_unit_price': avg_unit_price,
                'total_without_tax': data['total_without_tax'],
                'total_with_tax': data['total_with_tax'],
                'invoice_count': len(data['invoice_ids']),
                'converted_refund_quantity': data['refund_quantity'],
                'refund_amount': data['refund_amount'],
                'net_quantity': data['total_quantity'] - data['refund_quantity'],
                'net_amount': data['total_with_tax'] - data['refund_amount'],
                'unit': 'لتر' if data['product_type'] == 'liquid' else 'قطعة'
            })
        
        return results

    def action_export_excel(self):
        """Export unified sales report as Excel"""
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
        """Generate Excel report for unified sales"""
        import xlsxwriter
        from odoo import fields
        from datetime import datetime
        
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Unified Sales Report')
        
        user_lang = self._get_user_language()
        
        if user_lang == 'ar':
            headers = [
                'اسم المنتج',
                'نوع المنتج',
                'الكمية الإجمالية',
                'الوحدة',
                'متوسط سعر الوحدة',
                'المجموع الإجمالي (بضريبة)',
                'المجموع الإجمالي (بدون ضريبة)',
                'عدد الفواتير',
                'كمية المرتجعات',
                'قيمة المرتجعات',
                'صافي الكمية',
                'صافي المبلغ'
            ]
            title = 'تقرير مبيعات المنتجات بالوحدات الموحدة'
            info_labels = {
                'companies': 'الشركات المحددة:',
                'date_from': 'من تاريخ:',
                'date_to': 'إلى تاريخ:',
                'records': 'عدد السجلات:',
                'report_date': 'تاريخ التقرير:',
                'stats': 'ملخص التقرير',
                'total_lines': 'إجمالي السجلات:',
                'total_with_tax': 'المجموع الكلي (بضريبة):',
                'total_without_tax': 'المجموع الكلي (بدون ضريبة):'
            }
        else:
            headers = [
                'Product Name',
                'Product Type',
                'Total Quantity',
                'Unit',
                'Average Unit Price',
                'Total Amount (With Tax)',
                'Total Amount (Without Tax)',
                'Invoice Count',
                'Refund Quantity',
                'Refund Amount',
                'Net Quantity',
                'Net Amount'
            ]
            title = 'Unified Product Sales Report'
            info_labels = {
                'companies': 'Selected Companies:',
                'date_from': 'Date From:',
                'date_to': 'Date To:',
                'records': 'Total Records:',
                'report_date': 'Report Date:',
                'stats': 'Report Summary',
                'total_lines': 'Total Lines:',
                'total_with_tax': 'Total Amount (With Tax):',
                'total_without_tax': 'Total Amount (Without Tax):'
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
        text_format = workbook.add_format({'border': 1})
        info_format = workbook.add_format({'bold': True, 'font_color': '#2c3e50'})
        stats_header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#34495e',
            'font_color': 'white',
            'border': 1
        })
        
        # العنوان
        worksheet.merge_range('A1:L1', title, title_format)
        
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
        for row, line in enumerate(report_data, 10):
            product_name = self._extract_translated_text(line['product_name'])
            
            worksheet.write(row, 0, self._clean_text(product_name or ''), text_format)
            
            # نوع المنتج
            if user_lang == 'ar':
                product_type = 'زيت/سائل' if line['product_type'] == 'liquid' else 'قطعة/جهاز'
            else:
                product_type = line['product_type']
            worksheet.write(row, 1, product_type, text_format)
            
            worksheet.write(row, 2, line['converted_quantity'] or 0, number_format)
            worksheet.write(row, 3, line['unit'], text_format)
            worksheet.write(row, 4, line['avg_unit_price'] or 0, number_format)
            worksheet.write(row, 5, line['total_with_tax'] or 0, number_format)
            worksheet.write(row, 6, line['total_without_tax'] or 0, number_format)
            worksheet.write(row, 7, line['invoice_count'] or 0, text_format)
            worksheet.write(row, 8, line['converted_refund_quantity'] or 0, number_format)
            worksheet.write(row, 9, line['refund_amount'] or 0, number_format)
            worksheet.write(row, 10, line['net_quantity'] or 0, number_format)
            worksheet.write(row, 11, line['net_amount'] or 0, number_format)
        
        # تعديل عرض الأعمدة
        worksheet.set_column('A:A', 30)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:D', 10)
        worksheet.set_column('E:E', 18)
        worksheet.set_column('F:G', 18)
        worksheet.set_column('H:H', 12)
        worksheet.set_column('I:J', 15)
        worksheet.set_column('K:L', 15)
        
        # إضافة ملخص التقرير
        last_row = len(report_data) + 10
        stats_row = last_row + 2
        
        # حساب الإحصائيات
        total_with_tax = sum(line['total_with_tax'] for line in report_data)
        total_without_tax = sum(line['total_without_tax'] for line in report_data)
        
        # عنوان الملخص
        worksheet.merge_range(f'A{stats_row}:L{stats_row}', info_labels['stats'], stats_header_format)
        
        # بيانات الملخص
        if user_lang == 'ar':
            summary_data = [
                [info_labels['total_lines'], len(report_data)],
                [info_labels['total_with_tax'], total_with_tax],
                [info_labels['total_without_tax'], total_without_tax]
            ]
        else:
            summary_data = [
                [info_labels['total_lines'], len(report_data)],
                [info_labels['total_with_tax'], total_with_tax],
                [info_labels['total_without_tax'], total_without_tax]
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
        filename = f"unified_sales_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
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