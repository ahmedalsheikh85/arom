import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { patch } from "@web/core/utils/patch";
import { Component } from "@odoo/owl";
import { getOnNotified } from "@point_of_sale/utils";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

patch(ProductScreen.prototype, {
    setup() {
        super.setup();
    	var self = this;
    	self.pos.onNotified = getOnNotified(self.pos.bus, self.pos.config.access_token);
        if (self.pos.config.display_stock){
            self.pos.onNotified("PRODUCT_MODIFIED", (payload) => {
        		self.pos.models.loadData(payload);
        		if (payload['product.product'][0]){
                    self.pos.models['product.product'].getBy('id',payload['product.product'][0].id)
        		}
            });
        }
    },

    async addProductToOrder(product) {
        let self = this;
        let pos_config = self.pos.config;
        let allow_order = pos_config.pos_allow_order;
        let deny_order= pos_config.pos_deny_order || 0;
        let call_super = true;
        let order_lines = this.currentOrder.lines;
        let order_line = false
        for (let index = 0; index < order_lines.length; index++) {
            const element = order_lines[index];
            if (product.id === element.product_id.id) {
                order_line = element;
                break;
            }
        }

        
        
        if(true){
            if (allow_order == false){
                if (pos_config.pos_stock_type == 'onhand'){
                    if ( product.bi_on_hand <= 0 ){
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " is Out of Stock."),
                        });
                    }
                    if (order_line && order_line.qty + 1 > product.bi_on_hand) {
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " ordered quantity is more than what in stock."),
                        });
                    }
                }
                if (pos_config.pos_stock_type == 'available'){
                    if ( product.bi_available <= 0 ){
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " is Out of Stock."),
                        });
                    }
                    if (order_line && order_line.qty + 1 > product.bi_available) {
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " ordered quantity is more than what in stock."),
                        });
                    }
                }
            }else{
                if (pos_config.pos_stock_type == 'onhand'){
                    if ( product.bi_on_hand <= deny_order ){
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " is Out of Stock."),
                        });
                    }
                    if (order_line && order_line.qty + 1 > product.bi_on_hand) {
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " ordered quantity is more than what in stock."),
                        });
                    }
                }
                if (pos_config.pos_stock_type == 'available'){
                    if ( product.bi_available <= deny_order ){
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " is Out of Stock."),
                        });
                    }
                    if (order_line && order_line.qty + 1 > product.bi_available) {
                        call_super = false;
                        return this.dialog.add(AlertDialog, {
                            title: _t('Deny Order'),
                            body: _t("Deny Order" + "(" + product.display_name + ")" + " ordered quantity is more than what in stock."),
                        });
                    }
                }
            }
        }
        if(call_super){
            return super.addProductToOrder(...arguments);
        }else{
            return false;
        }

        
    },

    get productsToDisplay() {
        let self = this;
        let prods = super.productsToDisplay;
        let location = self.pos.models["stock.location"].getAll();
        let config = self.pos.config;
        let color_background = config.color_background;
        let font_color = config.font_background;

        // if(config.pos_stock_type == 'onhand' || config.pos_stock_type == 'available'){
        //     if (config.stock_position == 'top_left'){
        //         if(color_background){
        //             $('.qty-left-label').css('background-color', color_background);
        //             $('.qty-left-label').css('color', font_color);
        //             $('.qty-image-label').css('background-color', color_background);
        //             $('.qty-image-label').css('color', font_color);
        //         }
        //         else{
        //             $('.qty-left-label').css('background-color', "#4caf50");
        //             $('.qty-left-label').css('color', "#ffffff");
        //             $('.qty-image-label').css('background-color', "#4caf50");
        //             $('.qty-image-label').css('color', "#ffffff");
        //         }
        //     }
        //     if (config.stock_position == 'top_right'){
        //         if(color_background){
        //             $('.qty-tright-label').css('background-color', color_background);
        //             $('.qty-tright-label').css('color', font_color);
        //         }
        //         else{
        //             $('.qty-tright-label').css('background-color', "#4caf50");
        //             $('.qty-tright-label').css('color', "#ffffff");
        //         }
        //     }
        //     if (config.stock_position == 'bottom_right'){
        //         if(color_background){
        //             $('.qty-bright-label').css('background-color', color_background);
        //             $('.qty-bright-label').css('color', font_color);
        //         }
        //         else{
        //             $('.qty-bright-label').css('background-color', "4caf50");
        //             $('.qty-bright-label').css('color', "ffffff");
        //         }
        //     }
        // }
        if (config.show_stock_location == 'specific'){
            if (config.pos_stock_type == 'onhand'){
                prods.forEach((prd) => {
                    prd['bi_on_hand'] = 0;
                    let loc_onhand = JSON.parse(prd.quant_text);
                    for(var k in loc_onhand){
                        if(location[0]['id'] == parseInt(k)){
                            prd['bi_on_hand'] = loc_onhand[k][0];
                        }
                    }
                });
                this.pos.synch.is_sync = false
            }
            if (config.pos_stock_type == 'available'){
                prods.forEach((prd) => {
                    let loc_available = JSON.parse(prd.quant_text);
                    prd['bi_available'] = 0;
                    let total = 0;
                    let out = 0;
                    let inc = 0;

                    for(var k in loc_available){
                        if(location[0]['id'] == parseInt(k)){
                            total += loc_available[k][0];
                            if(loc_available[k][1]){
                                out += loc_available[k][1];
                            }
                            if(loc_available[k][2]){
                                inc += loc_available[k][2];
                            }
                            let final_data = (total + inc)
                            prd['bi_available'] = final_data;
                            prd['virtual_available'] = final_data;
                        }
                    }
                });
            }
        }
        else{
            prods.forEach((prd) => {
                prd['bi_on_hand'] = (prd.qty_available);
                prd['bi_available'] = (prd.virtual_available);
            });
        }
        return prods
    }

});
