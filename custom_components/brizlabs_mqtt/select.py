"""Selects: the scene, color scheme or named color a set shows."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BrizLabsConfigEntry, catalog, protocol
from .device import BrizLabsDevice
from .entity import BrizLabsEntity


@dataclass(frozen=True, kw_only=True)
class BrizLabsSelectDescription(SelectEntityDescription):
    to_properties: Callable[[str], dict[str, Any]]
    from_properties: Callable[[dict[str, Any]], str | None]


SELECTS: tuple[BrizLabsSelectDescription, ...] = (
    BrizLabsSelectDescription(
        key="scene",
        translation_key="scene",
        options=catalog.SCENES.names,
        to_properties=catalog.SCENES.to_properties,
        from_properties=catalog.SCENES.name_from_properties,
    ),
    BrizLabsSelectDescription(
        key="color_scheme",
        translation_key="color_scheme",
        options=catalog.SCHEMES.names,
        to_properties=catalog.SCHEMES.to_properties,
        from_properties=catalog.SCHEMES.name_from_properties,
    ),
    BrizLabsSelectDescription(
        key="color",
        translation_key="color",
        options=catalog.COLORS.names,
        to_properties=catalog.COLORS.to_properties,
        from_properties=catalog.COLORS.name_from_properties,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrizLabsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        BrizLabsSelect(entry.runtime_data, description) for description in SELECTS
    )


class BrizLabsSelect(BrizLabsEntity, SelectEntity):
    """Unknown while the set shows something that is none of its options."""

    entity_description: BrizLabsSelectDescription

    def __init__(
        self, device: BrizLabsDevice, description: BrizLabsSelectDescription
    ) -> None:
        super().__init__(device, description.key)
        self.entity_description = description

    @property
    def current_option(self) -> str | None:
        return self.entity_description.from_properties(self.device.properties)

    async def async_select_option(self, option: str) -> None:
        properties = self.entity_description.to_properties(option)
        await self.device.async_set({protocol.SWITCH_LED: True, **properties})
