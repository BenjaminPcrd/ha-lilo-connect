"""Preset selector for the legacy Lilo lamp."""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import async_write_light_state
from .const import (
    CONF_ADDRESS, DOMAIN, MODE_TO_VALUE, VALUE_TO_MODE,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the three-level preset selector."""
    async_add_entities([LiloPresetSelect(hass, hass.data[DOMAIN][entry.entry_id])])


class LiloPresetSelect(SelectEntity):
    """Choose one of the Lilo's three fixed light presets."""

    _attr_has_entity_name = True
    _attr_name = "Mode lumineux"
    _attr_icon = "mdi:lightbulb-auto"
    _attr_options = list(MODE_TO_VALUE)

    def __init__(self, hass: HomeAssistant, data: dict) -> None:
        self.hass = hass
        self._data = data
        self._address = data[CONF_ADDRESS]
        self._attr_unique_id = f"{self._address}_light_preset"

    @property
    def current_option(self) -> str:
        return VALUE_TO_MODE.get(self._data.get("last_mode", b"\x02"), "Printemps")

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._address)},
            name="Lilo Connect (ancien modèle)",
            manufacturer="Prêt à Pousser",
            model="Lilo Connect",
        )

    async def async_select_option(self, option: str) -> None:
        """Apply the selected preset and turn the lamp on."""
        if option not in MODE_TO_VALUE:
            raise HomeAssistantError(f"Mode Lilo inconnu: {option}")
        value = MODE_TO_VALUE[option]
        try:
            raw = await async_write_light_state(self.hass, self._data, value)
            self._data["last_mode"] = value
            light = self._data.get("light_entity")
            if light is not None:
                light._apply_raw_state(raw)
                light.async_write_ha_state()
            self.async_write_ha_state()
        except Exception as err:
            raise HomeAssistantError(
                f"Impossible de sélectionner le mode lumineux Lilo: {err}"
            ) from err
