import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

export class ImportSaleOrderPopup extends Component {
    static template = "pos_orders_all.ImportSaleOrderPopup";

    static components = {
        Dialog,
    };

    setup() {
        this.pos = usePos();
    }

    cancel(){
        this.props.close();
    }

    async do_import(){
        let self = this;
        let selectedOrder = self.pos.get_order();
        let order = self.props.order;
        let orderlines = self.props.orderline
        let imported = false;
        let partner_id = false
        let client = false
        if (order && order.partner_id != null){
            partner_id = order.partner_id[0];
            client = this.pos.models["res.partner"].getBy("id", partner_id);
        }
        let import_products = {};

        var list_of_qty = document.getElementsByClassName("entered_item_qty")
        for (var value of list_of_qty){
            let entered_item_qty = value.value;
            let qty_id = parseFloat(value.getAttribute('qty-id'));
            let line_id = parseFloat(value.getAttribute('line-id'));
            let entered_qty = parseFloat(value.value);
            import_products[line_id] = entered_item_qty;
        };   
        for (const [key, value] of Object.entries(import_products)) {
        // // $.each( import_products, function( key, value ) {

            orderlines.forEach(async function(ol) {
                if(ol.id == key && value >0){
                    let product = self.pos.models["product.product"].getBy("id", ol.product_id[0]);
                    if(product){
                        let line = selectedOrder.lines.find((line) => line.product_id.id === product.id);
                        if (!line){
                            line = await self.pos.addLineToCurrentOrder(
                                {   product_id: product, 
                                    price_unit: ol.price_unit,
                                    discount: ol.discount,
                                },
                                {}
                            );
                            
                        }
                        
                        line.set_quantity(value)
                        
                        selectedOrder.set_partner(client);
                        if(order){
                            var sale_order = await self.pos._getSaleOrder(order.id);
                            selectedOrder.sale_order_ids.push(sale_order)
                        }
                        self.props.close();
                   
                    }else{
                        alert("please configure product for point of sale.");
                        return;
                    }
                }
            });
        };
   }
}