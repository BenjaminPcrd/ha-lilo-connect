DOMAIN = "lilo_legacy"
CONF_ADDRESS = "address"

SERVICE_UUID = "53e11631-b840-4b21-93ce-081726ddc739"
MODE_CHARACTERISTIC_UUID = "53e11632-b840-4b21-93ce-081726ddc739"

MODE_TO_VALUE = {
    "Photo": b"\x01",
    "Printemps": b"\x02",
    "Été": b"\x03",
}
VALUE_TO_MODE = {value: mode for mode, value in MODE_TO_VALUE.items()}
