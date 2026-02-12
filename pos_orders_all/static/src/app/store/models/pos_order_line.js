import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { patch } from "@web/core/utils/patch";
import { roundPrecision as round_pr, floatIsZero } from "@web/core/utils/numbers";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { parseFloat as oParseFloat } from "@web/views/fields/parsers";
import {
    getTaxesAfterFiscalPosition,
    getTaxesValues,
} from "@point_of_sale/app/models/utils/tax_utils";
import { formatCurrency } from "@point_of_sale/app/models/utils/currency";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";

patch(PosOrderline.prototype, {

    setup(vals) {
        super.setup(...arguments);
        this.original_line_id = this.original_line_id || false;
        this.discount_line_type = this.config.discount_type;
        this.is_coupon_line = this.is_coupon_line || false;
    },

    set_is_coupon_line(is_coupon_line){
        this.is_coupon_line = is_coupon_line;
    },

    get_is_coupon_line(is_coupon_line){
        return this.is_coupon_line;
    },


    setOptions(options) {
        this.discount_line_type = this.config.discount_type
        return super.setOptions(...arguments);
    },
    set_discount(discount){
        var parsed_discount =
            typeof discount === "number"
                ? discount
                : isNaN(parseFloat(discount))
                ? 0
                : oParseFloat("" + discount);
        if (parsed_discount < 0) {
            this.discount = 0;
        } else {
            if (this.refunded_orderline_id){
                if(this.discount){
                    
                    if (this.discount_line_type == 'Percentage'){
                        var disc = Math.min(Math.max(parseFloat(parsed_discount) || 0, 0),100);
                    }
                    if (this.discount_line_type == 'fixed' || this.discount_type == 'Fixed'){
                        var disc = parsed_discount || 0;
                    }
                }

            }
            else{
                if (this.config.discount_type == 'percentage'){
                    var disc = Math.min(Math.max(parseFloat(parsed_discount) || 0, 0),100);
                }
                if (this.config.discount_type == 'fixed'){
                    var disc = parsed_discount || 0;
                }
            }
            this.discount = disc;
            this.discountStr = '' + disc;
        }
    },
    get_base_price(){
        var rounding = this.currency.rounding;
        if (this.config.discount_type == 'percentage'){
            return round_pr(this.get_unit_price() * this.get_quantity() * (1 - this.get_discount()/100), rounding);
        }
        if (this.config.discount_type == 'fixed' ){
            return round_pr((this.get_unit_price()* this.get_quantity())-(this.get_discount()), rounding);  
        }
    },

    get_all_prices(qty = this.get_quantity()) {
        const product = this.get_product();
        const priceUnit = this.get_unit_price();
        const discount = this.get_discount();
        let priceUnitAfterDiscount;
        if (this.config.discount_type == 'percentage'){
            priceUnitAfterDiscount = priceUnit * (1.0 - discount / 100.0);
        }

        if (this.config.discount_type == 'fixed'){
            priceUnitAfterDiscount = priceUnit - discount;
        }
       

        let taxes = this.tax_ids || product.taxes_id;

        // Fiscal position.
        const fiscalPosition = this.order_id.fiscal_position_id;
        if (fiscalPosition) {
            taxes = getTaxesAfterFiscalPosition(taxes, fiscalPosition, this.models);
        }

        const taxesData = getTaxesValues(
            taxes,
            priceUnitAfterDiscount,
            qty,
            product,
            this.config._product_default_values,
            this.company,
            this.currency
        );
        const taxesDataBeforeDiscount = getTaxesValues(
            taxes,
            priceUnit,
            qty,
            product,
            this.config._product_default_values,
            this.company,
            this.currency
        );

        // Tax details.
        const taxDetails = {};
        for (const taxData of taxesData.taxes_data) {
            taxDetails[taxData.id] = {
                amount: taxData.tax_amount,
                base: taxData.base,
            };
        }
        return {
            priceWithTax: taxesData.total_included,
            priceWithoutTax: taxesData.total_excluded,
            priceWithTaxBeforeDiscount: taxesDataBeforeDiscount.total_included,
            priceWithoutTaxBeforeDiscount: taxesDataBeforeDiscount.total_excluded,
            tax: taxesData.total_included - taxesData.total_excluded,
            taxDetails: taxDetails,
            taxesData: taxesData.taxes_data,
        };
    },

    
    get_orderline_discount_type(){
        return this.config.discount_type;
    },

    getPriceString(){
        if (this.config.discount_type == 'fixed'){
            return this.comboLines && this.comboLines.length > 0
            ? // empty string if it is a combo parent line
            ""
            : formatCurrency(this.get_display_price(), this.currency);
        }else{
            return this.get_discount_str() === "100"
            ? // free if the discount is 100
            _t("Free")
            : (this.comboLines && this.comboLines.length > 0)
            ? // empty string if it is a combo parent line
            ""
            : formatCurrency(this.get_display_price(), this.currency);
        }
    },

    getDisplayData() {
        return {
            productName: this.get_full_product_name(),
            price: this.getPriceString(),
            qty: this.get_quantity_str(),
            unit: this.product_id.uom_id ? this.product_id.uom_id.name : "",
            unitPrice: formatCurrency(this.get_unit_display_price(), this.currency),
            oldUnitPrice: this.get_old_unit_display_price()
                ? formatCurrency(this.get_old_unit_display_price(), this.currency)
                : "",
            discount: this.get_discount_str(),
            customerNote: this.get_customer_note() || "",
            internalNote: this.getNote(),
            comboParent: this.combo_parent_id?.get_full_product_name?.() || "",
            packLotLines: this.pack_lot_ids.map(
                (l) =>
                    `${l.pos_order_line_id.product_id.tracking == "lot" ? "Lot Number" : "SN"} ${
                        l.lot_name
                    }`
            ),
            price_without_discount: formatCurrency(
                this.getUnitDisplayPriceBeforeDiscount(),
                this.currency
            ),
            discount_type : this.get_orderline_discount_type(),
            line_discount_type : this.config.discount_type,
            taxGroupLabels: [
                ...new Set(
                    this.product_id.taxes_id
                        ?.map((tax) => tax.tax_group_id.pos_receipt_label)
                        .filter((label) => label)
                ),
            ].join(" "),
        };
    },

    get_display_price_one(){
        var rounding = this.pos.currency.rounding;
        var price_unit = this.get_unit_price();
        if (this.pos.config.iface_tax_included !== 'total') {

            if(this.discount_line_type){
                if (this.discount_line_type == 'Percentage')
                {
                    return round_pr(price_unit * (1.0 - (this.get_discount() / 100.0)), rounding);
                }
                if (this.discount_line_type == 'fixed' || this.discount_line_type == 'Fixed')
                {
                    return round_pr(price_unit  - (this.get_discount()/this.get_quantity()), rounding);
                }
            }
            else{

                if (this.pos.config.discount_type == 'percentage')
                {
                    return round_pr(price_unit * (1.0 - (this.get_discount() / 100.0)), rounding);
                }
                if (this.pos.config.discount_type == 'fixed')
                {
                    return round_pr(price_unit  - (this.get_discount()/this.get_quantity()), rounding);
                }
            }   

        } else {
            var product =  this.get_product();
            var taxes_ids = product.taxes_id;
            var taxes =  this.pos.taxes;
            var product_taxes = [];

            _(taxes_ids).each(function(el){
                product_taxes.push(_.detect(taxes, function(t){
                    return t.id === el;
                }));
            });

            var all_taxes = this.compute_all(product_taxes, price_unit, 1, this.pos.currency.rounding);
            if (this.discount_line_type){
                if (this.discount_line_type == 'Percentage')
                {
                    return round_pr(all_taxes.total_included * (1 - this.get_discount()/100), rounding);
                }
                if (this.discount_line_type == 'fixed' || this.discount_line_type == 'Fixed')
                {
                    return round_pr(all_taxes.total_included  - (this.get_discount()/this.get_quantity()), rounding);
                }
            }else{
                if (this.pos.config.discount_type == 'percentage')
                {
                    return round_pr(all_taxes.total_included * (1 - this.get_discount()/100), rounding);
                }
                if (this.pos.config.discount_type == 'fixed')
                {
                    return round_pr(all_taxes.total_included  - (this.get_discount()/this.get_quantity()), rounding);
                }
            }   
        }
    },


    
});

patch(Orderline, {
    props: {
        ...Orderline.props,
        line: {
            ...Orderline.props.line,
            shape: {
                ...Orderline.props.line.shape,
                line_discount_type: { type: String, optional: true },
                discount_type: { type: String, optional: true },
            },
        },
    },
});