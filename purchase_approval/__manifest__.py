# -*- coding: utf-8 -*-
{
    'name': 'Purchase Approval',
    'version': '1.0',
    'summary': """Manage the purchase approval cycle""",
    'description': 'Manage the purchase cycle approvements and make an access right for each approve of them, later in the picking approvement will be added with an access right and access right for the person who can validate the picking...',
    'author': 'Technical Team',
    'company': '',
    'maintainer': '',
    'website': "",

    # any module necessary for this one to work correctly
    'depends': ['base','hr', 'purchase',"stock"],

    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        "data/purchase_data.xml",
        'views/hr_department.xml',
        'views/purchase_order.xml',
    ],
    # only loaded in demonstration mode
    'demo': [

    ],
    'license': 'LGPL-3',
}
