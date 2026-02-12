# -*- coding: utf-8 -*-
{
    'name': 'Stock Counting',
    'version': '18.0.0.0',
    'summary': """ Stock Counting """,
    'author': 'Stock Counting',
    'website': 'aromatic.net',
    'category': 'Stock',
    'depends': ['base','stock' ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "wizards/update_force_date.xml",
        "views/custom_stock_adjustment.xml",
        "views/stock_location_views.xml",
        
    ],
    "assets": {
        'web.assets_backend': [
                'custom_stock_adjustment/static/src/**/*.js',
                'custom_stock_adjustment/static/src/js/counted_qty_widget.js',
            ],
    },
    'application': True,
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
