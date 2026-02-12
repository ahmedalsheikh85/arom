import { Dialog } from "@web/core/dialog/dialog";
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { AfterCreateCouponPopup } from "@pos_orders_all/app/popup/after_create_coupon_popup";
import {
    makeActionAwaitable,
} from "@point_of_sale/app/store/make_awaitable_dialog";
import { SelectExistingCouponPopup } from "@pos_orders_all/app/popup/select_existing_coupon_popup";


export class CouponConfigPopup extends Component {
    static template = "pos_orders_all.CouponConfigPopup";
    static components = {
        Dialog,
    };
    static props = ["close"];

    setup() {
        super.setup();  
        this.pos = usePos(); 
        this.action = useService("action") 
        this.dialog = useService("dialog");
        this.orm = useService("orm");  
    }

    async create_coupon(){
        const record = await makeActionAwaitable(
            this.action,
            "pos_orders_all.gift_coupon_create_gift_card",
            {
                props: { resId: 0 },
            }
        );
        if(record){
            this.dialog.add(AfterCreateCouponPopup,{'output':record.data});
                
            this.props.close();
        }
        this.props.close();
    }

    select_coupon(){
        const order = this.pos.get_order();
        if(order){
            var orderlines = order.get_orderlines();
            var self = this;
            if(order.get_is_coupon_used() == undefined){
                order.is_coupon_used = false;
            }

            if(order.is_coupon_used == true){
                this.dialog.add(AlertDialog,{
                    title: _t("Already Used !!!"),
                    body:_t("You have already use Coupon code, at a time you can use one coupon in a Single Order"),
                });
                this.props.close();
            }
            else if (order.get_partner() == null){
                this.dialog.add(AlertDialog, {
                    title: _t('Unknown Customer'),
                    body: _t('You cannot use Coupons/Gift Voucher. Select customer first.'),
                });
                this.props.close();
            }
            else if (orderlines.length === 0) {
                this.dialog.add(AlertDialog, {
                    title: _t("Empty Order"),
                    body: _t(
                        "There must be at least one product in your order before it can be validated and invoiced."
                    ),
                });
                this.props.close();
            }
            else{
                
                this.dialog.add(SelectExistingCouponPopup, {})
                
                this.props.close();
            }
        }
    }
}
