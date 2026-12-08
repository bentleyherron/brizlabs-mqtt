"""Working out what a set shows, and what to send it."""

import pytest

from custom_components.brizlabs_mqtt import look

from .common import BLUE, CHASING, ENERGY_MUSIC, WHITE_RED

CHASING_IN_RED = {**CHASING, "fixed_scene_3": "ff0000"}
ON = {"switch_led": True}


def test_merged() -> None:
    assert look.merged({"speed": 5, **BLUE}, {"speed": 80}) == {"speed": 80, **BLUE}
    # A color and a scheme replace each other.
    assert look.merged(BLUE, WHITE_RED) == WHITE_RED
    assert look.merged(WHITE_RED, BLUE) == BLUE
    # A scene replaces neither: it is sent again after a reboot.
    assert look.merged(BLUE, CHASING) == {**BLUE, **CHASING}


@pytest.mark.parametrize(
    ("known", "expected"),
    [
        (BLUE, BLUE),
        ({**BLUE, "bright_value": 40, "speed": 80}, {**BLUE, "bright_value": 40}),
        (WHITE_RED, WHITE_RED),
        # Only the data points of the work mode.
        ({**BLUE, **CHASING_IN_RED}, CHASING_IN_RED),
        (
            {"work_mode": "music", "device_music": 3},
            {"work_mode": "music", "device_music": 3},
        ),
        # Not known: no work mode, an unknown one, or none of its data points.
        ({"bright_value": 40}, {}),
        ({"work_mode": "paint", "bright_value": 40}, {}),
        ({"work_mode": "scene", "bright_value": 40}, {}),
        ({"work_mode": ["scene"]}, {}),
    ],
)
def test_look_from_properties(known: dict, expected: dict) -> None:
    assert look.look_from_properties(known) == expected


@pytest.mark.parametrize(
    ("properties", "known", "completed"),
    [
        # Switching on carries the known look.
        (ON, {**BLUE, "bright_value": 40}, {**ON, **BLUE, "bright_value": 40}),
        (
            {**ON, "bright_value": 20},
            {**BLUE, "bright_value": 40},
            {**ON, **BLUE, "bright_value": 20},
        ),
        (ON, {}, ON),
        # A command that names a look, or doesn't switch on, is left alone.
        ({**ON, **CHASING_IN_RED}, BLUE, {**ON, **CHASING_IN_RED}),
        ({"switch_led": False}, BLUE, {"switch_led": False}),
        ({"speed": 80}, BLUE, {"speed": 80}),
        # A scene takes the colors of the scheme it replaces,
        (
            {**ON, **CHASING},
            WHITE_RED,
            {**ON, **CHASING, "fixed_scene_3": "ffffff,ff0000"},
        ),
        # and keeps them from one scene to the next.
        (
            CHASING,
            {"work_mode": "scene", "fixed_scene_3": "ffffff,ff0000"},
            {**CHASING, "fixed_scene_3": "ffffff,ff0000"},
        ),
        # Not those of a single color, and not over colors of its own.
        ({**ON, **CHASING}, BLUE, {**ON, **CHASING}),
        ({**ON, **CHASING_IN_RED}, WHITE_RED, {**ON, **CHASING_IN_RED}),
    ],
)
def test_complete_properties(properties: dict, known: dict, completed: dict) -> None:
    assert look.complete_properties(properties, known) == completed


def test_kept_through_reboot() -> None:
    known = {**ON, **BLUE, "bright_value": 40, "countdown": 60}
    assert look.kept_through_reboot(known) == ON
    settings = {"speed": 0, "isForward": False}
    assert look.kept_through_reboot({**known, **settings}) == {**ON, **settings}
    assert look.kept_through_reboot(BLUE) == {}


@pytest.mark.parametrize(
    ("known", "commands"),
    [
        ({**ON, **BLUE, "bright_value": 40}, [{**ON, **BLUE, "bright_value": 40}]),
        ({**ON, **WHITE_RED}, [{**ON, **WHITE_RED}]),
        # A scene follows the color or scheme it replaced.
        ({**ON, **BLUE, **CHASING_IN_RED}, [{**ON, **BLUE}, {**ON, **CHASING_IN_RED}]),
        # Without one, or without colors of its own, it would show nothing.
        ({**ON, **CHASING_IN_RED}, []),
        ({**ON, **BLUE, **CHASING}, []),
        ({**ON, **ENERGY_MUSIC}, []),
        # The scene settings come last, whatever the look.
        (
            {**ON, **BLUE, "speed": 0, "isForward": False},
            [{**ON, **BLUE}, {"speed": 0, "isForward": False}],
        ),
        ({**ON, "speed": 80}, [{"speed": 80}]),
        # A set that is off, or not known to be on, is left alone.
        ({"switch_led": False, **BLUE, "speed": 80}, []),
        ({**BLUE, "speed": 80}, []),
    ],
)
def test_commands_after_reboot(known: dict, commands: list[dict]) -> None:
    assert look.commands_after_reboot(known) == commands
