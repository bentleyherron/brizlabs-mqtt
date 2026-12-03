"""Base entity for a light set."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, MANUFACTURER
from .device import BrizLabsDevice


class BrizLabsEntity(Entity):
    """Updates from the set's MQTT reports; no polling.

    Values come from ``device.properties``. The light entity restores them
    after a restart; the other entities read the same dict.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, device: BrizLabsDevice, name: str, key: str) -> None:
        self.device = device
        self._attr_unique_id = f"{device.device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.device_id)},
            name=name,
            manufacturer=MANUFACTURER,
            model="RY string lights",
            model_id=device.product_id,
            serial_number=device.device_id,
        )
        self._firmware = device.firmware

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self.device.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        if self.device.firmware != self._firmware and self.registry_entry:
            self._firmware = self.device.firmware
            if device_id := self.registry_entry.device_id:
                dr.async_get(self.hass).async_update_device(
                    device_id, sw_version=self._firmware
                )
        self.async_write_ha_state()
