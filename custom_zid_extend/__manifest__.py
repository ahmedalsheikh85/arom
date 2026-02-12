{
    "name": "ZID Odoo Integration Extended",
    "author": "Mohammed",
    "website": "https://www.aromatic.com",
    "version": "0.0.2",
    "license": "OPL-1",
    "category": "Extra Tools",
    "summary": "Connecting ZID with Odoo ZID Connector Extended""",
    'depends': ['sh_zid_connector','accountant'],
    'data': [
        'data/stages.xml',
        'security/security.xml',
        'views/analytic_distribution.xml',
        'views/sale_order.xml',
        'views/zid_config.xml',
        'views/account_move_views.xml',
        'views/stock_location_views.xml'
    ],
    "auto_install": False,
    "installable": True,
}
