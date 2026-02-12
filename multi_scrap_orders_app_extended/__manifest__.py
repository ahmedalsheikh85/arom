# -*- coding: utf-8 -*-
{
    "name" : "Odoo Scrap Order for Multi Products Apps Extended",
    "author": "Mohammed Abdelerhman",
    "version" : "18.0",
    'summary': 'Multiple products scrap order for multi product scrap orders for multiple product scrap order create scrap order for multiple product scrap order mass product scrap order create scrap for multi product create scrap order for mass product scrap orders.',
    "description": """
        This app helps user to scrap multi product at ones.
    """,
    "license" : "OPL-1",
    "depends" : ['multi_scrap_orders_app'],
    "data": [
        'data/stock_data.xml',
        'security/security.xml',
        'security/ir.model.access.csv',
        
        'views/scrap_order_view.xml',
        
    ],
    "auto_install": False,
    "installable": True,
    "category" : "Warehouse",
}

