odoo.define("business_api_events.ClientDetailsEdit", function (require) {
    "use strict";

    const { _t } = require('web.core');
    const ClientDetailsEdit = require("point_of_sale.ClientDetailsEdit");
    const Registries = require("point_of_sale.Registries");

    const PosClientDetailsEdit = (ClientDetailsEdit) =>
        class extends ClientDetailsEdit {
            is_valid_phone(phone){
                try{
                    return new libphonenumber.parsePhoneNumber(phone).isValid()
                } catch(err) {
                    return false
                }
            }
            has_number(value){
                for (let index = 0; index < value.length; index++) {
                    if(!isNaN(parseInt(value[index])))
                        return true
                }
                return false
            }
            saveChanges() {
                let processedChanges = {};
                for (let [key, value] of Object.entries(this.changes)) {
                    if (this.intFields.includes(key)) {
                        processedChanges[key] = parseInt(value) || false;
                    } else {
                        processedChanges[key] = value;
                    }
                }
                if ((!this.props.partner.phone && !processedChanges.phone) ||
                    processedChanges.phone === '' ){
                    return this.showPopup('ErrorPopup', {
                      title: _t('رقم الهاتف إجباري'),
                    });
                }else if (!this.is_valid_phone(processedChanges.phone || this.props.partner.phone)){
                    return this.showPopup('ErrorPopup', {
                        title: _t('تنسيق رقم الهاتف غير صحيح'),
                        body: _t('يجب أن يكون الهاتف وفق التنسيق التالي \n الرفم + كود الدولة مثل +966545123123'),
                      });
                }
                if ((processedChanges.name || this.props.partner.name) && this.has_number(processedChanges.name || this.props.partner.name)){
                    return this.showPopup('ErrorPopup', {
                    title: _t('الاسم غير صحيح'),
                    body: _t('يجب أن لا يحتوي الإسم على أرقام'),
                    });
                }
                var phone = processedChanges.phone;
                var partners = this.env.pos.db.search_partner(phone.trim());
                if (partners.length){
                    return this.showPopup('ErrorPopup', {
                      title: _('A Customer with the same phone number already exists'),
                    });
                }
                super.saveChanges();
            }
        };

    Registries.Component.extend(ClientDetailsEdit, PosClientDetailsEdit);

    return ClientDetailsEdit;
});