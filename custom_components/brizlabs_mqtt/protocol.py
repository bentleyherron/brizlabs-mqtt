"""The lights' MQTT protocol: topics, messages and value conversions.

Pure Python with no Home Assistant imports, so it can be tested on its own.

The lights run the Rino "rlink" firmware. Each set publishes JSON reports to
``rlink/v2/<productId>/<deviceId>/report`` and takes commands on ``.../issue``::

    {"id": "<random>", "ts": <int>, "code": "property_set", "ack": 0,
     "data": {"properties": {"switch_led": true}}}

A set answers every ``property_set`` with a ``property_report`` of exactly the
properties it was sent. There is no command to read state: after a reboot a set
sends an ``info`` message and ``switch_led`` only.
"""

from __future__ import annotations

import json
import re
import secrets
import string
import time
from dataclasses import dataclass, field
from typing import Any

TOPIC_PREFIX = "rlink/v2"
REPORT = "report"
ISSUE = "issue"

# The manifest's MQTT discovery filter.
DISCOVERY_TOPIC = f"{TOPIC_PREFIX}/+/+/{REPORT}"

CODE_PROPERTY_SET = "property_set"
CODE_PROPERTY_REPORT = "property_report"
CODE_INFO = "info"

# Data point keys (product CI9BbKosSSJaab).
SWITCH_LED = "switch_led"
WORK_MODE = "work_mode"
BRIGHT_VALUE = "bright_value"
COLOUR_DATA = "colour_data"
COUNTDOWN = "countdown"
SENSITIVITY = "sensitivity"
DEVICE_MUSIC = "device_music"
FIXED_SCENE_1 = "fixed_scene_1"
FIXED_SCENE_3 = "fixed_scene_3"
SPEED = "speed"
IS_FORWARD = "isForward"

MODE_COLOUR = "colour"
MODE_SCENE = "scene"
MODE_MUSIC = "music"

# fixed_scene_1 values, as named in the BrizLabs app.
SCENES: dict[int, str] = {
    1: "White Flowing",
    2: "Filling",
    3: "Flash",
    4: "Chasing",
    5: "Open & Close",
    6: "Flowing",
    7: "White Flash",
    8: "Pile Up",
    9: "Rainbow",
    10: "Twinkle",
    11: "Colorful Gradient",
    12: "Colorful Breath",
    13: "Interlaced Flashing",
    14: "Bicolor Alternation",
    15: "Random Flash",
    16: "Sparks",
    17: "Random Frequency",
    18: "Running",
    19: "Wave",
    20: "Colorful Chasing",
}

# device_music values. Shown with a "Music: " prefix so they can't clash with
# scene names.
MUSIC: dict[int, str] = {
    0: "Rock & Roll",
    1: "Jazz",
    2: "Classical",
    3: "Energy",
    4: "Roll",
    5: "Pop",
    6: "Rock",
    7: "Kpop",
}
MUSIC_PREFIX = "Music: "

_ID_RE = re.compile(r"^[A-Za-z0-9]{4,64}$")
_COLOUR_RE = re.compile(r"^[0-9a-fA-F]{12}$")
_MSG_ID_CHARS = string.ascii_letters + string.digits


def valid_id(value: str) -> bool:
    """Return True if value looks like a product or device ID."""
    return bool(_ID_RE.match(value))


def base_topic(product_id: str, device_id: str) -> str:
    """Return ``rlink/v2/<productId>/<deviceId>``."""
    return f"{TOPIC_PREFIX}/{product_id}/{device_id}"


def report_topic(product_id: str, device_id: str) -> str:
    """Topic a set publishes its reports to."""
    return f"{base_topic(product_id, device_id)}/{REPORT}"


def issue_topic(product_id: str, device_id: str) -> str:
    """Topic a set takes commands on."""
    return f"{base_topic(product_id, device_id)}/{ISSUE}"


def parse_report_topic(topic: str) -> tuple[str, str] | None:
    """Return (product_id, device_id) from a report topic, or None."""
    parts = topic.split("/")
    if (
        len(parts) == 5
        and "/".join(parts[:2]) == TOPIC_PREFIX
        and parts[4] == REPORT
        and valid_id(parts[2])
        and valid_id(parts[3])
    ):
        return parts[2], parts[3]
    return None


@dataclass(frozen=True)
class Message:
    """A decoded message from a set."""

    code: str
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def properties(self) -> dict[str, Any]:
        """Properties of a property_report (normalized), else an empty dict."""
        props = self.data.get("properties")
        return normalize_properties(props) if isinstance(props, dict) else {}


# Data points the lights sometimes report as strings. In music mode a set sends
# {"bright_value": "100"} and {"sensitivity": "50"}.
_INT_KEYS = frozenset(
    {
        BRIGHT_VALUE,
        COUNTDOWN,
        SENSITIVITY,
        DEVICE_MUSIC,
        FIXED_SCENE_1,
        SPEED,
        "fixed_scene_2",
        "light_pixel",
        "lightpixel_number_set",
    }
)
_BOOL_KEYS = frozenset({SWITCH_LED, IS_FORWARD})


def normalize_properties(props: dict[str, Any]) -> dict[str, Any]:
    """Coerce numeric and boolean strings to the types the schema says."""
    out: dict[str, Any] = {}
    for key, value in props.items():
        if key in _INT_KEYS and isinstance(value, str):
            try:
                value = int(value.strip())
            except ValueError:
                pass
        elif key in _BOOL_KEYS and isinstance(value, str):
            value = {"true": True, "false": False}.get(value.strip().lower(), value)
        out[key] = value
    return out


def parse_message(payload: str | bytes) -> Message | None:
    """Decode a report payload; None if it isn't a valid message."""
    try:
        obj = json.loads(payload)
    except ValueError:
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get("code"), str):
        return None
    data = obj.get("data")
    return Message(code=obj["code"], data=data if isinstance(data, dict) else {})


def new_message_id() -> str:
    """A random 10-character ID, like the ones the lights use."""
    return "".join(secrets.choice(_MSG_ID_CHARS) for _ in range(10))


def build_property_set(
    properties: dict[str, Any],
    *,
    msg_id: str | None = None,
    ts: int | None = None,
) -> str:
    """Encode a property_set command."""
    return json.dumps(
        {
            "id": msg_id or new_message_id(),
            "ts": int(time.time()) if ts is None else ts,
            "code": CODE_PROPERTY_SET,
            "ack": 0,
            "data": {"properties": properties},
        },
        separators=(",", ":"),
    )


# Brightness: Home Assistant uses 1-255, the lights 0-100.


def brightness_to_device(brightness: int) -> int:
    """Home Assistant brightness (1-255) to bright_value (1-100)."""
    return max(1, min(100, round(brightness * 100 / 255)))


def brightness_from_device(value: int) -> int:
    """bright_value (0-100) to Home Assistant brightness (0-255)."""
    return max(0, min(255, round(value * 255 / 100)))


# Colour: colour_data is HHHHSSSSVVVV hex, H 0-360, S and V 0-1000.


def encode_colour(hue: float, saturation: float, value: int = 1000) -> str:
    """Home Assistant hue (0-360) and saturation (0-100) to colour_data.

    Value stays at full: brightness is set separately with bright_value.
    """
    h = round(hue) % 360
    s = max(0, min(1000, round(saturation * 10)))
    v = max(0, min(1000, value))
    return f"{h:04x}{s:04x}{v:04x}"


def decode_colour(colour_data: str) -> tuple[float, float] | None:
    """colour_data to Home Assistant (hue, saturation); None if malformed."""
    if not isinstance(colour_data, str) or not _COLOUR_RE.match(colour_data):
        return None
    h = int(colour_data[0:4], 16)
    s = int(colour_data[4:8], 16)
    return float(min(h, 360) % 360), min(s, 1000) / 10


# Effects: the 20 scenes and the 8 music modes.

EFFECT_LIST: list[str] = [*SCENES.values(), *(MUSIC_PREFIX + n for n in MUSIC.values())]


def effect_to_properties(effect: str) -> dict[str, Any] | None:
    """Properties that start an effect; None if the name is unknown."""
    for number, name in SCENES.items():
        if effect == name:
            return {WORK_MODE: MODE_SCENE, FIXED_SCENE_1: number}
    for number, name in MUSIC.items():
        if effect == MUSIC_PREFIX + name:
            return {WORK_MODE: MODE_MUSIC, DEVICE_MUSIC: number}
    return None


def effect_from_properties(props: dict[str, Any]) -> str | None:
    """The running effect's name, or None in colour (or unknown) mode."""
    mode = props.get(WORK_MODE)
    if mode == MODE_SCENE:
        return SCENES.get(props.get(FIXED_SCENE_1))  # type: ignore[arg-type]
    if mode == MODE_MUSIC:
        name = MUSIC.get(props.get(DEVICE_MUSIC))  # type: ignore[arg-type]
        return MUSIC_PREFIX + name if name else None
    return None
