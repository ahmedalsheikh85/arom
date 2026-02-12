/** @odoo-module */

import { Navbar } from "@point_of_sale/app/navbar/navbar";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { LowStockProducts } from "@pos_orders_all/app/screens/product_screen/product_low_stock_screen/product_low_stock_screen";
import { SelectExistingCouponPopup } from "@pos_orders_all/app/popup/select_existing_coupon_popup";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

patch(Navbar.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        this.orm = useService("orm");
        this.dialog = useService("dialog");
    },

    async show_products(){
        var self = this;
        
        let low_stock=self.pos.config.low_stock
        const data = await this.env.services.orm.call(
            "product.product",
            "get_low_stock_products",
            [0,low_stock],
            )

        if(data) {
            var low_product = [];
            for(var k in data){
                let product = self.pos.models["product.product"].getBy("id", data[k]);
                if(product){
                    low_product.push(product);
                }
            }
            this.pos.low_stock_products = low_product;
            this.dialog.add(LowStockProducts,{});           
        }
       
    },
});
