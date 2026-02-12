import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { debounce } from "@web/core/utils/timing";
import { SaleOrdersLine } from "@pos_orders_all/app/screens/product_screen/sale_orders_screen/sale_orders_line";
import { useRef, useState, Component,onWillUnmount } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { ImportSaleOrderPopup } from "@pos_orders_all/app/popup/import_sale_order_popup";

export class SaleOrderScreen extends Component {
    static components = { SaleOrdersLine, Dialog };
    static template = "pos_orders_all.SaleOrderScreen";
    static props = {
        order: {
            optional: true,
            type: [{ value: null }, Object],
        },
        close: { type: Function },
    };

    setup() {
        super.setup();
        this.pos = usePos();
        this.orm = useService("orm");
        this.dialog = useService("dialog");
        this.state = useState({all_order_data : [] || false, all_order_data_line: [] || false, query: null, selectedSaleOrder: this.props.partner,});
        this.searchWordInputRef = useRef('search-word-input-sale-order');
        this.updateOrderList = debounce(this.updateOrderList, 70);
        this.env.services.pos.get_so_line_by_id = {};
        onWillUnmount(this.updateOrderList.cancel);
    }

    importSale(order){
        let self = this;
        let pos_lines = [];
        order.order_line.forEach(function(ol) {
                pos_lines.push(self.env.services.pos.get_so_line_by_id[ol])
        });

        this.dialog.add(ImportSaleOrderPopup,{
             'order': order,
             'orderline':pos_lines,
        });
        this.props.close();
    }

    // back() {
    //      this.pos.showScreen("ProductScreen");
    // }
    async searchSaleOrder() {
        var self = this;
        var ord_list = []
        if (this.state.previousQuery != this.state.query) {
            this.state.currentOffset = 0;
        }
        let result = await this.getNewSaleOrder();
        this.state.all_order_data.pop();
        if (result){
            result.forEach(function(ol) {
                if (self.env.services.pos.get_so_by_id[ol]){
                    ord_list.push(self.env.services.pos.get_so_by_id[ol])
                }

            });
            self.state.all_order_data.push(ord_list)
            this.render(true);
            if (this.state.previousQuery == this.state.query) {
                if(result){
                    this.state.currentOffset += result.length;
                }
            } else {
                this.state.previousQuery = this.state.query;
                if(result){
                    this.state.currentOffset = result.length;
                }
            }
            return self.state.all_order_data;
        }else{
             this.get_all_order_data()
        }
        
    }

    async getNewSaleOrder() {
        var domain = [];
        const limit = 30;
        if(this.state.query) {
            domain = [["name", "ilike", this.state.query]];
            const result = await this.orm.silent.call(
                "sale.order",
                "search",
                [domain]
            );
            return result;

        }
    }

    back() {
         this.props.close();
    }

    refresh_orders(){
        this._clearSearch()
    }

    async _onPressEnterKey() {
        const result = await this.searchSaleOrder();
    }

    async updateOrderList(event) {
        this.state.query = event.target.value;
        if(!this.state.query){
            this.state.all_order_data.pop();
            this.get_all_order_data();
            this.render();
        } else{
            this._onPressEnterKey();
            this.render(true);
        }
    }

    async _clearSearch() {
        this.searchWordInputRef.el.value = "";
        this.state.query = "";
        this._onPressEnterKey();
        this.render(true);
    }

    clickSaleOrder(order) {
        if (this.state.selectedSaleOrder === order) {
            this.state.selectedSaleOrder = null;
        } else {
            this.state.selectedSaleOrder = order;
        }
        this.render();
    }

    async get_current_day() {
        let self = this;
        let days = self.pos.config.load_orders_days;
        let today = new Date();
        if(days > 0){
            today.setDate(today.getDate() - days);
        }
        let dd = today.getDate();
        let mm = today.getMonth()+1; //January is 0!
        let yyyy = today.getFullYear();
        if(dd<10){
            dd='0'+dd;
        }
        if(mm<10){
            mm='0'+mm;
        }
        today = yyyy+'-'+mm+'-'+dd;
        return today;
    }

    async get_orders_domain(){
        let self = this;
        let pos_config = self.pos.config;
        let today = await self.get_current_day();
        let days = pos_config.load_orders_days;
        let is_draft_sent= pos_config.load_draft_sent;
        if(days > 0)
        {
            if(is_draft_sent){
                return [['date_order', '>=',today],['state','in',['draft','sent']]];
            }
            else{
                return [['date_order', '>=',today]];
            }
        }
        else{
            if(is_draft_sent){
                return [['state','in',['draft','sent']]];
            }else{
                return [['state','not in',['cancel']]];
            }
        }
    }

    async get_all_order_data () {
        let self = this;
        let sale_domain = await self.get_orders_domain();

        let load_orders = [];
        let load_orders_line = [];
        let order_ids = [];
        try {
            await self.env.services.orm.call("sale.order", "search_read", [sale_domain]).then(function(output) {
                load_orders = output;
                self.env.services.pos.get_so_by_id = {};
                load_orders.forEach(function(order) {
                    order_ids.push(order.id)
                    self.env.services.pos.get_so_by_id[order.id] = order;
                });
                let fields_domain = [['order_id','in',order_ids]];

                self.env.services.orm.call("sale.order.line", "search_read", [fields_domain]).then(function(output1) {
                    load_orders_line = output1;

                    self.saleorders = load_orders;
                    self.so_lines = output1;
                    
                    output1.forEach(function(ol) {
                        self.env.services.pos.get_so_line_by_id[ol.id] = ol;
                    });
                });
            });
            if(this.state.all_order_data.length == 0){
                this.state.all_order_data.push(load_orders)
            }
        }catch (error) {
            if (error.message.code < 0) {

                return this.dialog.add(AlertDialog, {
                    title: _t('Unknown customer'),
                    body: _t('You cannot Create sale Order. Select customer first.'),
                });
            } else {
                throw error;
            }
        }
    }

}

