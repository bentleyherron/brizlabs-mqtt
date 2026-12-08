"""Scenes, music modes, schemes and colors, and their encodings."""

import json
from pathlib import Path

import pytest

from custom_components.brizlabs_mqtt import catalog

from .common import BLUE, BLUE_DATA, CHASING, ENERGY_MUSIC, WHITE_RED, WHITE_RED_DATA


@pytest.mark.parametrize(("ha", "device"), [(1, 1), (3, 1), (128, 50), (255, 100)])
def test_brightness_to_device(ha: int, device: int) -> None:
    assert catalog.brightness_to_device(ha) == device


@pytest.mark.parametrize(("device", "ha"), [(0, 0), (20, 51), (100, 255)])
def test_brightness_from_device(device: int, ha: int) -> None:
    assert catalog.brightness_from_device(device) == ha


def test_color_data() -> None:
    assert catalog.encode_color(240, 100) == BLUE_DATA
    assert catalog.decode_color(BLUE_DATA) == (240.0, 100.0)
    # Out of range values are brought into range.
    assert catalog.encode_color(360, 150) == "000003e803e8"
    assert catalog.decode_color("016803e803e8") == (0.0, 100.0)


@pytest.mark.parametrize("malformed", ["", "00f003e8", "zzzz03e803e8", None, 240])
def test_decode_color_rejects(malformed: object) -> None:
    assert catalog.decode_color(malformed) is None


@pytest.mark.parametrize(
    ("value", "rgb"),
    [
        ("ff8000", (255, 128, 0)),
        (" #FF8000 ", (255, 128, 0)),
        ([0, 128, 255], (0, 128, 255)),
        ((1, 2, 3), (1, 2, 3)),
    ],
)
def test_parse_rgb(value: object, rgb: catalog.Rgb) -> None:
    assert catalog.parse_rgb(value) == rgb


@pytest.mark.parametrize(
    "value", ["red", "ff80", "#ff80000", [0, 0], [0, 0, 256], [0, 0, True], 5, None]
)
def test_parse_rgb_rejects(value: object) -> None:
    with pytest.raises(ValueError):
        catalog.parse_rgb(value)


def test_encode_scene_colors() -> None:
    assert catalog.encode_scene_colors([(255, 0, 0), (0, 255, 10)]) == "ff0000,00ff0a"
    assert len(catalog.encode_scene_colors([(1, 2, 3)] * 36)) == 251
    with pytest.raises(ValueError):
        catalog.encode_scene_colors([(1, 2, 3)] * 37)
    with pytest.raises(ValueError):
        catalog.encode_scene_colors([])


@pytest.mark.parametrize(
    ("choices", "count", "name", "properties"),
    [
        (catalog.SCENES, 20, "chasing", CHASING),
        (catalog.MUSIC_MODES, 8, "music_energy", ENERGY_MUSIC),
        (catalog.SCHEMES, 26, "white_red", WHITE_RED),
        (catalog.COLORS, 9, "blue", BLUE),
    ],
)
def test_choices(
    choices: catalog.Choices, count: int, name: str, properties: dict
) -> None:
    assert len(choices.names) == count
    assert choices.to_properties(name) == properties
    assert choices.name_from_properties(properties) == name

    other_mode = {**properties, "work_mode": "other"}
    assert choices.name_from_properties(other_mode) is None
    for unknown in (None, "nope", 99, ["unhashable"]):
        unnamed = {**properties, choices.data_point: unknown}
        assert choices.name_from_properties(unnamed) is None


def test_translations_name_every_choice() -> None:
    package = Path(catalog.__file__).parent
    entity = json.loads((package / "translations/en.json").read_text())["entity"]
    effects = entity["light"]["string_lights"]["state_attributes"]["effect"]["state"]
    assert list(effects) == catalog.SCENES.names + catalog.MUSIC_MODES.names
    for select, choices in (
        ("scene", catalog.SCENES),
        ("color_scheme", catalog.SCHEMES),
        ("color", catalog.COLORS),
    ):
        assert list(entity["select"][select]["state"]) == choices.names


def test_the_scene_service_offers_every_scene() -> None:
    package = Path(catalog.__file__).parent
    translations = json.loads((package / "translations/en.json").read_text())
    assert list(translations["selector"]["scene"]["options"]) == catalog.SCENES.names
    # services.yaml can't read the catalog.
    services = (package / "services.yaml").read_text().splitlines()
    offered = [
        line.strip("- ") for line in services if line.startswith("            - ")
    ]
    assert offered == catalog.SCENES.names


def test_values_are_matched_loosely() -> None:
    upper = {**WHITE_RED, "paint_colour_data": WHITE_RED_DATA.upper()}
    assert catalog.SCHEMES.name_from_properties(upper) == "white_red"
    # A color is the same color at any brightness.
    dim = {**BLUE, "colour_data": "00f003e80064"}
    assert catalog.COLORS.name_from_properties(dim) == "blue"


@pytest.mark.parametrize(
    ("properties", "scheme"),
    [
        (WHITE_RED, "white_red"),
        (BLUE, None),
        # A scene shows a scheme when it has that scheme's colors.
        ({**CHASING, "fixed_scene_3": "FFFFFF,FF0000"}, "white_red"),
        ({**CHASING, "fixed_scene_3": "ffffff"}, None),
        ({**CHASING, "paint_colour_data": WHITE_RED_DATA}, None),
        ({}, None),
    ],
)
def test_scheme_from_properties(properties: dict, scheme: str | None) -> None:
    assert catalog.scheme_from_properties(properties) == scheme


def test_every_scheme_fits_a_scene() -> None:
    for colors in catalog.SCHEMES_AS_SCENE_COLORS.values.values():
        rgbs = [catalog.parse_rgb(color) for color in colors.split(",")]
        assert catalog.encode_scene_colors(rgbs) == colors
