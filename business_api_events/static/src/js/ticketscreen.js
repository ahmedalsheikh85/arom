odoo.define('business_api_events.TicketScreen', function (require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const TicketScreen = require('point_of_sale.TicketScreen');
    const Registries = require('point_of_sale.Registries');
    const { useAutofocus } = require('web.custom_hooks');
    const { posbus } = require('point_of_sale.utils');
    const { parse } = require('web.field_utils');
    const { useState, useContext } = owl.hooks;

    const PosResTicketScreen = (TicketScreen) =>
        class extends TicketScreen {
            
            _getSearchFields() {
                return Object.assign({}, super._getSearchFields(), {
                    PHONE: {
                        repr: (order) => `${order.get_client()?.phone}`,
                        displayName: this.env._t('Phone'),
                        modelField: 'partner_id.phone',
                    }
                });
            }

        };
    Registries.Component.extend(TicketScreen, PosResTicketScreen);
});