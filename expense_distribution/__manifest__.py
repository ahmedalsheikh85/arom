{
    'name': 'Expense Distribution',
    'version': '18.0.1.0.4',
    'author': 'Custom',
    'depends': ['account', 'analytic'],
    'data': [
        'data/data.xml',
        'security/ir.model.access.csv',
        'views/account_analytic_views.xml',
        'views/account_journal_views.xml',
        'views/expense_distribution_views.xml',
        'views/product_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}

