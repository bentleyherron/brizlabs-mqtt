"""What a set can show, by name.

The names are keys; translations/en.json has them as the BrizLabs app shows
them. No Home Assistant imports.
"""

from __future__ import annotations

import colorsys
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .protocol import (
    COLOR_DATA,
    DEVICE_MUSIC,
    FIXED_SCENE_1,
    FIXED_SCENE_3,
    MODE_COLOR,
    MODE_MUSIC,
    MODE_SCENE,
    PAINT_COLOR_DATA,
    WORK_MODE,
)

type Rgb = tuple[int, int, int]

_COLOR_DATA_RE = re.compile(r"^[0-9a-fA-F]{12}$")
_HEX_COLOR_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")

# fixed_scene_3 holds at most this many characters: 36 colors.
_SCENE_COLORS_MAX_LENGTH = 255


def brightness_to_device(brightness: int) -> int:
    """Home Assistant brightness (1-255) as bright_value (1-100)."""
    return max(1, min(100, round(brightness * 100 / 255)))


def brightness_from_device(bright_value: int) -> int:
    """bright_value (0-100) as Home Assistant brightness (0-255)."""
    return max(0, min(255, round(bright_value * 255 / 100)))


def encode_color(hue: float, saturation: float) -> str:
    """Home Assistant hue (0-360) and saturation (0-100) as colour_data.

    colour_data is HHHHSSSSVVVV hex: H 0-360, S and V 0-1000. V stays full,
    as in the app; bright_value sets the brightness.
    """
    h = round(hue) % 360
    s = max(0, min(1000, round(saturation * 10)))
    return f"{h:04x}{s:04x}{1000:04x}"


def decode_color(color_data: Any) -> tuple[float, float] | None:
    """colour_data as Home Assistant (hue, saturation); None if malformed."""
    if not isinstance(color_data, str) or not _COLOR_DATA_RE.match(color_data):
        return None
    h = int(color_data[0:4], 16)
    s = int(color_data[4:8], 16)
    return float(min(h, 360) % 360), min(s, 1000) / 10


def parse_rgb(value: Any) -> Rgb:
    """An RGB color from "rrggbb", "#rrggbb" or [r, g, b]; ValueError if not."""
    if isinstance(value, str):
        if not (match := _HEX_COLOR_RE.match(value.strip())):
            raise ValueError(f"not a hex color: {value!r}")
        rgb = bytes.fromhex(match.group(1))
        return rgb[0], rgb[1], rgb[2]
    if (
        isinstance(value, (list, tuple))
        and len(value) == 3
        and all(type(c) is int and 0 <= c <= 255 for c in value)
    ):
        return value[0], value[1], value[2]
    raise ValueError(f"not an RGB color: {value!r}")


def encode_scene_colors(colors: list[Rgb]) -> str:
    """RGB colors as fixed_scene_3; ValueError if there are none or too many."""
    if not colors:
        raise ValueError("at least one color is needed")
    encoded = ",".join(bytes(color).hex() for color in colors)
    if len(encoded) > _SCENE_COLORS_MAX_LENGTH:
        raise ValueError("too many colors (36 at most)")
    return encoded


def _lowercase(value: Any) -> Any:
    return value.lower() if isinstance(value, str) else None


@dataclass(frozen=True, eq=False)
class Choices:
    """The named values of one data point, shown in one work mode."""

    mode: str
    data_point: str
    values: dict[str, Any]
    # What two values that show the same thing have in common.
    key: Callable[[Any], Any] = lambda value: value
    _names: dict[Any, str] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        names = {self.key(value): name for name, value in self.values.items()}
        object.__setattr__(self, "_names", names)

    @property
    def names(self) -> list[str]:
        return list(self.values)

    def to_properties(self, name: str) -> dict[str, Any]:
        return {WORK_MODE: self.mode, self.data_point: self.values[name]}

    def name_from_properties(self, properties: dict[str, Any]) -> str | None:
        if properties.get(WORK_MODE) != self.mode:
            return None
        try:
            return self._names.get(self.key(properties.get(self.data_point)))
        except TypeError:
            return None


SCENES = Choices(
    mode=MODE_SCENE,
    data_point=FIXED_SCENE_1,
    values={
        "dual_flowing": 1,
        "filling": 2,
        "flash": 3,
        "chasing": 4,
        "updown": 5,
        "flowing": 6,
        "white_flash": 7,
        "pile_up": 8,
        "rainbow": 9,
        "twinkle": 10,
        "gradient": 11,
        "breath": 12,
        "alternate_flashing": 13,
        "alternate_flowing": 14,
        "random_flash": 15,
        "sparkle": 16,
        "random_flow": 17,
        "stripe_flow": 18,
        "wave": 19,
        "color_chasing": 20,
    },
)

# Prefixed, as the light lists them among the scenes as effects.
MUSIC_MODES = Choices(
    mode=MODE_MUSIC,
    data_point=DEVICE_MUSIC,
    values={
        "music_rock_and_roll": 0,
        "music_jazz": 1,
        "music_classical": 2,
        "music_energy": 3,
        "music_roll": 4,
        "music_pop": 5,
        "music_rock": 6,
        "music_kpop": 7,
    },
)

_COLOR_NAMES = {
    "ff0000": "red",
    "ff8000": "orange",
    "ffff00": "yellow",
    "00ff00": "green",
    "00ffff": "cyan",
    "0000ff": "blue",
    "cc00ff": "purple",
    "ffffff": "white",
    "ff19a3": "pink",
}

_RAINBOW = ("ff0000", "ff8000", "ffff00", "00ff00", "00ffff", "0000ff", "cc00ff")

# The app's 26 schemes (Control > Schemes), in its order.
_SCHEME_COLORS: tuple[tuple[str, ...], ...] = (
    _RAINBOW,
    ("ffffff", "ff0000"),
    ("ffffff", "00ff00"),
    ("ffffff", "0000ff"),
    ("ffffff", "cc00ff"),
    ("ffffff", "ffff00"),
    ("ffffff", "ff8000"),
    ("ffffff", "ff19a3"),
    ("cc00ff", "ff8000"),
    ("cc00ff", "00ff00"),
    ("cc00ff", "0000ff"),
    ("0000ff", "00ff00"),
    ("0000ff", "ff0000"),
    ("0000ff", "ffff00"),
    ("ff0000", "00ff00"),
    ("ff0000", "ffff00"),
    ("ffffff", "ff0000", "00ff00"),
    ("ff0000", "ffffff", "0000ff"),
    ("ff0000", "ffff00", "ff8000"),
    ("ff0000", "00ff00", "0000ff"),
    ("cc00ff", "00ff00", "ff8000"),
    ("cc00ff", "00ff00", "0000ff"),
    ("ffff00", "00ff00", "cc00ff"),
    ("ff8000", "ff0000", "00ff00", "ffff00", "0000ff"),
    ("cc00ff", "ff0000", "00ff00", "ffff00", "0000ff"),
    ("ff8000", "ff0000", "00ff00", "cc00ff", "0000ff"),
)

# paint_colour_data starts with a version, adjust mode 03 (scheme), an effect,
# a segment count and an action, a byte each; then its colors, each as
# colour_data. The app writes every other byte as 00.
_SCHEME_HEADER = "0003000000"


def _color_data(rgb_hex: str) -> str:
    hue, saturation, _ = colorsys.rgb_to_hsv(*(c / 255 for c in parse_rgb(rgb_hex)))
    return encode_color(hue * 360, saturation * 100)


def _scheme_name(colors: tuple[str, ...]) -> str:
    if colors == _RAINBOW:
        return "rainbow"
    return "_".join(_COLOR_NAMES[color] for color in colors)


SCHEMES = Choices(
    mode=MODE_COLOR,
    data_point=PAINT_COLOR_DATA,
    values={
        _scheme_name(colors): _SCHEME_HEADER + "".join(map(_color_data, colors))
        for colors in _SCHEME_COLORS
    },
    key=_lowercase,
)

# A scene has colors of its own, in fixed_scene_3. These are each scheme's,
# for a scene to run in.
SCHEMES_AS_SCENE_COLORS = Choices(
    mode=MODE_SCENE,
    data_point=FIXED_SCENE_3,
    values={_scheme_name(colors): ",".join(colors) for colors in _SCHEME_COLORS},
    key=_lowercase,
)

# The nine colors the schemes are built from. Any brightness of one is it.
COLORS = Choices(
    mode=MODE_COLOR,
    data_point=COLOR_DATA,
    values={name: _color_data(rgb_hex) for rgb_hex, name in _COLOR_NAMES.items()},
    key=decode_color,
)

# The data points that say what a set shows in each work mode.
MODE_DATA_POINTS: dict[str, frozenset[str]] = {
    mode: frozenset(
        choices.data_point
        for choices in (SCENES, MUSIC_MODES, SCHEMES, SCHEMES_AS_SCENE_COLORS, COLORS)
        if choices.mode == mode
    )
    for mode in (MODE_COLOR, MODE_SCENE, MODE_MUSIC)
}


def scheme_from_properties(properties: dict[str, Any]) -> str | None:
    """The scheme properties shows, itself or as a scene's colors; else None."""
    return next(
        (
            scheme
            for choices in (SCHEMES, SCHEMES_AS_SCENE_COLORS)
            if (scheme := choices.name_from_properties(properties)) is not None
        ),
        None,
    )
