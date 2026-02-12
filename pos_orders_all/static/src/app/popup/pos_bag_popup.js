/** @odoo-module */

import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";

export class PosBagPopup extends Component {
    static template = "pos_orders_all.PosBagPopup";
    static components = {
        Dialog,
    };
    static props = ["close","products", "product_image"];

    setup() {
        this.pos = usePos(); 
    }

    close() {
        this.props.close();
    }


    async click_on_bag_product(event) {
        var self = this;
        var bag_id = parseInt(event.currentTarget.dataset['productId'])
        var product = this.props.products.filter((p) => p.id === bag_id);
        const newLineValues = {
            product_id: product[0],
            description: product[0].display_name,
        };
        await this.pos.addLineToCurrentOrder(newLineValues, {}, false);
        this.props.close();
    }
}
