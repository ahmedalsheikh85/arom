import { patch } from "@web/core/utils/patch";
import { ProductCard } from "@point_of_sale/app/generic_components/product_card/product_card";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component, onMounted, markup, useRef } from "@odoo/owl";
import { getOnNotified} from "@point_of_sale/utils";


patch(ProductCard.prototype, {
    setup() {
        
        super.setup();
        this.pos = usePos();
        onMounted(this.onMounted);
    },

    onMounted() {
        let self = this;
        // self.change_css();
        let config = self.pos.config;
        let color_background = config.color_background;
        let bg_color = color_background ? color_background : '#4caf50' ;
        let font_color = config.font_background ? config.font_background : "#ffffff" ;
        let label = document.getElementsByClassName("qty-left-label")
        let image_label = document.getElementsByClassName("qty-image-label")
        let tright_label = document.getElementsByClassName("qty-tright-label")
        let bright_label = document.getElementsByClassName("qty-bright-label")
        if(config.pos_stock_type == 'onhand' || config.pos_stock_type == 'available'){
            if (config.stock_position == 'top_left'){
                for(var i = 0; i<label.length; i++){
                    label[i].setAttribute("style", "background-color:" + bg_color +"; color:" + font_color+";")
                }
                for(var i = 0; i<image_label.length; i++){
                    image_label[i].setAttribute("style", "background-color:" + bg_color +"; color:" + font_color+";")
                }       
            }
            if (config.stock_position == 'top_right'){
                for(var i = 0; i<tright_label.length; i++){
                    tright_label[i].setAttribute("style", "background-color:" + bg_color +"; color:" + font_color+";")
                }   
            }
            if (config.stock_position == 'bottom_right'){
                for(var i = 0; i<bright_label.length; i++){
                    bright_label[i].setAttribute("style", "background-color:" + bg_color +"; color:" + font_color+";")
                } 
            }
        }
    },

    
});