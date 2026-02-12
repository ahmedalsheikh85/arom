{
    'name': 'Analytic Account to Analytic Distribution',
    'version': '1.0',
    'description': '',
    'summary': 'Adds a new field on analytic account field on sales and purchase order lines and expense',
    'author': 'Nasreldin Omer',
    'website': 'nasrom9@gmail.com',
    'license': 'LGPL-3',
    'category': '',
    'depends': [
        'sale', 'purchase', 'analytic', 'hr_expense', 'stock'
    ],
    'data': [
        'security/security.xml',
        'views/hr_expense_views.xml',
        'views/purchase_order_views.xml',
        'views/sale_order_views.xml',
    ],
    
    'auto_install': False,
    'application': False,
}