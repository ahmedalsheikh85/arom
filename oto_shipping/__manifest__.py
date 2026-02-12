{
    'name': 'OTO Shipping Integration',
    'version': '1.0',
    'summary': 'Integrate OTO shipping API with Odoo',
    'author': 'Nasreldin Omar',
    'depends': ['base', 'sale_management', 'stock', 'sh_zid_connector', 'custom_zid_extend'],
    'data': [
        'data/data.xml',
        'security/ir.model.access.csv',
        'views/oto_instance_views.xml',
        'views/stock_location_views.xml',
    ],
    'application': True,
}
