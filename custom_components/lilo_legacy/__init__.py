"""Integration for older Prêt à Pousser Lilo Connect devices."""

from __future__ import annotations

import asyncio
import logging

from bleak import BleakClient
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_ADDRESS,
    DOMAIN,
    MODE_CHARACTERISTIC_UUID,
    SERVICE_UUID,
    VALUE_TO_MODE,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SELECT, Platform.SWITCH]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up integration from YAML (not used)."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a configured Lilo."""
    address = entry.data[CONF_ADDRESS].upper()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "address": address,
        "mode": None,
        "last_mode": b"\x02",
        "lock": asyncio.Lock(),
    }
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Lilo."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def async_read_state(hass: HomeAssistant, address: str) -> bytes:
    """Read the raw light state byte."""
    return await _async_exchange(hass, address, None)


async def async_write_state(hass: HomeAssistant, address: str, value: bytes) -> bytes:
    """Write the light state byte, then read it back."""
    return await _async_exchange(hass, address, value)


async def async_read_mode(hass: HomeAssistant, address: str) -> str | None:
    """Read the selected Lilo mode."""
    return VALUE_TO_MODE.get(await async_read_state(hass, address))


async def async_write_mode(hass: HomeAssistant, address: str, value: bytes) -> str | None:
    """Write a mode, then read it back."""
    return VALUE_TO_MODE.get(await async_write_state(hass, address, value))


async def _async_exchange(
    hass: HomeAssistant, address: str, value: bytes | None
) -> bytes:
    """Perform a short BLE connection using Home Assistant's Bluetooth manager."""
    ble_device = bluetooth.async_ble_device_from_address(
        hass, address, connectable=True
    )
    if ble_device is None:
        raise RuntimeError(
            f"LILO {address} absent du Bluetooth Home Assistant ou adaptateur non connectable."
        )

    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            # Do not keep BLE clients between operations; the Lilo accepts one
            # connection at a time and Home Assistant manages the scanners.
            async with BleakClient(ble_device, timeout=20.0) as client:
                services = client.services
                if services is None or services.get_service(SERVICE_UUID) is None:
                    raise RuntimeError(
                        "Le service BLE ancien Lilo 53e11631… n'a pas été trouvé."
                    )
                if value is not None:
                    await client.write_gatt_char(
                        MODE_CHARACTERISTIC_UUID, value, response=True
                    )
                raw = await client.read_gatt_char(MODE_CHARACTERISTIC_UUID)
                return bytes(raw)
        except Exception as err:  # BLE stacks can fail transiently
            last_error = err
            _LOGGER.warning(
                "Échec de communication BLE avec le Lilo %s (essai %s/3): %s",
                address, attempt, err,
            )
            if attempt < 3:
                await asyncio.sleep(1.0 * attempt)

    raise RuntimeError(f"Impossible de communiquer avec le Lilo: {last_error}") from last_error
