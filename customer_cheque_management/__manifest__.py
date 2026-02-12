# -*- coding: utf-8 -*-
{
    "name": "Collection Management",
    "version": "18.0.1.0.0",
    "summary": "Manage customer collections: receive, deposit, collect, bounced and auto-create payments with receipt vouchers",
    "category": "Accounting/Localizations",
    "author": "Aromatic Families",
    "website": "",
    "license": "LGPL-3",
    "depends": ["base", "account", "mail", 'invoice_templates'],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/cron_cheque_reminder.xml",
        "data/email_template_cheque_reminder.xml",
        "views/customer_cheque_views.xml",
        "views/customer_cheque_menus.xml",
        'views/account_journal_views.xml',
        'wizard/refusal_views.xml',
        'report/report.xml',
        
    ],
    "demo": [],
    "installable": True,
    "application": True,
    "auto_install": False,
}