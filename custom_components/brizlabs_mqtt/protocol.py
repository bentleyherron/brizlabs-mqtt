"""The lights' MQTT messages. No Home Assistant imports.

The lights run the Rino "rlink" firmware. A set publishes to
``rlink/v2/<productId>/<deviceId>/report`` and takes commands on ``.../issue``::

    {"id": "<random>", "ts": <int>, "code": "property_set", "ack": 0,
     "data": {"properties": {"switch_led": true}}}

There is no command to read state. A set answers a ``property_set`` that has
``switch_led`` with a ``property_report`` of ``switch_led``; other commands may
get no answer. It sends ``info`` when it boots and whenever it reconnects to
the broker. ``ts`` in its messages is its uptime in seconds.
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
# Must match the mqtt filter in manifest.json.
DISCOVERY_TOPIC = f"{TOPIC_PREFIX}/+/+/report"

CODE_PROPERTY_SET = "property_set"
CODE_PROPERTY_REPORT = "property_report"
CODE_INFO = "info"

# Data points of product CI9BbKosSSJaab. The names are the firmware's.
SWITCH_LED = "switch_led"
WORK_MODE = "work_mode"
BRIGHT_VALUE = "bright_value"
COLOR_DATA = "colour_data"
PAINT_COLOR_DATA = "paint_colour_data"
COUNTDOWN = "countdown"
SENSITIVITY = "sensitivity"
DEVICE_MUSIC = "device_music"
FIXED_SCENE_1 = "fixed_scene_1"
FIXED_SCENE_3 = "fixed_scene_3"
SPEED = "speed"
IS_FORWARD = "isForward"

MODE_COLOR = "colour"
MODE_SCENE = "scene"
MODE_MUSIC = "music"

# In music mode a set reports numbers as strings: {"bright_value": "100"}.
_INT_DATA_POINTS = frozenset(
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
_BOOL_DATA_POINTS = frozenset({SWITCH_LED, IS_FORWARD})

_ID_RE = re.compile(r"^[A-Za-z0-9]{4,64}$")
_MESSAGE_ID_CHARS = string.ascii_letters + string.digits

# How far a set's uptime clock may run behind Home Assistant's: this fraction
# of the time that passed, plus a second for rounding.
_UPTIME_DRIFT = 0.01
_UPTIME_ROUNDING = 1


def valid_id(value: str) -> bool:
    return bool(_ID_RE.match(value))


def report_topic(product_id: str, device_id: str) -> str:
    return f"{TOPIC_PREFIX}/{product_id}/{device_id}/report"


def issue_topic(product_id: str, device_id: str) -> str:
    return f"{TOPIC_PREFIX}/{product_id}/{device_id}/issue"


def parse_report_topic(topic: str) -> tuple[str, str] | None:
    prefix, _, rest = topic.partition(f"{TOPIC_PREFIX}/")
    parts = rest.split("/")
    if prefix or len(parts) != 3 or parts[2] != "report":
        return None
    product_id, device_id, _ = parts
    if not (valid_id(product_id) and valid_id(device_id)):
        return None
    return product_id, device_id


@dataclass(frozen=True)
class Message:
    code: str
    data: dict[str, Any] = field(default_factory=dict)
    uptime: int | None = None

    @property
    def properties(self) -> dict[str, Any]:
        """A property_report's properties, normalized; empty for other codes."""
        properties = self.data.get("properties")
        return normalize_properties(properties) if isinstance(properties, dict) else {}


def normalize_properties(properties: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for key, value in properties.items():
        if isinstance(value, str):
            if key in _INT_DATA_POINTS:
                try:
                    value = int(value.strip())
                except ValueError:
                    pass
            elif key in _BOOL_DATA_POINTS:
                value = {"true": True, "false": False}.get(value.strip().lower(), value)
        normalized[key] = value
    return normalized


def parse_message(payload: str | bytes | bytearray) -> Message | None:
    try:
        message = json.loads(payload)
    except ValueError:
        return None
    if not isinstance(message, dict) or not isinstance(message.get("code"), str):
        return None
    data = message.get("data")
    ts = message.get("ts")
    return Message(
        code=message["code"],
        data=data if isinstance(data, dict) else {},
        uptime=ts if type(ts) is int and ts >= 0 else None,
    )


def build_property_set(properties: dict[str, Any]) -> str:
    return json.dumps(
        {
            "id": "".join(secrets.choice(_MESSAGE_ID_CHARS) for _ in range(10)),
            "ts": int(time.time()),
            "code": CODE_PROPERTY_SET,
            "ack": 0,
            "data": {"properties": properties},
        },
        separators=(",", ":"),
    )


def rebooted(uptime: int | None, last_uptime: int | None, elapsed: float) -> bool:
    """Whether a set restarted since it was last heard from, elapsed seconds ago.

    A set that kept running has an uptime that grew by the time that passed.
    Without both uptimes there is no telling, and a reboot is assumed: sending
    a look the set already shows costs nothing, missing a reboot loses it.
    """
    if uptime is None or last_uptime is None:
        return True
    still_running = last_uptime + elapsed * (1 - _UPTIME_DRIFT) - _UPTIME_ROUNDING
    return uptime < still_running
