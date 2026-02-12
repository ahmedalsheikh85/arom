# -*- coding: utf-8 -*-
{

  # 'post_init_hook': '_ensure_whatsapp_reports',
    'name': "Whatsapp_Connector",
    'summary': """ Whatsapp Loop API Connector """,
    'description': """ """,
    'author': "PlusTech",
    'website': "",
    'category': '',
    'version': '0.1',
    'depends': ['base', 'point_of_sale'],
    'data': [
        'security/ir.model.access.csv',
        'security/groups.xml',
        'data/cron.xml',
        'views/whatsapp_base.xml',
        # 'views/whatsapp_history.xml',
        'views/res_config_settings_views.xml',
        'views/pos.xml',
        'report/pos.xml',
        'report/pos_rasma.xml',
    ],
}
