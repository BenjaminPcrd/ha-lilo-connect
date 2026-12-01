"""Native light entity for the legacy Lilo."""
from __future__ import annotations

import logging

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import async_read_light_state, async_write_light_state
from .const import (
    CONF_ADDRESS,
    DOMAIN,
    LIGHT_OFF,
    MODE_TO_VALUE,
    VALUE_TO_MODE,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Lilo light."""
    async_add_entities([LiloLight(hass, entry, hass.data[DOMAIN][entry.entry_id])])


class LiloLight(RestoreEntity, LightEntity):
    """Represent the Lilo presets as a native HA light."""

    _attr_has_entity_name = True
    _attr_name = "Lumière"
    _attr_icon = "mdi:lightbulb"
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_color_mode = ColorMode.ONOFF

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, data: dict) -> None:
        self.hass = hass
        self._data = data
        self._address = data[CONF_ADDRESS]
        self._attr_unique_id = f"{self._address}_light"
        self._attr_is_on = None
        self._current_mode = data.get("last_mode", b"\x02")
        self._data["light_entity"] = self

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._address)},
            name="Lilo Connect (ancien modèle)",
            manufacturer="Prêt à Pousser",
            model="Lilo Connect",
        )

    @property
    def extra_state_attributes(self) -> dict:
        """Expose the actual discrete Lilo preset for automations/templates."""
        return {"lilo_mode": VALUE_TO_MODE.get(self._current_mode)}

    async def async_added_to_hass(self) -> None:
        """Restore the preferred preset, then synchronize with the device."""
        await super().async_added_to_hass()
        try:
            raw = await async_read_light_state(self.hass, self._data)
            self._apply_raw_state(raw)
        except Exception as err:
            _LOGGER.warning("Lecture initiale de l'état du Lilo impossible: %s", err)

    def _apply_raw_state(self, raw: bytes) -> None:
        if raw == LIGHT_OFF:
            # OFF is a valid, available state; None makes HA treat the entity
            # as having no state and can render it as unavailable.
            self._attr_is_on = False
            return
        if raw in VALUE_TO_MODE:
            self._current_mode = raw
            self._data["last_mode"] = raw
            self._attr_is_on = True
        else:
            raise HomeAssistantError(f"État Lilo inconnu: {raw.hex()}")

    async def async_update(self) -> None:
        """Poll the physical lamp state, including changes made outside HA."""
        raw = await async_read_light_state(self.hass, self._data)
        self._apply_raw_state(raw)
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        """Turn on using the requested preset or the last selected preset."""
        mode = self._data.get("last_mode", self._current_mode or b"\x02")
        await self._write(mode)

    async def async_turn_off(self, **kwargs) -> None:
        """Turn the Lilo off."""
        await self._write(LIGHT_OFF)

    async def _write(self, value: bytes) -> None:
        try:
            raw = await async_write_light_state(self.hass, self._data, value)
            self._apply_raw_state(raw)
            self.async_write_ha_state()
        except Exception as err:
            raise HomeAssistantError(
                f"Impossible de commander la lumière Lilo: {err}"
            ) from err

