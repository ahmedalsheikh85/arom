{
    'name': 'Custom Aged Payables Report',
    'version': '1.0',
    'description': '',
    'summary': 'Extends the periods of aged payables reports',
    'author': '',
    'website': '',
    'license': 'LGPL-3',
    'category': '',
    'depends': [
        'account_reports'
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/aged_partner_data.xml',
        'views/report_views.xml',
        
    ],
    
    'auto_install': False,
    'application': False,
    
}