import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

export class SelectExistingCouponPopup extends Component {
    static template = "pos_orders_all.SelectExistingCouponPopup";
    static components = {
        Dialog,
    };
    static props = ["close"];
    setup() {
        super.setup();
        this.pos = usePos();
        this.orm = useService("orm");
        this.inputRef = useRef("input");
        this.state = useState({ inputValue: "" });
        this.dialog = useService("dialog");
        onMounted(this.onMounted);
    }
    onMounted() {
        this.inputRef.el.focus();
        this.inputRef.el.select();
    }
    confirm() {
        this.apply_coupon()
        this.props.close();
    }

    close() {
        this.props.close();
    }

   async apply_coupon () {
        let self = this;
        let order = this.pos.get_order();
        // if(order){
        let orderlines = order.get_orderlines();
        let entered_code = this.state.inputValue.trim();
        let partner_id;
        let coupon_applied = true;
        var gift_coupon = this.pos.models['pos.gift.coupon'].filter((p) => p.c_barcode === entered_code);
        // var gift_coupon = coupons.
        if(gift_coupon.length > 0){
            await this.verify_gift_coupon(order, gift_coupon[0]);
            this.props.close();
        }
        else{
            return this.dialog.add(AlertDialog, {
                title: _t('Invalid Code !!!'),
                body: _t("Voucher Code Entered by you is Invalid. Enter Valid Code..."),
            });
        }
    }

    async verify_gift_coupon(order, output){
        let expiry = output.expiry_date;
        let exp_dt_true = output.exp_dat_show;
        let d = new Date();
        
        expiry = new Date(expiry)
        if (exp_dt_true && d > expiry){
            return this.dialog.add(AlertDialog, {
                title: _t('Expired'),
                body: _t("The Coupon You are trying to apply is Expired"),
            });
            this.props.close();
        }
        
        let coupon_count = output.coupon_count;
        let coupon_times = output.coupon_apply_times;
        if (coupon_count > coupon_times){ // maximum limit
            return this.dialog.add(AlertDialog,  {
                title: _t('Maximum Limit Exceeded !!!'),
                body: _t("You already exceed the maximum number of limit for this Coupon code"),
            });
            this.props.close();
        }

        let partner_true = output.partner_true;
        let partner_id = order.get_partner();
        let gift_partner_id = output.partner_id;
        if (partner_true == true && gift_partner_id.id != partner_id.id){
            return this.dialog.add(AlertDialog, {
                title: _t('Invalid Customer !!!'),
                body: _t("This Gift Coupon is not applicable for this Customer"),
            });
            
        }

        let amount = output.amount;
        let used = output.used;
        let amount_type = output.amount_type
        let apply_coupon_on = output.apply_coupon_on;
        let total_amount = 0.0;
        if(amount_type == 'per'){
            if(apply_coupon_on == 'taxed')
            {
                total_amount = order.get_total_with_tax();
            }
            amount = (total_amount * output.amount)/100;
        }else{
            amount = amount;
        }

        let current_date = new Date().toUTCString();
        var product = output.product_id
        if(product == undefined){
            return this.dialog.add(AlertDialog, {
                title: _t('Product Not Available !!!'),
                body: _t("Gift Product Not available in POS."),
            });
            this.props.close();
        }
        let is_categ = output.is_categ;
        let categ_ids = output.categ_ids;
        let categ_amount = 0.0;
        let order_total = order.get_total_with_tax();
        let categ_total = 0;
        if(categ_ids.length > 0 && is_categ){
            orderlines.forEach(function (line) {
                categ_ids.forEach(function (c_id) {
                    if(line.product_id.pos_categ_ids){
                        line.product_id.raw.pos_categ_ids.forEach(function (pos_catge_id) {

                            if(pos_catge_id == c_id){
                                if(amount_type == 'per'){
                                    if(apply_coupon_on == 'taxed'){
                                        let tt =  parseFloat(line.get_tax() + line.get_display_price())
                                        categ_amount += (tt * output[1])/100;
                                    }
                                    else{
                                        categ_amount +=  (line.get_base_price() * output[1])/100;
                                    }
                                }else{
                                    categ_amount =  output[1];
                                }
                                categ_total +=  parseFloat(line.get_tax() + line.get_display_price());
                            }
                        });
                    }
                });
            });
            amount = categ_amount;
            if(amount <= 0 ){
                return this.dialog.add(AlertDialog,  {
                    title: _t('Invalid Amount !!!'),
                    body:_t("Coupon is not applicable here."),
                });

            }
            order_total = categ_total;
            if(order_total < amount){
               return this.dialog.add(AlertDialog,  {
                    title: _t('Invalid Amount !!!'),
                    body:_t("Coupon Amount is greater than order amount"),
                });
            }
            this.props.close();
        }
        let max_amount = output.max_amount;
        if(max_amount == 0){
            return this.dialog.add(AlertDialog,  {
                title: _t('Discount Limit Exceeded !!!'),
                body: _t("Discount amount is higher than maximum amount of this coupon."),
            });
            this.props.close();
        }
        
        if(max_amount >= amount){
            let update_coupon_amount = max_amount - amount
            order.coup_maxamount = update_coupon_amount;
            let total_val = total_amount - amount;
            // let product = self.pos.db.get_product_by_id(product_id);
            let selectedOrder = this.pos.get_order();
            amount = amount > order_total ? order_total : amount
            const newLineValues = {
                product_id: product,
                description: product.display_name,
                qty: 1.0,
                price_unit: -amount,

            };
            await this.pos.addLineToCurrentOrder(newLineValues, {}, false);

            // order.set_is_coupon_used(true);
            // order.get_selected_orderline().set_is_coupon_line(true)
            order.update({ coupon_id: output });
            output.coupon_count += 1;
            this.props.close();
            
        }else {
            var max = max_amount;
            let update_coupon_amount = max_amount - max

            order.coup_maxamount = update_coupon_amount;
            let total_val = total_amount - max_amount;
            let selectedOrder = this.pos.get_order();
            max_amount = max_amount > order_total ? order_total : max_amount
            const newLineValues = {
                product_id: product,
                description: product.display_name,
                qty: 1.0,
                price_unit: -max_amount,

            };
            await this.pos.addLineToCurrentOrder(newLineValues, {}, false);


            // selectedOrder.add_product(product, {
            //     price: -max_amount,
            //     quantity: 1.0,
            // });
            // order.set_is_coupon_used(true);
            order.update({ coupon_id: output });
            output.max_amount = update_coupon_amount
            output.coupon_count += 1;
            this.props.close();
            
        }
    }
}            