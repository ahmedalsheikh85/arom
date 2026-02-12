Customer Cheque Management - Odoo 18 Module
-------------------------------------------

This module provides a basic workflow to register customer cheques and create payments when collected.
Features:
- Model: customer.cheque
- Actions: deposit, collect (creates account.payment), bounce
- Scheduler: daily reminders for cheques due today (creates mail activities and sends template)
- Views and menu under Accounting > Cheques

Installation:
1. Place this folder in your Odoo addons path.
2. Update apps list and install 'Customer Cheque Management'.
3. Ensure accounts and journals exist and users have proper rights.

Notes:
- This is a starter module. Review accounting implications and test on staging.
- The module uses account.payment.action_post() if available; depending on your account settings, posting may differ.
