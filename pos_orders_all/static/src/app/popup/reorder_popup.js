import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

export class ReOrderPopup extends Component {
    static template = "pos_orders_all.ReOrderPopup";
    static components = {
        Dialog,
    };
    static props = ["order","orderlines","close"];

    setup() {
        super.setup();  
        this.pos = usePos();   
        this.dialog = useService("dialog"); 
    }

    cancel(){
        this.props.close();
        // this.pos.showScreen("ProductScreen");
    }


    do_reorder(){
        let self = this;
        let selectedOrder = self.pos.get_order();
        let orderlines = self.props.orderlines;
        let order = self.props.order;
        let partner_id = false
        let client = false
        if (order && order.partner_id != null){
            partner_id = order.partner_id[0];
        }
        let reorder_products = {};
        let list_of_qty = document.getElementsByClassName("entered_item_qty");
        for (var value of list_of_qty){
            let entered_item_qty = value.value;
            let line_id = parseFloat(value.getAttribute('line-id'));
            let entered_qty = parseFloat(value.value);
            reorder_products[line_id] = entered_item_qty;
        };  
        for (const [key, value] of Object.entries(reorder_products)) {
            
            orderlines.forEach(async function(ol) {
                if(ol.id == key && value > 0){
                    let product = self.pos.models["product.product"].getBy("id", ol.product_id[0]);
                    if(product){
                        let line = selectedOrder.lines.find((line) => line.product_id.id === product.id);
                        if(line){
                            var current_qty = line.get_quantity() ; 
                            line.set_quantity(line.get_quantity() + parseFloat(value))
                        }
                        else{
                            line = await self.pos.addLineToCurrentOrder(
                                {   product_id: product, 
                                    price_unit: ol.price_unit,
                                    discount: ol.discount,
                                    qty: parseFloat(value),
                                },
                                {}
                            );
                            // line.set_quantity(value)
                        }
                        selectedOrder.set_partner(partner_id);
                        self.props.close();
                        self.pos.showScreen("ProductScreen");
                    }else{
                        this.dialog.add(AlertDialog, {
                            title: _t('Product Not Found !!!'),
                            body: _t("Product %s not found on POS", ol.product_id[1]),
                        });
                    }
                }
            });
        };

    }

}
