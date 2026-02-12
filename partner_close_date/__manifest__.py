# -*- coding: utf-8 -*-
{
    'name': 'Partner Close Date',
    'version': '18.0.0.0',
    'summary': """Partner Close Date""",
    'description': 'Manage the users payments',
    'author': 'Technical Team',
    'company': '',
    'maintainer': '',
    'website': "",

    # any module necessary for this one to work correctly
    'depends': ['base','account','sale','purchase','stock'],

    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/res_partner_view.xml',


    ],

    # only loaded in demonstration mode
    'demo': [

    ],

    
}
