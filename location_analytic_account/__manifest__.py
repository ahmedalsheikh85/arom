{
    'name': 'Stock Location Analytic Accounts',
    'version': '1.0',
    'description': '',
    'summary': 'Adds analytic distribution to journal entreies created by stock move records',
    'author': 'Nasreldin Omer',
    'website': 'nasrom9@gmail.com',
    'license': 'LGPL-3',
    'category': 'Inventory',
    'depends': [
        'stock', 'analytic'
    ],
    'data': [
        'views/stock_location_views.xml'
    ],

    'auto_install': False,
    'application': False,

}