import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";
import { roundPrecision as round_pr, floatIsZero } from "@web/core/utils/numbers";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import {
    getTaxesAfterFiscalPosition,
    getTaxesValues,
} from "@point_of_sale/app/models/utils/tax_utils";
import { formatCurrency } from "@point_of_sale/app/models/utils/currency";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
import { accountTaxHelpers } from "@account/helpers/account_tax";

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
        json.date = this.date_order;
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
            
            // if (name) {
                JsBarcode(canvas, name);
                self.barcode = canvas.toDataURL("image/png");
            // }
            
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

    get taxTotals() {
        if (this.config !== undefined){
            const currency = this.config.currency_id;
            const company = this.company;
            const extraValues = { currency_id: currency };
            const orderLines = this.lines;
            const isRefund = this._isRefundOrder();
            const documentSign = isRefund ? -1 : 1;

            const baseLines = [];
            for (const line of orderLines) {
                let taxes = line.tax_ids;
                if (this.fiscal_position_id) {
                    taxes = getTaxesAfterFiscalPosition(taxes, this.fiscal_position_id, this.models);
                }
                baseLines.push(
                    accountTaxHelpers.prepare_base_line_for_taxes_computation(line, {
                        ...extraValues,
                        quantity: documentSign * line.qty,
                        tax_ids: taxes,
                        discount_type: line.discount_line_type,
                    })
                );
            }
            accountTaxHelpers.add_tax_details_in_base_lines(baseLines, company);
            accountTaxHelpers.round_base_lines_tax_details(baseLines, company);

            // For the generic 'get_tax_totals_summary', we only support the cash rounding that round the whole document.
            let cashRounding =
                !this.config.only_round_cash_method && this.config.cash_rounding
                    ? this.config.rounding_method
                    : null;

            const taxTotals = accountTaxHelpers.get_tax_totals_summary(baseLines, currency, company, {
                cash_rounding: cashRounding,
            });

            cashRounding = this.config.rounding_method;
            taxTotals.order_sign = documentSign;
            taxTotals.order_total =
                taxTotals.total_amount_currency - (taxTotals.cash_rounding_base_amount_currency || 0.0);
            taxTotals.order_rounding = taxTotals.cash_rounding_base_amount_currency || 0.0;
            taxTotals.order_to_pay = taxTotals.total_amount_currency;

            // Compute the amount left to pay (exclude the payment line for change).
            let amountPaid = 0.0;
            for (const payment of this.payment_ids) {
                if (payment.is_done() && !payment.is_change) {
                    amountPaid += documentSign * payment.get_amount();
                }
            }

            // Compute the cash rounding amounts.
            // Basically, we have to determine if the residual amount if due to a cash rounding or not.
            let amountLeft = taxTotals.total_amount_currency - amountPaid;
            if (
                this.config.cash_rounding &&
                cashRounding &&
                this.payment_ids.some((x) => x.payment_method_id.is_cash_count)
            ) {
                if (!floatIsZero(amountLeft, this.currency.decimal_places)) {
                    const roundingMethod = cashRounding.rounding_method;
                    let lowerBound = 0.0;
                    let upperBound = 0.0;
                    if (roundingMethod === "UP") {
                        // Paid 15.70. It can be a cash rounding if in [15.66, 15.70].
                        lowerBound = -cashRounding.rounding + this.currency.rounding;
                    } else if (roundingMethod === "DOWN") {
                        // Paid 15.70. It can be a cash rounding if in [15.70, 15.74].
                        upperBound = cashRounding.rounding - this.currency.rounding;
                    } else if (roundingMethod === "HALF-UP") {
                        // Paid 15.70. It can be a cash rounding if in [15.66, 15.74].
                        const halfUpDelta =
                            this.currency.rounding *
                            Math.ceil(cashRounding.rounding / this.currency.rounding / 2);
                        lowerBound = -halfUpDelta;
                        upperBound = halfUpDelta;
                    }
                    const amountLeftWithRounding = amountLeft - taxTotals.order_rounding;
                    if (
                        (lowerBound < amountLeftWithRounding && amountLeftWithRounding < upperBound) ||
                        floatIsZero(
                            lowerBound - amountLeftWithRounding,
                            this.currency.decimal_places
                        ) ||
                        floatIsZero(upperBound - amountLeftWithRounding, this.currency.decimal_places)
                    ) {
                        taxTotals.payment_cash_rounding_amount_currency = -amountLeft;
                        taxTotals.order_rounding -= amountLeft;
                        taxTotals.order_to_pay -= amountLeft;
                        amountLeft = 0.0;
                    }
                }
            }

            if (!floatIsZero(Math.min(0, amountLeft), this.currency.decimal_places)) {
                taxTotals.order_change = -amountLeft;
            }

            if (floatIsZero(taxTotals.order_rounding, this.currency.decimal_places)) {
                delete taxTotals.order_rounding;
            }

            return taxTotals;
        }
        else{
            return []
        }
    },

});