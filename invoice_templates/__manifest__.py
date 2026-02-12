# -*- coding: utf-8 -*-

{
    'name': 'Invoice Templates',
    'version': '17.0.0',
    'category': 'Tools',
    'author': 'PlusTech',
    # TODO: This should depend on l10n_gcc_invoice after it gets installed in production
    'depends': ['web', 'base', 'account', 'base_vat', 'base_setup', 'l10n_gcc_invoice', 'point_of_sale'],
    'data': [
        "security/security.xml",
        "res_company.xml",

        # "pos_payment_method.xml",
        "invoice_report/gcc.xml",
        "invoice_report/report_invoice_odoo_standard.xml",

    ],
    'demo': [],
    'test': [],
    'assets': {
        'web.report_assets_common': [
            '/invoice_templates/static/description/src/css/style.css',
        ],
    },
    'installable': True,
    'auto_install': False,
    "images": ['static/description/Banner.png'],
}
