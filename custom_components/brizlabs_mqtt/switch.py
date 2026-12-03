"""Switch entity: scene direction."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BrizLabsConfigEntry, protocol
from .device import BrizLabsDevice
from .entity import BrizLabsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrizLabsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([BrizLabsSceneReverse(entry.runtime_data, entry.title)])


class BrizLabsSceneReverse(BrizLabsEntity, SwitchEntity):
    """On runs scenes backwards (isForward false)."""

    _attr_translation_key = "scene_reverse"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, device: BrizLabsDevice, name: str) -> None:
        super().__init__(device, name, "scene_reverse")

    @property
    def is_on(self) -> bool | None:
        value = self.device.properties.get(protocol.IS_FORWARD)
        return (not value) if isinstance(value, bool) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.device.async_set({protocol.IS_FORWARD: False})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.device.async_set({protocol.IS_FORWARD: True})
