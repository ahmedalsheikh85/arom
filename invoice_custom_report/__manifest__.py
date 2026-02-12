{
    'name': 'Sales Invoice Custom  Report',
    'version': '1.4',
    'category': 'Accounting',
    'summary': 'Custom sales invoice reporting with KIT product handling and unified sales reports',
    'depends': ['account', 'product', 'mrp'],
    'data': [
        'security/ir.model.access.csv',
        'views/product_template_views.xml',
        'views/invoice_report_wizard_views.xml',
        'views/product_summary_wizard_views.xml',
        'views/unified_sales_wizard_views.xml',
        'data/ir_actions.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}