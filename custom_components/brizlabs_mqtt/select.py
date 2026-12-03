"""Select entities: the app's scenes and static colour schemes."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BrizLabsConfigEntry, protocol
from .device import BrizLabsDevice
from .entity import BrizLabsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrizLabsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    device = entry.runtime_data
    async_add_entities(
        [
            BrizLabsScene(device, entry.title),
            BrizLabsColorScheme(device, entry.title),
        ]
    )


class BrizLabsColorScheme(BrizLabsEntity, SelectEntity):
    """A static multicolour pattern. Unknown while a colour or effect shows."""

    _attr_translation_key = "color_scheme"
    _attr_options = protocol.SCHEME_LIST

    def __init__(self, device: BrizLabsDevice, name: str) -> None:
        super().__init__(device, name, "color_scheme")

    @property
    def current_option(self) -> str | None:
        return protocol.scheme_from_properties(self.device.properties)

    async def async_select_option(self, option: str) -> None:
        if (data := protocol.SCHEMES.get(option)) is None:
            raise ServiceValidationError(f"Unknown color scheme: {option}")
        await self.device.async_set(
            {
                protocol.SWITCH_LED: True,
                protocol.WORK_MODE: protocol.MODE_COLOUR,
                protocol.PAINT_COLOUR_DATA: data,
            }
        )


class BrizLabsScene(BrizLabsEntity, SelectEntity):
    """An animated scene. Unknown while a colour, scheme or music mode shows."""

    _attr_translation_key = "scene"
    _attr_options = protocol.SCENE_LIST

    def __init__(self, device: BrizLabsDevice, name: str) -> None:
        super().__init__(device, name, "scene")

    @property
    def current_option(self) -> str | None:
        return protocol.scene_from_properties(self.device.properties)

    async def async_select_option(self, option: str) -> None:
        if (props := protocol.scene_to_properties(option)) is None:
            raise ServiceValidationError(f"Unknown scene: {option}")
        await self.device.async_set({protocol.SWITCH_LED: True, **props})
