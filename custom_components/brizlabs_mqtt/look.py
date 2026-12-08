"""What a set shows, worked out from the properties known of it.

A set's look is its work mode, that mode's data points and its brightness. A
set does not hold on to it: told to switch on, it restarts its stock pattern
unless the same command says what to show, and it boots onto that pattern too.
So commands are completed with the known look, and after a reboot the look is
sent again. No Home Assistant imports.
"""

from __future__ import annotations

from typing import Any

from . import catalog
from .protocol import (
    BRIGHT_VALUE,
    FIXED_SCENE_3,
    IS_FORWARD,
    MODE_COLOR,
    MODE_SCENE,
    SPEED,
    SWITCH_LED,
    WORK_MODE,
)

type Properties = dict[str, Any]

# How scenes play. A set never reports these, and they are no part of a look:
# they carry over from one scene to the next.
_SCENE_SETTINGS = (SPEED, IS_FORWARD)


def merged(known: Properties, properties: Properties) -> Properties:
    """known, updated with properties."""
    # colour_data and paint_colour_data share the color work mode: the one
    # that is set replaces the other.
    if catalog.MODE_DATA_POINTS[MODE_COLOR] & properties.keys():
        known = {
            key: value
            for key, value in known.items()
            if key not in catalog.MODE_DATA_POINTS[MODE_COLOR]
        }
    return {**known, **properties}


def _look(known: Properties, mode: Any) -> Properties:
    data_points = catalog.MODE_DATA_POINTS.get(mode) if isinstance(mode, str) else None
    if not data_points:
        return {}
    look = {key: value for key, value in known.items() if key in data_points}
    if not look:
        return {}
    if BRIGHT_VALUE in known:
        look[BRIGHT_VALUE] = known[BRIGHT_VALUE]
    return {WORK_MODE: mode, **look}


def look_from_properties(known: Properties) -> Properties:
    """The properties that say what a set shows; empty if that isn't known."""
    return _look(known, known.get(WORK_MODE))


def scene_settings_from_properties(known: Properties) -> Properties:
    return {key: known[key] for key in _SCENE_SETTINGS if key in known}


def complete_properties(properties: Properties, known: Properties) -> Properties:
    """A command's properties, with what a set needs to show the right thing."""
    if properties.get(SWITCH_LED) is True and WORK_MODE not in properties:
        return {**look_from_properties(known), **properties}
    # A scene has colors of its own, which a scheme does not set. Without
    # this, a scene picked over a scheme would run in its previous colors.
    if properties.get(WORK_MODE) == MODE_SCENE and FIXED_SCENE_3 not in properties:
        if (scheme := catalog.SCHEMES.name_from_properties(known)) is not None:
            colors = catalog.SCHEMES_AS_SCENE_COLORS.values[scheme]
            return {**properties, FIXED_SCENE_3: colors}
    return properties


def kept_through_reboot(known: Properties) -> Properties:
    """What is still known of a set once it has rebooted."""
    kept = scene_settings_from_properties(known)
    if SWITCH_LED in known:
        kept[SWITCH_LED] = known[SWITCH_LED]
    return kept


def commands_after_reboot(known: Properties) -> list[Properties]:
    """The commands, in order, that make a rebooted set show what it did."""
    if known.get(SWITCH_LED) is not True:
        return []
    look = look_from_properties(known)
    if look.get(WORK_MODE) == MODE_COLOR:
        looks = [look]
    # A rebooted set stays dark on a scene until it has shown a color or a
    # scheme, and a scene without colors of its own shows nothing either.
    elif (replaced := _look(known, MODE_COLOR)) and FIXED_SCENE_3 in look:
        looks = [replaced, look]
    # Music modes are untested after a reboot.
    else:
        looks = []
    commands = [{SWITCH_LED: True, **look} for look in looks]
    # Firmware 0.3.4 keeps the scene settings through a reboot. They are sent
    # anyway, for firmware that does not.
    if scene_settings := scene_settings_from_properties(known):
        commands.append(scene_settings)
    return commands
