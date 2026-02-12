import { PartnerList } from "@point_of_sale/app/screens/partner_list/partner_list";
import { patch } from "@web/core/utils/patch";

patch(PartnerList.prototype, {
    async getNewPartners() {
    let domain = [["is_scenting_customer", "=", false]];
    const limit = 30;
    if (this.state.query) {
        const search_fields = [
            "name",
            "parent_name",
            ...this.getPhoneSearchTerms(),
            "email",
            "barcode",
            "street",
            "zip",
            "city",
            "state_id",
            "country_id",
            "vat",
        ];
        domain = [
            ...Array(search_fields.length - 1).fill("|"),
            ...search_fields.map((field) => [field, "ilike", this.state.query + "%"]),
            ["is_scenting_customer", "=", false],
        ];
    }

    const result = await this.pos.data.searchRead("res.partner", domain, [], {
        limit: limit,
        offset: this.state.currentOffset,
    });

    return result;
}

});
