{
    'name': 'Product Company Access',
    'version': '18.0.1.0.0',
    'author': 'Manny Custom',
    'category': 'Product',
    'summary': 'Restrict products visibility to specific companies in multi-company environment',
    'depends': ['product', 'base'],
    'data': [
        'security/product_company_rule.xml',
        'views/product_views.xml',
    ],
    'installable': True,
    'application': False,
}