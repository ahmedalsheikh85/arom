
import { patch } from "@web/core/utils/patch";
import { PartnerList } from "@point_of_sale/app/screens/partner_list/partner_list";
import { Component, useEffect, useRef, onMounted } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { PosOrdersScreen } from "@pos_orders_all/app/screens/product_screen/pos_orders_screen/pos_orders_screen";

patch(PartnerList.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        this.dialog = useService("dialog");
    },

    async showOrders(partner){
        // let partner_id = partner;
        await this.pos.showScreen("PosOrdersScreen", {'selected_partner_id': partner});
        this.props.close() 
       
    }   
});
