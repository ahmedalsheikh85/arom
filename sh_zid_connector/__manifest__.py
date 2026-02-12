{
    "name": "ZID Odoo Integration | ZID Odoo Connector",
    "author": "Softhealer Technologies",
    "website": "https://www.softhealer.com",
    "support": "support@softhealer.com",
    "version": "0.0.2",
    "license": "OPL-1",
    "category": "Extra Tools",
    "summary": "Connecting ZID with Odoo ZID Connector Connect ZID with Odoo ZID Integration ZID Odoo Integration Of Odoo Partners with ZID Integration Odoo With ZID Import Customer From ZID Export Customer To ZID Import Product From ZID Export Product To ZID Import Sale Order From ZID Import Sales Order From ZID Import Sale Orders From ZID Import Quotation From ZID Import Sales From ZID Import Orders From ZID Import Customers From ZID Export Customers To ZID Import Products From ZID Export Products To ZID Connector Odoo Connector Odoo Connectors ZID Connectors Odoo ZID Connectors ZID Odoo Connectors ZID Odoo Connector,Integration Made Easy,Productivity Boost,Customer Satisfaction,Boost Your Business,Fatoorah,ZID Connector,ZID Integration,ZID Odoo Connector,ZID Solutions,ZID Technology,ZID Services,ZID Automation,ZID Business Solutions,Efficient Invoicing,Digital Invoicing,Paperless Invoicing,zakat,Simplified Invoicing,Streamlined Billing,zatca,VAT Invoicing,Business Automation,SAMA,sama,GAZT,MakkahMall,soca",
    "description": """You can import/export customers and products as well as import sale orders using ZID Odoo Connector. That simplifies the integration and synchronization of data between Zid and Odoo. By improving data accuracy and efficiency, the connector helps businesses enhance their overall operational performance. We offer an automated import feature, allowing you to effortlessly import customers, products, and orders automatically. This streamlined approach saves you valuable time and effort and ensures a smooth workflow.""",
    'depends': ['base', 'contacts', 'product', 'sale_management', 'delivery', 'account', 'stock'],
    'data': [
        # security
        'security/sh_zid_connector_groups.xml',
        'security/ir.model.access.csv',
        # data
        'data/sh_zid_order_stage_data.xml',
        'data/ir_cron_data.xml',
        'data/sh_zid_queue_actions.xml',
        # wizard
        'wizard/sh_zid_import_order_views.xml',
        # views
        'views/product_product_views.xml',
        'views/product_template_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_partner_views.xml',
        'views/sale_order_views.xml',
        'views/sh_auto_sale_workflow_views.xml',
        'views/sh_zid_config_views.xml',
        'views/sh_zid_base_log_views.xml',
        'views/sh_zid_queue_views.xml',
        'views/sh_zid_order_stage_views.xml',
        'views/sh_zid_product_category_views.xml',
        'views/sh_zid_customer_views.xml',
        'views/sh_zid_product_views.xml',
        'views/sh_zid_orders_views.xml',
        # views: Menues
        'views/sh_zid_menues.xml',
    ],
    "application": True,
    "auto_install": False,
    "installable": True,
    "images": ["static/description/background.png"],
    "price": "154.96",
    "currency": "EUR"
}
