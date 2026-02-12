import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
// import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
// import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { CouponConfigPopup } from "@pos_orders_all/app/popup/coupon_config_popup";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { PosBagPopup } from "@pos_orders_all/app/popup/pos_bag_popup";
import { PosOrdersScreen } from "@pos_orders_all/app/screens/product_screen/pos_orders_screen/pos_orders_screen";
import { SaleOrderScreen } from "@pos_orders_all/app/screens/product_screen/sale_orders_screen/sale_orders_screen";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { ReturnOrderPopup } from "@pos_orders_all/app/popup/return_order_popup";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";


patch(ControlButtons.prototype, {

    setup() {
        super.setup();
        this.orm = useService("orm");
    },

    async clickGiftCoupon() {
        await this.dialog.add(CouponConfigPopup,{});
    },

    async createSaleOrder() {
        let self = this;                
        let order = self.pos.get_order();
        var cashier_id = self.pos.get_cashier().id;
        let orderlines = order.get_orderlines();
        let pos_product_list = [];
        let partner_id = false

        if (order.get_partner() != null)
            partner_id = order.get_partner().id;

        if (!partner_id) {
            return this.dialog.add(AlertDialog, {
                title: _t('Unknown customer'),
                body: _t('You cannot Create sale Order. Select customer first.'),
            });
        }

        if (orderlines.length === 0) {
            return this.dialog.add(AlertDialog, {
                title: _t('Empty Order'),
                body: _t('There must be at least one product in your order before Add a note.'),
            });
        }
        for (let i = 0; i < orderlines.length; i++) {
            let product_items = {
                'id': orderlines[i].product_id.id,
                'quantity': orderlines[i].qty,
                'uom_id': orderlines[i].product_id.uom_id.id,
                'price_subtotal': orderlines[i].price_subtotal,
                'discount': orderlines[i].discount,
                'discount_method': self.pos.config.discount_type,
            };            
            pos_product_list.push({'product': product_items });
        }
        const output = await this.env.services.orm.call("pos.order", "create_sales_order",[order.id, partner_id, pos_product_list, cashier_id]);
        while(orderlines.length > 0) {
                orderlines.forEach(function (line) {
                    order.removeOrderline(line);
                });
                orderlines = order.get_orderlines()
        }
        order.set_partner(false);
        this.dialog.add(AlertDialog, {
                title: _t('Sale Order Created'),
                body: _t('Sale Order Created...'),
            });
       
    },

    async openSaleOrder() {
        await this.dialog.add(SaleOrderScreen,{});
    },

    async bagClick(){
        let self = this;
        let selectedOrder = self.pos.get_order();
        let category = self.pos.config.raw.pos_bag_category_id;
        if(!category){
            return this.dialog.add(AlertDialog, {
                title: _t('Unknown category'),
                body: _t('Please set Bag Charge Category at point of sale configuration.'),
            });
        }
        let products = this.pos.models["product.product"].filter((p) =>
            p.raw.pos_categ_ids.includes(category)
        );
        if (products.length === 1){
            const newLineValues = {
                product_id: products[0],
                price_unit: products[0].lst_price,
                description: products[0].display_name,
            };
            const newLine = await this.pos.addLineToCurrentOrder(newLineValues, {}, false);
        }else{
            let prd_img = {}
            products.forEach(function(prd) {
                prd_img[prd.id] = window.location.origin + '/web/binary/image?model=product.product&field=image_medium&id=' + prd.id;
            });
            this.dialog.add(PosBagPopup, {'products': products, "product_image" : prd_img});
        }
        
    },

    async returnBarcodeClick(){
        var self = this;
        const { confirmed, payload: inputNote } = this.dialog.add(TextInputPopup, {
            title: _t("Return Order Barcode"),
            placeholder: _t("Order Barcode "),
            getPayload: async (code) => {
                code = code.trim();
                var domain= [['barcode','=', code]]
                const refundOrder = await self.env.services.orm.call(
                    'pos.order',
                    'search_read',
                    [domain],
                )
                if (refundOrder.length > 0){
                    let fields_domain = [['order_id','=',refundOrder[0].id]];
                    const refundablelines = await self.env.services.orm.call(
                        'pos.order.line',
                        'search_read',
                        [fields_domain],
                    )
                    await this.dialog.add(ReturnOrderPopup,{'order': refundOrder[0], 'orderlines': refundablelines});

                }else{
                    return this.dialog.add(AlertDialog, {
                        title: _t('Unknown Barcode'),
                        body: _t('Please Add Valid Barcode.'),
                    });
                }
            }
        });
    },

    async clickPosOrders(){
        this.pos.showScreen("PosOrdersScreen",{});
        // await this.pos.showScreen(PosOrdersScreen,{});
    },
});
