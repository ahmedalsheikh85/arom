/** @odoo-module */

import { registry } from "@web/core/registry";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component, useRef } from "@odoo/owl";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { CouponPrint } from "@pos_orders_all/app/screens/product_screen/coupon_receipt_screen/coupon_print";
import { useService } from "@web/core/utils/hooks";

export class CouponReceiptScreen extends Component {
    static template = "pos_orders_all.CouponReceiptScreen";
    static components = { CouponPrint };
    static props = ["data"];
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        this.printer = useService("printer");
    }

    back() {
        this.pos.closeScreen();
        this.pos.showScreen("ProductScreen");
    }

    async printReceipt(receipt) {
        this.printer.print(
            CouponPrint,
            {
                data: this.props.data,
                formatCurrency: this.env.utils.formatCurrency,
            },
            { webPrintFallback: true }
        );
    }

	orderDone() {
        const { name, props } = this.nextScreen;
        this.pos.showScreen(name, props);
    }

  
}

registry.category("pos_screens").add("CouponReceiptScreen", CouponReceiptScreen);
