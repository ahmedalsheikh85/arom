import { Dialog } from "@web/core/dialog/dialog";
import { Component, onMounted, useRef, useState, useSubEnv } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

export class SaleOrderDetailPopup extends Component {
    static template = "pos_orders_all.SaleOrderDetailPopup";
    static components = {
        Dialog,
    };
    static props = {
        
        order: Object,
        orderline: Object,
        getPayload: { type: Function },
        close: { type: Function },
   
    };
    close() {
        this.props.close();
    }
}