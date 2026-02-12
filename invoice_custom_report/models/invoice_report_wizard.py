# invoice_report_wizard.py
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
import io
import base64
from datetime import datetime
import re

class InvoiceReportWizard(models.TransientModel):
    _name = 'invoice.report.wizard'
    _description = 'Invoice Report Wizard'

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
    only_selected_products = fields.Boolean(string='Only Selected Products', default=False)
    product_ids = fields.Many2many(
        'product.product',
        string='Products',
        help="Select specific products. Leave empty to include all."
    )

    @api.model
    def _default_company_ids(self):
        """الشركات المتاحة للمستخدم الحالي"""
        return self.env.user.company_ids

    @api.constrains('company_ids')
    def _check_company_ids(self):
        """التأكد من أن المستخدم لديه صلاحية على الشركات المحددة"""
        for record in self:
            if record.company_ids:
                user_companies = self.env.user.company_ids
                invalid_companies = record.company_ids - user_companies
                if invalid_companies:
                    raise ValidationError(
                        f"You don't have access to companies: {', '.join(invalid_companies.mapped('name'))}"
                    )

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

    def _execute_sql_report(self):
        """Execute SQL query to get sales invoices data only"""
        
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
        
        # فلتر الشركات الإجباري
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
        
        # ⚠️ التصحيح: المرتجعات تكون سالبة
        sql_query = f"""
        SELECT 
            am.invoice_date as invoice_date,
            am.name as invoice_number,
            aj.name as journal_name,
            aj.code as journal_code,
            rc.name as company_name,
            rc.id as company_id,
            
            pt.is_kit_report as is_kit,
            pp.default_code as internal_reference,
            pt.name as product_name,
            pp.id as product_id,
            
            -- ✅ التصحيح: الكمية سالبة للمرتجعات
            CASE 
                WHEN am.move_type = 'out_refund' THEN -aml.quantity
                ELSE aml.quantity
            END as quantity,
            
            -- ✅ التصحيح: الأسعار والمجاميع سالبة للمرتجعات
            CASE 
                WHEN am.move_type = 'out_refund' THEN -aml.price_subtotal
                ELSE aml.price_subtotal
            END as price_without_tax,
            
            CASE 
                WHEN am.move_type = 'out_refund' THEN -aml.price_total
                ELSE aml.price_total
            END as price_with_tax,
            
            -- ✅ سعر الوحدة يبقى موجب لكن الكمية سالبة
            CASE 
                WHEN am.move_type = 'out_refund' THEN -(aml.price_subtotal / NULLIF(aml.quantity, 0))
                ELSE (aml.price_subtotal / NULLIF(aml.quantity, 0))
            END as unit_price_without_tax,
            
            aa.name as analytic_account_name,
            pt.id as product_template_id,
            am.move_type as move_type,
            
            aml.combo_parent_product_id as combo_parent_product_id,
            ptp.name as combo_parent_product_name,
            ap.name as parent_name,
            sec.name as sector_name,
            br.name as brand_name
            
        FROM account_move_line aml
        INNER JOIN account_move am ON aml.move_id = am.id
        INNER JOIN account_journal aj ON am.journal_id = aj.id
        INNER JOIN res_company rc ON am.company_id = rc.id
        INNER JOIN product_product pp ON aml.product_id = pp.id
        INNER JOIN product_template pt ON pp.product_tmpl_id = pt.id
        LEFT JOIN account_analytic_account aa ON aml.analytic_account_id = aa.id
        LEFT JOIN account_analytic_parent ap ON aa.parent_id = ap.id
        LEFT JOIN account_analytic_sector sec ON aa.sector_id = sec.id
        LEFT JOIN account_analytic_brand br ON aa.brand_id = br.id
        LEFT JOIN product_product ppp ON aml.combo_parent_product_id = ppp.id
        LEFT JOIN product_template ptp ON ppp.product_tmpl_id = ptp.id
        
        WHERE {where_clause}
        ORDER BY rc.name, am.invoice_date, am.name
        """
        
        self.env.cr.execute(sql_query, params)
        results = self.env.cr.dictfetchall()
        
        return results

    def _process_kit_products_sql(self, normal_lines):
        """Process KIT products using separate SQL"""
        
        kit_products = [line for line in normal_lines if line['is_kit']]
        if not kit_products:
            return normal_lines
        
        kit_results = []
        
        for kit_line in kit_products:
            bom_query = """
            SELECT 
                pp.id as product_id,
                mb.product_id as component_product_id,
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
            
            self.env.cr.execute(bom_query, (kit_line['product_template_id'],))
            bom_components = self.env.cr.dictfetchall()
            
            if not bom_components:
                kit_results.append(kit_line)
                continue
            
            # ✅ الحفاظ على إشارة الكمية (سالبة للمرتجعات)
            kit_quantity = kit_line['quantity']
            kit_total_price = kit_line['price_with_tax']
            total_component_price = sum(comp['component_price'] * comp['bom_quantity'] for comp in bom_components)
            
            for component in bom_components:
                # ✅ الكمية تحافظ على الإشارة (سالبة للمرتجعات)
                component_quantity = component['bom_quantity'] * kit_quantity
                
                if total_component_price > 0:
                    component_price_ratio = (component['component_price'] * component['bom_quantity']) / total_component_price
                    # ✅ السعر يحافظ على الإشارة (سالبة للمرتجعات)
                    component_price_with_tax = kit_total_price * component_price_ratio
                    component_price_without_tax = component_price_with_tax / 1.15
                else:
                    component_price_with_tax = 0
                    component_price_without_tax = 0
                
                component_name = self._extract_translated_text(component['component_name'])
                component_code = self._extract_translated_text(component['component_code'])
                kit_parent_name = self._extract_translated_text(kit_line['product_name'])
                analytic_name = self._extract_translated_text(kit_line['analytic_account_name'])
                parent_name = self._extract_translated_text(kit_line['parent_name'])
                sector_name = self._extract_translated_text(kit_line['sector_name'])
                brand_name = self._extract_translated_text(kit_line['brand_name'])
                journal_name = self._extract_translated_text(kit_line['journal_name'])
                company_name = self._extract_translated_text(kit_line['company_name'])
                
                # ✅ حساب سعر الوحدة مع مراعاة الإشارة
                if component_quantity != 0:
                    unit_price = component_price_without_tax / component_quantity
                else:
                    unit_price = 0
                
                kit_results.append({
                    'product_id': component['product_id'],
                    'invoice_date': kit_line['invoice_date'],
                    'invoice_number': kit_line['invoice_number'],
                    'journal_name': journal_name,
                    'journal_code': kit_line.get('journal_code', ''),
                    'company_name': company_name,
                    'company_id': kit_line.get('company_id'),
                    'internal_reference': component_code,
                    'product_name': component_name,
                    'quantity': component_quantity,  # ✅ قد تكون سالبة
                    'price_without_tax': component_price_without_tax,  # ✅ قد تكون سالبة
                    'price_with_tax': component_price_with_tax,  # ✅ قد تكون سالبة
                    'unit_price_without_tax': unit_price,  # ✅ يحسب مع مراعاة الإشارة
                    'analytic_account_name': analytic_name,
                    'parent_name': parent_name,
                    'sector_name': sector_name,
                    'brand_name': brand_name,
                    'product_type': 'Kit Component',
                    'kit_parent_name': kit_parent_name,
                    'is_kit_component': True,
                    'move_type': kit_line['move_type'],
                    'combo_parent_product_id': None,
                    'combo_parent_product_name': None,
                })
        
        final_lines = [line for line in normal_lines if not line['is_kit']]
        final_lines.extend(kit_results)
        
        return final_lines

    def _get_report_data_sql(self):
        """Get report data using pure SQL"""
        
        base_data = self._execute_sql_report()
        processed_data = self._process_kit_products_sql(base_data)
        product_ids_dict = {}
        cleaned_data = []
        
        for line in processed_data:
            if line.get('product_id') not in product_ids_dict:
                product_id = self.env['product.product'].browse(line['product_id'])
                product_ids_dict[line['product_id']] = product_id
            else:
                product_id = product_ids_dict[line['product_id']]
            
            product_name = self.env['product.template'].with_context(lang=self.env.user.lang).get_product_name_with_variant(product_id)
            invoice_number = self._extract_translated_text(line['invoice_number'])
            journal_name = self._extract_translated_text(line['journal_name'])
            company_name = self._extract_translated_text(line['company_name'])
            parent_name = self._extract_translated_text(line.get('parent_name', ''))
            sector_name = self._extract_translated_text(line.get('sector_name', ''))
            brand_name = self._extract_translated_text(line.get('brand_name', ''))
            internal_reference = self._extract_translated_text(line['internal_reference'])
            analytic_account_name = self._extract_translated_text(line['analytic_account_name'])
            kit_parent_name = self._extract_translated_text(line.get('kit_parent_name', ''))
            
            # New combo_parent_name logic
            if line.get('combo_parent_product_id'):
                combo_parent_name = self._extract_translated_text(line.get('combo_parent_product_name', ''))
            elif line.get('is_kit_component', False):
                combo_parent_name = kit_parent_name
            else:
                combo_parent_name = product_name
            
            user_lang = self._get_user_language()
            if user_lang == 'ar':
                move_type = 'مرتجع مبيعات' if line['move_type'] == 'out_refund' else 'فاتورة مبيعات'
                if line.get('combo_parent_product_id'):
                    product_type = 'منتج كومبو'
                else:
                    product_type = 'مكون كيت' if line.get('is_kit_component', False) else 'منتج عادي'
            else:
                move_type = 'Sales Refund' if line['move_type'] == 'out_refund' else 'Sales Invoice'
                if line.get('combo_parent_product_id'):
                    product_type = 'Combo Product'
                else:
                    product_type = 'Kit Component' if line.get('is_kit_component', False) else 'Normal Product'
            
            # ✅ إرجاع البيانات كما هي مع إشاراتها (سالبة للمرتجعات)
            cleaned_data.append({
                'invoice_date': line['invoice_date'].strftime('%Y-%m-%d') if line['invoice_date'] else '',
                'invoice_number': self._clean_text(invoice_number or ''),
                'journal_name': self._clean_text(journal_name or ''),
                'journal_code': line.get('journal_code', ''),
                'company_name': self._clean_text(company_name or ''),
                'company_id': line.get('company_id'),
                'internal_reference': self._clean_text(internal_reference or ''),
                'product_name': self._clean_text(product_name or ''),
                'combo_parent_name': self._clean_text(combo_parent_name or ''),
                'quantity': line['quantity'] or 0,  # ✅ قد تكون سالبة
                'price_unit_without_tax': line['unit_price_without_tax'] or 0,  # ✅ قد تكون سالبة
                'price_subtotal': line['price_with_tax'] or 0,  # ✅ قد تكون سالبة
                'price_subtotal_without_tax': line['price_without_tax'] or 0,  # ✅ قد تكون سالبة
                'analytic_account_name': self._clean_text(analytic_account_name or 'All'),
                'parent_name': self._clean_text(parent_name or ''),
                'sector_name': self._clean_text(sector_name or ''),
                'brand_name': self._clean_text(brand_name or ''),
                'product_type': product_type,
                'kit_product_name': self._clean_text(kit_parent_name),
                'is_kit_component': line.get('is_kit_component', False),
                'move_type': move_type,
                'is_refund': line['move_type'] == 'out_refund'  # ✅ علامة للمرتجعات
            })
        
        return cleaned_data

    def action_export_excel(self):
        """Export report as Excel file using SQL"""
        try:
            # التحقق من الحقول الإجبارية
            if not self.company_ids:
                user_lang = self._get_user_language()
                if user_lang == 'ar':
                    raise UserError("يجب اختيار شركة واحدة على الأقل.")
                else:
                    raise UserError("At least one company must be selected.")
            
            report_data = self._get_report_data_sql()
            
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
        """Generate Excel report from SQL data"""
        import xlsxwriter
        from odoo import fields
        from datetime import datetime
        
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Sales Invoice Report')
        
        user_lang = self._get_user_language()
        
        if user_lang == 'ar':
            headers = [
                'تاريخ الفاتورة',
                'رقم الفاتورة', 
                'قيد اليومية',
                'كود القيد',
                'اسم الشركة',
                'المرجع الداخلي',
                'اسم المنتج',
                'المنتج الأصلي/الكيت',
                'الكمية', 
                'سعر الوحدة (بدون ضريبة)', 
                'المجموع (بضريبة)', 
                'المجموع (بدون ضريبة)', 
                'الحساب التحليلي',
                'العلامة التجارية',
                'القطاع',
                'الأب',
                'نوع المنتج',
                'نوع الفاتورة'
            ]
            title = 'تقرير فواتير المبيعات'
            info_labels = {
                'companies': 'الشركات المحددة:',
                'date_from': 'من تاريخ:',
                'date_to': 'إلى تاريخ:',
                'records': 'عدد السجلات:',
                'stats': 'إحصائيات التقرير',
                'report_date': 'تاريخ التقرير:',
                'total_invoices': 'عدد الفواتير:',
                'total_refunds': 'عدد المرتجعات:',
                'total_quantity': 'إجمالي الكمية:',
                'total_with_tax': 'المجموع الكلي (بضريبة):',
                'total_without_tax': 'المجموع الكلي (بدون ضريبة):',
                'net_total': 'الصافي الإجمالي:'
            }
        else:
            headers = [
                'Invoice Date',
                'Invoice Number', 
                'Journal Entry',
                'Journal Code',
                'Company Name',
                'Internal Reference',
                'Product Name',
                'Original/Kit Product',
                'Quantity', 
                'Unit Price (Without Tax)', 
                'Subtotal (With Tax)', 
                'Subtotal (Without Tax)', 
                'Analytic Account',
                'Brand',
                'Sector',
                'Parent',
                'Product Type',
                'Invoice Type'
            ]
            title = 'Sales Invoice Report'
            info_labels = {
                'companies': 'Selected Companies:',
                'date_from': 'Date From:',
                'date_to': 'Date To:',
                'records': 'Total Records:',
                'stats': 'Report Statistics',
                'report_date': 'Report Date:',
                'total_invoices': 'Total Invoices:',
                'total_refunds': 'Total Refunds:',
                'total_quantity': 'Total Quantity:',
                'total_with_tax': 'Total Amount (With Tax):',
                'total_without_tax': 'Total Amount (Without Tax):',
                'net_total': 'Net Total:'
            }
        
        header_format = workbook.add_format({
            'bold': True, 
            'bg_color': '#2c3e50',
            'font_color': 'white',
            'border': 1,
            'align': 'center'
        })
        number_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        negative_format = workbook.add_format({'num_format': '#,##0.00', 'font_color': '#FF0000', 'border': 1})
        date_format = workbook.add_format({'num_format': 'yyyy-mm-dd', 'border': 1})
        kit_format = workbook.add_format({'bg_color': '#FFF2CC', 'border': 1})
        title_format = workbook.add_format({'bold': True, 'font_size': 16, 'align': 'center'})
        info_format = workbook.add_format({'bold': True, 'font_color': '#2c3e50'})
        refund_row_format = workbook.add_format({'bg_color': '#FFEBEE', 'border': 1})
        
        worksheet.merge_range('A1:O1', title, title_format)
        
        current_date = fields.Datetime.context_timestamp(self, datetime.now()).strftime('%Y-%m-%d %H:%M:%S')
        
        # عرض الشركات المحددة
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
        
        for col, header in enumerate(headers):
            worksheet.write(8, col, header, header_format)
        
        # ✅ كتابة البيانات مع تنسيق المرتجعات
        for row, line in enumerate(report_data, 9):
            # تحديد التنسيق بناءً على نوع الفاتورة
            is_refund = line.get('is_refund', False)
            row_format = refund_row_format if is_refund else kit_format if line.get('is_kit_component', False) else None
            
            # تنسيق الأرقام: سالب للمرتجعات
            qty_format = negative_format if line['quantity'] < 0 else number_format
            unit_price_format = negative_format if line['price_unit_without_tax'] < 0 else number_format
            subtotal_tax_format = negative_format if line['price_subtotal'] < 0 else number_format
            subtotal_no_tax_format = negative_format if line['price_subtotal_without_tax'] < 0 else number_format
            
            # كتابة الخلايا مع التنسيق المناسب
            if row_format:
                worksheet.write(row, 0, line['invoice_date'], date_format)
                worksheet.write(row, 1, line['invoice_number'], row_format)
                worksheet.write(row, 2, line['journal_name'], row_format)
                worksheet.write(row, 3, line.get('journal_code', ''), row_format)
                worksheet.write(row, 4, line['company_name'], row_format)
                worksheet.write(row, 5, line['internal_reference'], row_format)
                worksheet.write(row, 6, line['product_name'], row_format)
                worksheet.write(row, 7, line['combo_parent_name'], row_format)
                worksheet.write(row, 8, line['quantity'], qty_format)
                worksheet.write(row, 9, line['price_unit_without_tax'], unit_price_format)
                worksheet.write(row, 10, line['price_subtotal'], subtotal_tax_format)
                worksheet.write(row, 11, line['price_subtotal_without_tax'], subtotal_no_tax_format)
                worksheet.write(row, 12, line['analytic_account_name'], row_format)
                worksheet.write(row, 13, line['brand_name'], row_format)
                worksheet.write(row, 14, line['sector_name'], row_format)
                worksheet.write(row, 15, line['parent_name'], row_format)
                worksheet.write(row, 16, line['product_type'], row_format)
                worksheet.write(row, 17, line['move_type'], row_format)
            else:
                worksheet.write(row, 0, line['invoice_date'], date_format)
                worksheet.write(row, 1, line['invoice_number'])
                worksheet.write(row, 2, line['journal_name'])
                worksheet.write(row, 3, line.get('journal_code', ''))
                worksheet.write(row, 4, line['company_name'])
                worksheet.write(row, 5, line['internal_reference'])
                worksheet.write(row, 6, line['product_name'])
                worksheet.write(row, 7, line['combo_parent_name'])
                worksheet.write(row, 8, line['quantity'], qty_format)
                worksheet.write(row, 9, line['price_unit_without_tax'], unit_price_format)
                worksheet.write(row, 10, line['price_subtotal'], subtotal_tax_format)
                worksheet.write(row, 11, line['price_subtotal_without_tax'], subtotal_no_tax_format)
                worksheet.write(row, 12, line['analytic_account_name'])
                worksheet.write(row, 13, line['brand_name'])
                worksheet.write(row, 14, line['sector_name'])
                worksheet.write(row, 15, line['parent_name'])
                worksheet.write(row, 16, line['product_type'])
                worksheet.write(row, 17, line['move_type'])
        
        worksheet.set_column('A:A', 12)
        worksheet.set_column('B:B', 18)
        worksheet.set_column('C:C', 20)
        worksheet.set_column('D:D', 12)
        worksheet.set_column('E:E', 25)
        worksheet.set_column('F:F', 15)
        worksheet.set_column('G:H', 35)
        worksheet.set_column('I:I', 10)
        worksheet.set_column('J:L', 15)
        worksheet.set_column('M:M', 25)
        worksheet.set_column('N:P', 20)  
        worksheet.set_column('Q:Q', 15)  
        worksheet.set_column('R:R', 15)  
        
        last_row = len(report_data) + 9
        stats_row = last_row + 2
        
        stats_header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#34495e',
            'font_color': 'white',
            'border': 1
        })
        
        worksheet.merge_range(f'A{stats_row}:O{stats_row}', info_labels['stats'], stats_header_format)
        
        # ✅ حساب الإحصائيات مع مراعاة الإشارات
        total_quantity = sum(line['quantity'] for line in report_data)  # ✅ المرتجعات سالبة
        total_with_tax = sum(line['price_subtotal'] for line in report_data)  # ✅ المرتجعات سالبة
        total_without_tax = sum(line['price_subtotal_without_tax'] for line in report_data)  # ✅ المرتجعات سالبة
        kit_count = sum(1 for line in report_data if line.get('is_kit_component', False))
        
        # فصل الفواتير عن المرتجعات
        invoice_lines = [line for line in report_data if not line.get('is_refund')]
        refund_lines = [line for line in report_data if line.get('is_refund')]
        
        invoice_count = len(invoice_lines)
        refund_count = len(refund_lines)
        
        # حساب المجاميع الإيجابية فقط (المبيعات)
        sales_quantity = sum(line['quantity'] for line in invoice_lines)
        sales_with_tax = sum(line['price_subtotal'] for line in invoice_lines)
        sales_without_tax = sum(line['price_subtotal_without_tax'] for line in invoice_lines)
        
        # حساب المجاميع السلبية فقط (المرتجعات)
        refund_quantity = sum(line['quantity'] for line in refund_lines)  # سيكون سالب
        refund_with_tax = sum(line['price_subtotal'] for line in refund_lines)  # سيكون سالب
        refund_without_tax = sum(line['price_subtotal_without_tax'] for line in refund_lines)  # سيكون سالب
        
        # الصافي
        net_total = total_with_tax
        
        companies = {}
        for line in report_data:
            company_id = line.get('company_id')
            company_name = line.get('company_name', 'Unknown')
            if company_id not in companies:
                companies[company_id] = {
                    'name': company_name,
                    'count': 0,
                    'amount': 0,
                    'sales_count': 0,
                    'sales_amount': 0,
                    'refund_count': 0,
                    'refund_amount': 0
                }
            companies[company_id]['count'] += 1
            companies[company_id]['amount'] += line['price_subtotal']
            
            if line.get('is_refund'):
                companies[company_id]['refund_count'] += 1
                companies[company_id]['refund_amount'] += line['price_subtotal']
            else:
                companies[company_id]['sales_count'] += 1
                companies[company_id]['sales_amount'] += line['price_subtotal']
        
        if user_lang == 'ar':
            stats_data = [
                ['إجمالي السجلات:', len(report_data)],
                ['عدد الفواتير:', invoice_count],
                ['عدد المرتجعات:', refund_count],
                ['', ''],
                ['إجمالي الكمية:', total_quantity],
                ['  - مبيعات:', sales_quantity],
                ['  - مرتجعات:', refund_quantity],
                ['', ''],
                ['المجموع الكلي (بضريبة):', total_with_tax],
                ['  - مبيعات:', sales_with_tax],
                ['  - مرتجعات:', refund_with_tax],
                ['', ''],
                ['المجموع الكلي (بدون ضريبة):', total_without_tax],
                ['  - مبيعات:', sales_without_tax],
                ['  - مرتجعات:', refund_without_tax],
                ['', ''],
                ['الصافي الإجمالي:', net_total],
                ['', ''],
                ['منتجات كيت:', kit_count],
                ['', ''],
                ['إحصائيات حسب الشركة:', '']
            ]
            
            for i, (company_id, data) in enumerate(companies.items()):
                stats_data.append([f"  - {data['name']}:", 
                                  f"{data['count']} سجل - {data['amount']:,.2f} (مبيعات: {data['sales_count']}، مرتجعات: {data['refund_count']})"])
                
        else:
            stats_data = [
                ['Total Lines:', len(report_data)],
                ['Invoices Count:', invoice_count],
                ['Refunds Count:', refund_count],
                ['', ''],
                ['Total Quantity:', total_quantity],
                ['  - Sales:', sales_quantity],
                ['  - Refunds:', refund_quantity],
                ['', ''],
                ['Total Amount (With Tax):', total_with_tax],
                ['  - Sales:', sales_with_tax],
                ['  - Refunds:', refund_with_tax],
                ['', ''],
                ['Total Amount (Without Tax):', total_without_tax],
                ['  - Sales:', sales_without_tax],
                ['  - Refunds:', refund_without_tax],
                ['', ''],
                ['Net Total:', net_total],
                ['', ''],
                ['Kit Products:', kit_count],
                ['', ''],
                ['Statistics by Company:', '']
            ]
            
            for i, (company_id, data) in enumerate(companies.items()):
                stats_data.append([f"  - {data['name']}:", 
                                  f"{data['count']} records - {data['amount']:,.2f} (sales: {data['sales_count']}, refunds: {data['refund_count']})"])
        
        for i, (label, value) in enumerate(stats_data):
            worksheet.write(stats_row + i + 1, 0, label, info_format)
            if isinstance(value, (int, float)):
                worksheet.write(stats_row + i + 1, 1, value, number_format)
            else:
                worksheet.write(stats_row + i + 1, 1, value)
        
        workbook.close()
        output.seek(0)
        
        excel_file = base64.b64encode(output.read())
        company_suffix = f"_{'_'.join([company.name.replace(' ', '_') for company in self.company_ids])}"
        filename = f"sales_invoice_report{company_suffix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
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