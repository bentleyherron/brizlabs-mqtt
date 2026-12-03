"""BrizLabs RY string lights over local MQTT."""

from __future__ import annotations

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_DEVICE_ID, CONF_PRODUCT_ID
from .device import BrizLabsDevice

PLATFORMS: list[Platform] = [Platform.LIGHT]

type BrizLabsConfigEntry = ConfigEntry[BrizLabsDevice]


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
