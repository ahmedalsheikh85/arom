{
    'name': 'POS Receipt',
    'version': '1.0',
    'description': '',
    'summary': '',
    'author': '',
    'website': '',
    'license': 'LGPL-3',
    'category': '',
    'depends': [
        'point_of_sale', 'l10n_gcc_invoice', 'l10n_sa_edi_pos'
    ],
    'data': [
        'views/pos_config_view.xml',
    ],
    
    'auto_install': False,
    'application': False,
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_receipt/static/src/app/JsBarcode.all.min.js',
            'pos_receipt/static/src/app/screens/receipt_screen/receipt/order_receipt.xml',
            'pos_receipt/static/src/app/store/models/pos_order.js',
            'pos_receipt/static/src/css/custom.css',
            'pos_receipt/static/src/css/pos.css',
            ('remove', 'l10n_sa_edi_pos/static/src/overrides/components/payment_screen/payment_screen.js')
        ]
    }
}