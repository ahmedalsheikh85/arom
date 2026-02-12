import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
// import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";
import { usePos } from "@point_of_sale/app/store/pos_hook";

export class AfterCreateCouponPopup extends Component {
    static template = "pos_orders_all.AfterCreateCouponPopup";
     static components = {
        Dialog,
    };
    static props = ["output", "close"];
    setup() {
        super.setup();
        this.pos = usePos();
    }

    cancel(){
        this.props.close();
    }
    print_gift_coupon(ev) {
        let self = this;
        var gift_data = this.props.output
        var data = {
            'name': gift_data.name,
            'amount': gift_data.amount,
            'c_barcode': gift_data.c_barcode,
            'amount_type': gift_data.amount_type,
            'issue_date' : gift_data.issue_date,
            'expiry_date' : gift_data.expiry_date,
            'coup_code' : gift_data.coup_code,
        }
        self.pos.showScreen('CouponReceiptScreen',{'data' : data});
        this.props.close()
    }

}
