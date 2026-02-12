{
    'name': "Business events",
    'summary': """
        Business events""",
    'description': """
        Business events
    """,
    'author': "Omer Saleem",
    'category': 'Accounting',
    'version': '18.0.0.0',
    'depends': ['base','account','purchase','point_of_sale'],
    'data': [
        'security/res_groups.xml',
        'security/ir.model.access.csv',
        'views/res_config_settings.xml',
        'views/snapchat_request.xml',
        'views/tiktok_request.xml',
        'views/pos_config.xml',
        'wizards/business_request_send.xml',
        'views/menu_items.xml',
    ],
    'assets': {
        'point_of_sale.assets': [
            'business_api_events/static/src/js/libphonenumber.min.js',
            'business_api_events/static/src/js/client_details_edit.js',
            'business_api_events/static/src/js/ticketscreen.js'
        ]
    }
}
