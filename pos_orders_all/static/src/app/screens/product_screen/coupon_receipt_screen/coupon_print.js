/** @odoo-module */

import { registry } from "@web/core/registry";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component, onMounted } from "@odoo/owl";

export class CouponPrint extends Component {
    static template = "pos_orders_all.CouponPrint";
    static props = ["data","formatCurrency"]
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        var self = this;
		var order = this.pos.get_order();
		var number_bar = this.props.data.coup_code;
		
    }
    issue_date(){
    	var date = this.props.data.issue_date
    	return date.c.day + "/" + date.c.month + "/" + date.c.year;
    }
    expiry_date(){
    	var date = this.props.data.expiry_date
    	if(date){
    		return date.c.day + "/" + date.c.month + "/" + date.c.year;	
    	}else{
    		return false;
    	}

    	
    }

    coupon_render_env() {
		var data= this.props.data;
		var vals = {
			widget: this,
			pos: this.env.pos,
			name: data.name,
			issue: this.issue_date(),
			expire : this.expiry_date(),
			amount : data.amount,
			number : data.c_barcode,
			am_type : data.amount_type,
		}
		return vals;
	}  
}

registry.category("pos_screens").add("CouponPrint", CouponPrint);


