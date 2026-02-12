{
    'name': 'Updates to Purchase Requisition',
    'version': '1.0',
    'description': '',
    'summary': '',
    'author': 'Nasreldin Omer',
    'website': 'nasrom9@gmail.com',
    'license': 'LGPL-3',
    'category': 'Purchase',
    'depends': [
        'material_purchase_requisitions', 'hr', 'base', 'stock', 'report_xlsx', 'fleet'
    ],
    'data': [
        'security/security.xml',
        'data/data.xml',
        'views/purchase_requisition_views.xml',
        'views/hr_employee_views.xml',
        'views/stock_location_views.xml',
        'views/stock_picking_views.xml',
        'report/report_excel.xml'
    ],
    'auto_install': False,
    'application': False,
}