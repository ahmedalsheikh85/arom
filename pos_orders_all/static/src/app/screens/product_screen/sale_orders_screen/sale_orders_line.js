/** @odoo-module */

import { registry } from "@web/core/registry";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { SaleOrderDetailPopup } from "@pos_orders_all/app/popup/sale_order_details_popup";

export class SaleOrdersLine extends Component {
    static template = "pos_orders_all.SaleOrdersLine";

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
    }
    static props = {
        order: Object,
        // selectedSaleOrder: Object,
        onClickSaleOrder: Function,
        onClickImportOrder: Function,
       
    };

    
    showDetails(order){
        let self = this;
        let pos_lines = [];
        order.order_line.forEach(function(ol) {
            pos_lines.push(self.env.services.pos.get_so_line_by_id[ol])
        });
        
        this.dialog.add(SaleOrderDetailPopup,{
             'order': order,
             'orderline':pos_lines,
        });
    }
    // get highlight() {
    //     pass
    //     // return this.props.order !== this.props.selectedSaleOrder ? '' : 'highlight';
    // }
}

// registry.category("pos_screens").add("SaleOrdersLine", SaleOrdersLine);