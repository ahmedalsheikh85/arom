import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";


patch(PosStore.prototype, {
    // @Override
    async processServerData() {
         await super.processServerData(...arguments);
         this.get_orders_by_id = {},
         this.get_orders_by_barcode = {},
         this.all_orders_line_list = []
    },
});