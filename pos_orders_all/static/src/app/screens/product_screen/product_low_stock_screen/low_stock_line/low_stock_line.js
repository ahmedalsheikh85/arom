import { registry } from "@web/core/registry";
import { Component } from "@odoo/owl";

export class LowStockLine extends Component {
    static template = "pos_orders_all.LowStockLine";
    static props = ["product"]
};
