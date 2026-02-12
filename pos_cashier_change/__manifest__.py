{
    'name': 'POS Cashier Change',
    'version': '1.0',
    'description': 'Enables the user to change the cashier of a validated order.',
    'summary': '',
    'author': 'Nasreldin Omer',
    'website': 'nasrom9@gmail.com',
    'license': 'LGPL-3',
    'category': 'Point of Sale',
    'depends': [
        'point_of_sale'
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/pos_order_views.xml',
        'wizard/change_cahsier_wizard.xml',
        
    ],
    
    'auto_install': False,
    'application': False,
    
}