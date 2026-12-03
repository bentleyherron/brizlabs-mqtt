"""Number entities: scene speed, music sensitivity and the off timer."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BrizLabsConfigEntry, protocol
from .device import BrizLabsDevice
from .entity import BrizLabsEntity


@dataclass(frozen=True, kw_only=True)
class BrizLabsNumberDescription(NumberEntityDescription):
    """A number backed by one data point."""

    key: str
    data_point: str
    # Convert between the device value and what Home Assistant shows.
    to_ha: Callable[[int], float] = float
    to_device: Callable[[float], int] = round


NUMBERS: tuple[BrizLabsNumberDescription, ...] = (
    BrizLabsNumberDescription(
        key="scene_speed",
        translation_key="scene_speed",
        data_point=protocol.SPEED,
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        mode=NumberMode.SLIDER,
        entity_category=EntityCategory.CONFIG,
    ),
    BrizLabsNumberDescription(
        key="music_sensitivity",
        translation_key="music_sensitivity",
        data_point=protocol.SENSITIVITY,
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        mode=NumberMode.SLIDER,
        entity_category=EntityCategory.CONFIG,
    ),
    BrizLabsNumberDescription(
        key="off_timer",
        translation_key="off_timer",
        data_point=protocol.COUNTDOWN,
        # countdown is in seconds (0-86400); shown in minutes, 0 cancels.
        native_min_value=0,
        native_max_value=1440,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        mode=NumberMode.BOX,
        to_ha=lambda seconds: float(round(seconds / 60)),
        to_device=lambda minutes: round(minutes) * 60,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrizLabsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        BrizLabsNumber(entry.runtime_data, entry.title, description)
        for description in NUMBERS
    )


class BrizLabsNumber(BrizLabsEntity, NumberEntity):
    entity_description: BrizLabsNumberDescription

    def __init__(
        self,
        device: BrizLabsDevice,
        name: str,
        description: BrizLabsNumberDescription,
    ) -> None:
        super().__init__(device, name, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        value: Any = self.device.properties.get(self.entity_description.data_point)
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return self.entity_description.to_ha(value)

    async def async_set_native_value(self, value: float) -> None:
        description = self.entity_description
        await self.device.async_set(
            {description.data_point: description.to_device(value)}
        )
