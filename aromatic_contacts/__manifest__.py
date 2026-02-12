{
    'name': 'Aromatic | Contacts',
    'version': '1.0',
    'description': 'Contains all updates done on contacts',
    'summary': '',
    'author': 'Nasreldin Omer',
    'website': 'nasrom9@gmail.com',
    'license': 'LGPL-3',
    'category': 'Contacts',
    'depends': [
        'base', 'hr', 'account', 'point_of_sale', 'sale'
    ],
    'data': [
        'views/res_partner_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'aromatic_contacts/static/src/**/*',
        ],
    },
    'auto_install': False,
    'application': False,
}