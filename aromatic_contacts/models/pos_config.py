from odoo import models
from odoo.tools import convert, SQL



class PosConfig(models.Model):
    _inherit = 'pos.config'
    
    def get_limited_partners_loading(self):
        return self.env.execute_query(SQL("""
            WITH pm AS
            (
                SELECT partner_id,
                    COUNT(partner_id) order_count
                FROM pos_order
                GROUP BY partner_id
            )
            SELECT partner.id
            FROM res_partner AS partner
            LEFT JOIN pm
            ON partner.id = pm.partner_id
            WHERE (
                (partner.company_id = %s OR partner.company_id IS NULL)
                AND partner.is_scenting_customer = FALSE
                AND partner.is_pos_customer = TRUE
            )
            ORDER BY COALESCE(pm.order_count, 0) DESC,
                    partner.name
            LIMIT %s;
        """, self.company_id.id, self._get_limited_partner_count()))