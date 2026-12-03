"""BrizLabs RY string lights over local MQTT."""

from __future__ import annotations

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import CONF_DEVICE_ID, CONF_PRODUCT_ID, DOMAIN
from .device import BrizLabsDevice
from .services import async_setup_services

PLATFORMS: list[Platform] = [
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type BrizLabsConfigEntry = ConfigEntry[BrizLabsDevice]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the integration's services."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BrizLabsConfigEntry) -> bool:
    """Set up one light set."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT is not available")

    device = BrizLabsDevice(
        hass, entry.data[CONF_PRODUCT_ID], entry.data[CONF_DEVICE_ID]
    )
    await device.async_start()
    entry.async_on_unload(device.async_stop)
    entry.runtime_data = device

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BrizLabsConfigEntry) -> bool:
    """Unload a light set."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
