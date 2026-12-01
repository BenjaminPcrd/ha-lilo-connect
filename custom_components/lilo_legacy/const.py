"""Constants for the legacy Lilo Connect integration."""

DOMAIN = "lilo_legacy"
CONF_ADDRESS = "address"

SERVICE_UUID = "53e11631-b840-4b21-93ce-081726ddc739"
MODE_CHARACTERISTIC_UUID = "53e11632-b840-4b21-93ce-081726ddc739"

LIGHT_OFF = b"\x00"
MODE_TO_VALUE = {
    "Photo": b"\x01",
    "Printemps": b"\x02",
    "Été": b"\x03",
}
VALUE_TO_MODE = {value: mode for mode, value in MODE_TO_VALUE.items()}

# Three discrete brightness steps. The legacy device does not support
# continuous dimming; these values are UI representations of its presets.
MODE_TO_BRIGHTNESS = {
    b"\x01": 85,
    b"\x02": 170,
    b"\x03": 255,
}
BRIGHTNESS_TO_MODE = {
    brightness: mode for mode, brightness in MODE_TO_BRIGHTNESS.items()
}
