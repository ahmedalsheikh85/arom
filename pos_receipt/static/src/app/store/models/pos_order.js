import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";
import { session } from '@web/session';
import { roundPrecision as round_pr, floatIsZero } from "@web/core/utils/numbers";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { user } from "@web/core/user";
import { formatDateTime } from "@web/core/l10n/dates";
import {
    getTaxesAfterFiscalPosition,
    getTaxesValues,
} from "@point_of_sale/app/models/utils/tax_utils";
import { formatCurrency } from "@point_of_sale/app/models/utils/currency";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
import { accountTaxHelpers } from "@account/helpers/account_tax";
const { DateTime } = luxon;
patch(PosOrder.prototype, {
	setup(vals) {
        super.setup(vals);
        this.total_qty = this.total_qty || 0;
        this.barcode = this.barcode || "";
        this.return_order_ref = this.return_order_ref || false;
        this.imported_sales = this.imported_sales || [];
        this.discount_type = this.config.discount_type;
        this.is_coupon_used = this.is_coupon_used || false;
        this.coupon_id = this.coupon_id || false;
        this.coup_maxamount = this.coup_maxamount || false;
        this.set_barcode();
    },

    set_is_coupon_used(is_coupon_used){
        this.is_coupon_used = is_coupon_used;
    },

    get_is_coupon_used(){
        return this.is_coupon_used;
    },

    set_total_qty(total_qty){
        this.total_qty = total_qty;
    },

    get_total_qty(){
        return this.total_qty;
    },
    
    get_total_qty_value(){
        let lines =  this.get_orderlines();
        var total_qty = 0;
        lines.map((line) => total_qty += line.qty)
        return total_qty
        
    },

    export_for_printing(baseUrl, headerData) {
        const json = super.export_for_printing(...arguments);
        json.total_qty = this.get_total_qty_value()|| 0;
        json.barcode = this.barcode;
        json.headerData.branch = this.config_id.name;
        json.headerData.client = json.partner;
        console.log(this);
        console.log(json);
        json.headerData.qr_code = json.qr_code;
        // Remove 'order' and 'طلب' from the name before assigning to receipt_number
        let receiptNumber = json.name.replace(/Order/gi, '').replace(/طلب/gi, '').trim();
        json.headerData.receipt_number = receiptNumber;
        json.order_number = this.name;
        
        
        
        if (this.date_order) {
        json.date = formatDateTime(
            DateTime.fromISO(this.date_order.replace(" ", "T"), { zone: "utc" }).setZone(user.tz)
        );
        json.headerData.date = json.date;
    }
        if (this.refunded_order_id) {
            json.headerData.is_refund = true;
        }
        else {
            json.headerData.is_refund = false;
        }

        return json;
    },

    set_barcode(){
        var self = this; 
        if(!self.barcode) {  
            // var temp = Math.floor(100000000000+ Math.random() * 9000000000000)
            // self.barcode =  temp.toString();
            var canvas = document.createElement('canvas');
            var name = self.name.replace(/[^0-9-]/g, '');

            console.log("name");
            console.log(self.name);
            
            console.log(name);
            
            if (name) {
                JsBarcode(canvas, name);
                self.barcode = canvas.toDataURL("image/png");
            }
            
        }
        
    },

    set_return_order_ref(return_order_ref) {
        this.return_order_ref = return_order_ref;
    },

    set_imported_sales(so){
        let sale = so.toString();
        if(!this.imported_sales.includes(sale))
            this.imported_sales += sale+',';
    },

    get_imported_sales(){
        return this.imported_sales;
    },

    product_total(){
        let order = this.pos.get_order();
        var orderlines = order.get_orderlines();
        return orderlines.length;
    },

    set_interval(interval){
        this.interval=interval;
    },

    set_orderline_options(orderline,options){
        super.set_orderline_options(...arguments);
        if(options.discount_type){
            orderline.discount_type = options.discount_type
            this.discount_type = this.config.discount_type
        }
    },
    get_fixed_discount(){
        var total=0.0;
        var i;
        var orderlines = this.get_orderlines()
        for(i=0;i<orderlines.length;i++) 
        {   
            total = total + parseFloat(orderlines[i].discount);
        }
        return total
    },

    doNotAllowRefundAndSales() {
        return true;
    },

    get_total_discount(){
        var self = this;
        const ignored_product_ids = this._get_ignored_product_ids_total_discount();
        return round_pr(this.lines.reduce((sum, orderLine) => {
            if (!ignored_product_ids.includes(orderLine.product_id.id)) {
	            if(orderLine.discount_type){
	                if (orderLine.discount_type == "Percentage"){
	                    sum += parseFloat(orderLine.get_unit_price() * (orderLine.get_discount()/100) * orderLine.get_quantity());
	                    if (orderLine.display_discount_policy() === 'without_discount'){
	                        sum += parseFloat(((orderLine.get_lst_price() - orderLine.get_unit_price()) * orderLine.get_quantity()));
	                    }
	                    return sum;
	                }
	                else{
	                    sum += parseFloat(orderLine.get_discount());
	                    if (orderLine.display_discount_policy() === 'without_discount'){
	                        sum += parseFloat(((orderLine.get_lst_price() - orderLine.get_unit_price()) * orderLine.get_quantity()));
	                    }
	                    return sum;
	                }
	            }
	            else{
	                if (self.config.discount_type == 'percentage'){
	                    sum += parseFloat(orderLine.get_unit_price() * (orderLine.get_discount()/100) * orderLine.get_quantity());
	                    if (orderLine.display_discount_policy() === 'without_discount'){
	                        sum += parseFloat(((orderLine.get_lst_price() - orderLine.get_unit_price()) * orderLine.get_quantity()));
	                    }
	                    return sum;
	                }
	                if(self.config.discount_type == 'fixed'){
	                    sum += parseFloat(orderLine.get_discount());
	                    if (orderLine.display_discount_policy() === 'without_discount'){
	                        sum += parseFloat(((orderLine.get_lst_price() - orderLine.get_unit_price()) * orderLine.get_quantity()));
	                    }
	                    return sum;
	                }
	            }
	        }
	        return sum
        }, 0), this.currency.rounding);
    },

   

});