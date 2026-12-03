"""Light entity: on/off, brightness, colour and effects."""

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

from . import BrizLabsConfigEntry, protocol
from .device import BrizLabsDevice
from .entity import BrizLabsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrizLabsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([BrizLabsLight(entry.runtime_data, entry.title)])


class BrizLabsLight(BrizLabsEntity, LightEntity, RestoreEntity):
    """The set itself.

    The lights can't be asked for their state, so the last known properties
    are saved across restarts and refreshed by each report.
    """

    _attr_name = None
    _attr_translation_key = "string_lights"
    _attr_color_mode = ColorMode.HS
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = [EFFECT_OFF, *protocol.EFFECT_LIST]

    def __init__(self, device: BrizLabsDevice, name: str) -> None:
        super().__init__(device, name, "light")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (extra := await self.async_get_last_extra_data()) is not None:
            self.device.restore(extra.as_dict())

    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        return RestoredExtraData(dict(self.device.properties))

    @property
    def _props(self) -> dict[str, Any]:
        return self.device.properties

    @property
    def is_on(self) -> bool | None:
        value = self._props.get(protocol.SWITCH_LED)
        return value if isinstance(value, bool) else None

    @property
    def brightness(self) -> int | None:
        value = self._props.get(protocol.BRIGHT_VALUE)
        return (
            protocol.brightness_from_device(value) if isinstance(value, int) else None
        )

    @property
    def hs_color(self) -> tuple[float, float] | None:
        return protocol.decode_colour(self._props.get(protocol.COLOUR_DATA))

    @property
    def effect(self) -> str | None:
        if protocol.WORK_MODE not in self._props:
            return None
        return protocol.effect_from_properties(self._props) or EFFECT_OFF

    async def async_turn_on(self, **kwargs: Any) -> None:
        props: dict[str, Any] = {protocol.SWITCH_LED: True}
        if ATTR_BRIGHTNESS in kwargs:
            props[protocol.BRIGHT_VALUE] = protocol.brightness_to_device(
                kwargs[ATTR_BRIGHTNESS]
            )
        if ATTR_HS_COLOR in kwargs:
            hue, sat = kwargs[ATTR_HS_COLOR]
            props[protocol.WORK_MODE] = protocol.MODE_COLOUR
            props[protocol.COLOUR_DATA] = protocol.encode_colour(hue, sat)
        elif (effect := kwargs.get(ATTR_EFFECT)) is not None:
            if effect == EFFECT_OFF:
                props[protocol.WORK_MODE] = protocol.MODE_COLOUR
            elif (effect_props := protocol.effect_to_properties(effect)) is not None:
                props.update(effect_props)
        await self.device.async_set(props)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.device.async_set({protocol.SWITCH_LED: False})
