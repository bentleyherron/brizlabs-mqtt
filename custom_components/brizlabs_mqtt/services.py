"""Services on the light: a scene's colors, and raw properties."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import service
from homeassistant.helpers.typing import VolDictType

from . import catalog, protocol
from .const import DOMAIN

if TYPE_CHECKING:
    from .light import BrizLabsLight

SERVICE_SET_SCENE_COLORS = "set_scene_colors"
SERVICE_SET_PROPERTIES = "set_properties"

ATTR_COLORS = "colors"
ATTR_SCENE = "scene"
ATTR_PROPERTIES = "properties"


def _colors(value: Any) -> list[catalog.Rgb]:
    try:
        colors = [catalog.parse_rgb(color) for color in cv.ensure_list(value)]
        catalog.encode_scene_colors(colors)
    except ValueError as err:
        raise probatio.Invalid(str(err)) from err
    return colors


SET_SCENE_COLORS_SCHEMA: VolDictType = {
    probatio.Required(ATTR_COLORS): _colors,
    probatio.Optional(ATTR_SCENE): probatio.In(catalog.SCENES.names),
}

SET_PROPERTIES_SCHEMA: VolDictType = {
    probatio.Required(ATTR_PROPERTIES): probatio.All(
        {str: object}, probatio.Length(min=1)
    ),
}


async def _set_scene_colors(entity: BrizLabsLight, call: ServiceCall) -> None:
    properties = {
        protocol.FIXED_SCENE_3: catalog.encode_scene_colors(call.data[ATTR_COLORS])
    }
    if (scene := call.data.get(ATTR_SCENE)) is not None:
        properties |= catalog.SCENES.to_properties(scene)
    await entity.device.async_set(properties)


async def _set_properties(entity: BrizLabsLight, call: ServiceCall) -> None:
    # Sent as given: this service is for what the entities don't cover.
    await entity.device.async_send(dict(call.data[ATTR_PROPERTIES]))


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        SERVICE_SET_SCENE_COLORS,
        entity_domain=LIGHT_DOMAIN,
        schema=SET_SCENE_COLORS_SCHEMA,
        func=_set_scene_colors,
    )
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        SERVICE_SET_PROPERTIES,
        entity_domain=LIGHT_DOMAIN,
        schema=SET_PROPERTIES_SCHEMA,
        func=_set_properties,
    )
