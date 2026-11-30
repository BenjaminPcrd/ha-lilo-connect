"""Select entity exposing the three confirmed older Lilo modes."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import async_read_mode, async_write_mode
from .const import (
    CONF_ADDRESS,
    DOMAIN,
    MODE_TO_VALUE,
    VALUE_TO_MODE,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LiloModeSelect(hass, entry, data)])


class LiloModeSelect(SelectEntity):
    """Control the Lilo's Photo / Spring / Summer lighting preset."""

    _attr_has_entity_name = True
    _attr_name = "Mode lumineux"
    _attr_icon = "mdi:lightbulb-auto"
    _attr_options = list(MODE_TO_VALUE)

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, data: dict) -> None:
        self.hass = hass
        self._entry = entry
        self._data = data
        self._address = data[CONF_ADDRESS]
        self._attr_unique_id = f"{self._address}_lighting_mode"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._address)},
            name="Lilo Connect (ancien modèle)",
            manufacturer="Prêt à Pousser",
            model="Lilo Connect",
        )

    async def async_added_to_hass(self) -> None:
        """Read the current mode once after setup."""
        await super().async_added_to_hass()
        try:
            await self._async_refresh_mode()
        except Exception as err:
            _LOGGER.warning("Lecture initiale du mode Lilo impossible: %s", err)

    async def _async_refresh_mode(self) -> None:
        async with self._data["lock"]:
            self._attr_current_option = await async_read_mode(
                self.hass, self._address
            )
            if self._attr_current_option in MODE_TO_VALUE:
                self._data["last_mode"] = MODE_TO_VALUE[self._attr_current_option]
            self.async_write_ha_state()

    async def async_select_option(self, option: str) -> None:
        """Write selected mode to the Lilo."""
        if option not in MODE_TO_VALUE:
            raise HomeAssistantError(f"Mode Lilo inconnu: {option}")

        try:
            async with self._data["lock"]:
                current = await async_write_mode(
                    self.hass, self._address, MODE_TO_VALUE[option]
                )
                self._attr_current_option = current or option
                self._data["last_mode"] = MODE_TO_VALUE[option]
                self.async_write_ha_state()
        except Exception as err:
            raise HomeAssistantError(
                f"Impossible de changer le mode du Lilo: {err}"
            ) from err
