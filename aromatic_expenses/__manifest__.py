{
    'name': 'Aromatic | Expenses',
    'version': '1.0',
    'description': '',
    'summary': '',
    'author': 'Nasreldin Omer',
    'website': 'nasrom9@gmail.com',
    'license': 'LGPL-3',
    'category': 'Expense',
    'depends': [
        'hr_expense',
    ],
    'data': [
        'security/security.xml',
        'views/hr_expense_views.xml',
        'views/purchase_order.xml',
        # 'views/hr_expense_sheet_views.xml',
    ],
    'auto_install': False,
    'application': False,
}