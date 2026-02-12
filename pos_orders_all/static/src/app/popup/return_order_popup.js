import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { useService } from "@web/core/utils/hooks";
import { PosOrderLineRefund } from "@point_of_sale/app/models/pos_order_line_refund";
import { _t } from "@web/core/l10n/translation";
import { usePos } from "@point_of_sale/app/store/pos_hook";

export class ReturnOrderPopup extends Component {
    static template = "pos_orders_all.ReturnOrderPopup";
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
    }


    do_return_order(){
        let self = this;
        let selectedOrder = self.pos.get_order();
        let orderlines = self.props.orderlines;
        let order = self.props.order;
        let partner_id = false
        let client = false
        let create_order = false
        if (order && order.partner_id != null){
            partner_id = order.partner_id[0];
        }
        let return_products = {};
        let exact_return_qty = {};
        let exact_entered_qty = {};
        let refund_qty = 0;

        let list_of_qty = document.getElementsByClassName("entered_item_qty");
            for (var value of list_of_qty){
            let entered_item_qty = value.value;
            let qty_id = parseFloat(value.getAttribute('qty-id'));
            let line_id = parseFloat(value.getAttribute('line-id'));
            let entered_qty = parseFloat(value.value);
            return_products[line_id] = entered_qty;
                if(entered_qty){
                    let returned_qty = parseFloat(value.getAttribute('return-qty'));
                    let remained = qty_id - returned_qty;
                    if(remained < entered_qty){
                        this.dialog.add(AlertDialog, {
                                title: _t('No Return!!!'),
                                body: _t("Cannot Return More quantity than purchased"),
                            });

                        this.props.close();
                    }else if (entered_qty > qty_id){
                       this.dialog.add(AlertDialog, {
                            title: _t('No Return!!!'),
                            body: _t("Cannot Return More quantity than purchased"),
                        });

                        this.props.close();
                    }else{
                          return_products[line_id] = entered_qty;
                          create_order = true;
                   }
                }
            }
                if(create_order){
                    for (const [key, value] of Object.entries(return_products)) {
                        orderlines.forEach(async function(ol) {
                            if(ol.id == key && value > 0){
                                const rorder = self.pos.models['pos.order'].getBy("id", order.id)
                                const orderline = rorder.lines.find((line) => line.id == ol.id);
                                const newToRefundDetail = self.getToRefundDetail(orderline, value)
                                const refundLine = newToRefundDetail.line;
                                let product = self.pos.models["product.product"].getBy("id", ol.product_id[0]);
                                if(product){
                                    const line = self.pos.models["pos.order.line"].create({
                                        qty: newToRefundDetail.qty,
                                        price_unit: refundLine.price_unit,
                                        product_id: refundLine.product_id,
                                        order_id: selectedOrder,
                                        discount: refundLine.discount,
                                        tax_ids: refundLine.tax_ids.map((tax) => ["link", tax]),
                                        refunded_orderline_id: refundLine,
                                        pack_lot_ids: refundLine.pack_lot_ids.map((packLot) => ["link", packLot]),
                                        price_type: "automatic",
                                        original_line_id: orderline,
                                    });
                                    newToRefundDetail.destination_order_uuid = selectedOrder.uuid;
                                    selectedOrder.set_partner(partner_id);
                                    selectedOrder.update({'return_order_ref' : rorder})
                                    self.pos.showScreen("ProductScreen");
                                }else{
                                    alert("please configure product for point of sale.");
                                    return;
                                }
                   
                            }
                        });
                    };
                }
        this.props.close();
    }

    getToRefundDetail(ol, value) {
        const lineToRefund = ol.order_id.uiState.lineToRefund;

        if (ol.uuid in lineToRefund) {
            return lineToRefund[ol.uuid];
        }
        const newToRefundDetail = new PosOrderLineRefund(
            {
                line_uuid: ol.uuid,
                qty: -parseFloat(value),
            },
            this.pos.models
        );
        lineToRefund[ol.uuid] = newToRefundDetail;
        return newToRefundDetail;
    }

}
   