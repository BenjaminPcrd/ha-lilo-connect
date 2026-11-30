"""Config flow for older Lilo Connect devices."""

from __future__ import annotations

import re
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback

from .const import DOMAIN

ADDRESS_RE = re.compile(r"^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$")


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Ask for the Bluetooth MAC address."""
        errors = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().upper()
            if not ADDRESS_RE.match(address):
                errors["base"] = "invalid_address"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"LILO {address[-8:]}",
                    data={CONF_ADDRESS: address},
                )

        schema = vol.Schema({
            vol.Required(CONF_ADDRESS): str
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return LiloLegacyOptionsFlow()


class LiloLegacyOptionsFlow(config_entries.OptionsFlow):
    """Options flow placeholder for future options."""

    async def async_step_init(self, user_input=None):
        return self.async_abort(reason="no_options")
