# -*- coding: utf-8 -*-
{
    'name': 'Account Custom',
    'version': '17.0.0',
    'summary': """Account Custom""",
    'description': 'Manage the users payments',
    'author': 'Technical Team',
    'company': '',
    'maintainer': '',
    'website': "",

    # any module necessary for this one to work correctly
    'depends': ['base','web', 'account', 'analytic', 'project','sale', 'purchase', 'hr_expense', 'aromatic_contacts'],

    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/account_move_view.xml',
        'views/sales_invoice_rasma.xml',
        'views/sale_order_views.xml',
        'views/purchase_order_views.xml',
        'views/expense_view.xml',
        'views/account_type.xml',
        'views/account_classification.xml',
        'views/analytic_account_view.xml',
        'views/res_partner_views.xml',
        # 'views/sales_invoice.xml',


    ],

    # only loaded in demonstration mode
    'demo': [

    ],

    
}
