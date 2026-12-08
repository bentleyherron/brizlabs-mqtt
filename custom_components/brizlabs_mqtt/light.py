"""The light: on and off, brightness, color and effects."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    EFFECT_OFF,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoredExtraData,
    RestoreEntity,
)

from . import BrizLabsConfigEntry, catalog, protocol
from .device import BrizLabsDevice
from .entity import BrizLabsEntity

_EFFECTS = (catalog.SCENES, catalog.MUSIC_MODES)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrizLabsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([BrizLabsLight(entry.runtime_data)])


class BrizLabsLight(BrizLabsEntity, LightEntity, RestoreEntity):
    """The set itself.

    It also saves the set's properties across restarts, for every entity: a
    set can't be asked for them.
    """

    _attr_name = None
    _attr_translation_key = "string_lights"
    _attr_color_mode = ColorMode.HS
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = [
        EFFECT_OFF,
        *(name for effects in _EFFECTS for name in effects.names),
    ]

    def __init__(self, device: BrizLabsDevice) -> None:
        super().__init__(device, "light")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (saved := await self.async_get_last_extra_data()) is not None:
            self.device.seed(saved.as_dict())

    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        return RestoredExtraData(dict(self.device.properties))

    @property
    def is_on(self) -> bool | None:
        value = self.device.properties.get(protocol.SWITCH_LED)
        return value if isinstance(value, bool) else None

    @property
    def brightness(self) -> int | None:
        value = self.device.properties.get(protocol.BRIGHT_VALUE)
        return catalog.brightness_from_device(value) if type(value) is int else None

    @property
    def hs_color(self) -> tuple[float, float] | None:
        return catalog.decode_color(self.device.properties.get(protocol.COLOR_DATA))

    @property
    def effect(self) -> str | None:
        properties = self.device.properties
        if protocol.WORK_MODE not in properties:
            return None
        names = (effects.name_from_properties(properties) for effects in _EFFECTS)
        return next(filter(None, names), EFFECT_OFF)

    async def async_turn_on(self, **kwargs: Any) -> None:
        properties: dict[str, Any] = {protocol.SWITCH_LED: True}
        if ATTR_BRIGHTNESS in kwargs:
            properties[protocol.BRIGHT_VALUE] = catalog.brightness_to_device(
                kwargs[ATTR_BRIGHTNESS]
            )
        if ATTR_HS_COLOR in kwargs:
            properties[protocol.WORK_MODE] = protocol.MODE_COLOR
            properties[protocol.COLOR_DATA] = catalog.encode_color(
                *kwargs[ATTR_HS_COLOR]
            )
        elif (effect := kwargs.get(ATTR_EFFECT)) == EFFECT_OFF:
            properties[protocol.WORK_MODE] = protocol.MODE_COLOR
        elif effect is not None:
            for effects in _EFFECTS:
                if effect in effects.values:
                    properties |= effects.to_properties(effect)
        await self.device.async_set(properties)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.device.async_set({protocol.SWITCH_LED: False})
