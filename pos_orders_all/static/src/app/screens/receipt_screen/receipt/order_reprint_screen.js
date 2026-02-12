import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component, onWillUnmount, useRef, onMounted } from "@odoo/owl";
import { OrderReprintReceipt } from "@pos_orders_all/app/screens/receipt_screen/receipt/order_reprint_receipt";

export class OrderReprintScreen extends Component {
    static components = { OrderReprintReceipt,  Dialog};
    static template = "pos_orders_all.OrderReprintScreen";
    static props = ["close", "data"]

    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        this.printer = useService("printer");
        this.currentOrder = this.pos.get_order();
        this.buttonPrintReceipt = useRef("order-print-receipt-button");
    }

    back() {
        this.props.close();
    }

    async printReceipt() {
        this.buttonPrintReceipt.el.className = "fa fa-fw fa-spin fa-circle-o-notch";
        var order = this.props.data['order'];
        const isPrinted = await this.printer.print(
            OrderReprintReceipt,
            {
                order: this.props.data['order'],
                barcode: this.props.data['barcode'],
                discount: this.props.data['discount'],
                orderlines: this.props.data['orderlines'],
                paymentlines: this.props.data['paymentlines'],
                change: this.props.data['change'],
                subtotal: this.props.data['subtotal'],
                user_name: this.props.data['user_name'],
                tax: this.props.data['tax'],
                formatCurrency: this.env.utils.formatCurrency,
            },
            { webPrintFallback: true }
        );

        if (isPrinted) {
            this.currentOrder._printed = true;
        }

        if (this.buttonPrintReceipt.el) {
            this.buttonPrintReceipt.el.className = "fa fa-print";
        }
    }

}

// registry.category("pos_screens").add("OrderReprintScreen", OrderReprintScreen);