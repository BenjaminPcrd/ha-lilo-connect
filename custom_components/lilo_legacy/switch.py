"""Power switch for older Lilo Connect devices."""
from __future__ import annotations

import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import async_read_state, async_write_state
from .const import CONF_ADDRESS, DOMAIN, MODE_TO_VALUE

_LOGGER = logging.getLogger(__name__)
LIGHT_OFF = b"\x00"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LiloPowerSwitch(hass, entry, data)])


class LiloPowerSwitch(SwitchEntity):
    """Turn the Lilo lamp off, and restore the last selected mode."""

    _attr_has_entity_name = True
    _attr_name = "Alimentation"
    _attr_icon = "mdi:lightbulb"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, data: dict) -> None:
        self.hass = hass
        self._data = data
        self._address = data[CONF_ADDRESS]
        self._attr_unique_id = f"{self._address}_power"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._address)},
            name="Lilo Connect (ancien modèle)",
            manufacturer="Prêt à Pousser",
            model="Lilo Connect",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        try:
            async with self._data["lock"]:
                raw = await async_read_state(self.hass, self._address)
                self._attr_is_on = raw != LIGHT_OFF
                if raw in MODE_TO_VALUE.values():
                    self._data["last_mode"] = raw
                self.async_write_ha_state()
        except Exception as err:
            _LOGGER.warning("Lecture initiale de l'état du Lilo impossible: %s", err)

    async def async_turn_on(self, **kwargs) -> None:
        # Legacy protocol: 00=Off, 01=Photo, 02=Spring, 03=Summer.
        # Restore the last selected mode rather than always forcing Summer.
        value = self._data.get("last_mode", b"\x02")
        await self._set_state(value)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set_state(LIGHT_OFF)

    async def _set_state(self, value: bytes) -> None:
        try:
            async with self._data["lock"]:
                raw = await async_write_state(self.hass, self._address, value)
                self._attr_is_on = raw != LIGHT_OFF
                if raw in MODE_TO_VALUE.values():
                    self._data["last_mode"] = raw
                self.async_write_ha_state()
        except Exception as err:
            raise HomeAssistantError(
                f"Impossible de modifier l'état du Lilo: {err}"
            ) from err
