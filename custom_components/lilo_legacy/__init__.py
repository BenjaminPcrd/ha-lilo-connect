"""Integration for legacy Prêt à Pousser Lilo Connect devices."""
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
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.LIGHT, Platform.SELECT]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a configured Lilo device."""
    address = entry.data[CONF_ADDRESS].upper()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "address": address,
        "lock": asyncio.Lock(),
        "last_mode": b"\x02",
        "mode": None,
    }
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Lilo device."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def async_ble_read(
    hass: HomeAssistant, data: dict, characteristic: str
) -> bytes:
    """Read a characteristic, with serialized BLE access and retries."""
    return await _async_ble_exchange(hass, data, characteristic, None)


async def async_ble_write(
    hass: HomeAssistant, data: dict, characteristic: str, value: bytes
) -> bytes:
    """Write a characteristic and read it back to verify the result."""
    return await _async_ble_exchange(hass, data, characteristic, value)


async def _async_ble_exchange(
    hass: HomeAssistant,
    data: dict,
    characteristic: str,
    value: bytes | None,
) -> bytes:
    """Open a short-lived connection, perform one operation, and disconnect."""
    address = data[CONF_ADDRESS]
    async with data["lock"]:
        ble_device = bluetooth.async_ble_device_from_address(
            hass, address, connectable=True
        )
        if ble_device is None:
            raise RuntimeError(
                f"Lilo {address} introuvable par Bluetooth. Vérifiez la portée "
                "et que l'application mobile Lilo est complètement fermée."
            )

        last_error: Exception | None = None
        for attempt in range(1, 4):
            try:
                async with BleakClient(ble_device, timeout=20.0) as client:
                    services = client.services
                    if services is None or services.get_service(SERVICE_UUID) is None:
                        raise RuntimeError(
                            "Le service BLE historique du Lilo (53e11631…) "
                            "n'a pas été détecté."
                        )
                    if value is not None:
                        await client.write_gatt_char(
                            characteristic, value, response=True
                        )
                    result = bytes(await client.read_gatt_char(characteristic))
                    if value is not None and result != value:
                        raise RuntimeError(
                            f"Vérification BLE échouée pour {characteristic}: "
                            f"écrit {value.hex()}, relu {result.hex()}."
                        )
                    return result
            except Exception as err:  # BLE stacks can fail transiently
                last_error = err
                _LOGGER.warning(
                    "Communication BLE avec le Lilo %s échouée (essai %s/3): %s",
                    address,
                    attempt,
                    err,
                )
                if attempt < 3:
                    await asyncio.sleep(float(attempt))
        raise RuntimeError(
            f"Impossible de communiquer avec le Lilo {address}: {last_error}"
        ) from last_error


async def async_read_light_state(hass: HomeAssistant, data: dict) -> bytes:
    """Read the raw Lilo light-state byte."""
    return await async_ble_read(hass, data, MODE_CHARACTERISTIC_UUID)


async def async_write_light_state(
    hass: HomeAssistant, data: dict, value: bytes
) -> bytes:
    """Write and verify the raw Lilo light-state byte."""
    return await async_ble_write(hass, data, MODE_CHARACTERISTIC_UUID, value)


async def async_read_diagnostics(hass: HomeAssistant, data: dict) -> dict[str, str]:
    """Read readable characteristics in the legacy Lilo service for diagnosis."""
    address = data[CONF_ADDRESS]
    async with data["lock"]:
        ble_device = bluetooth.async_ble_device_from_address(
            hass, address, connectable=True
        )
        if ble_device is None:
            raise RuntimeError(f"Lilo {address} introuvable par Bluetooth.")
        async with BleakClient(ble_device, timeout=20.0) as client:
            service = client.services.get_service(SERVICE_UUID)
            if service is None:
                raise RuntimeError("Service BLE historique du Lilo introuvable.")
            values: dict[str, str] = {}
            for characteristic in service.characteristics:
                try:
                    raw = bytes(await client.read_gatt_char(characteristic))
                    values[str(characteristic.uuid)] = raw.hex(" ")
                except Exception as err:
                    values[str(characteristic.uuid)] = f"READ_ERROR: {err}"
            return values
