"""The lights' messages."""

import json
from pathlib import Path

import pytest

from custom_components.brizlabs_mqtt import protocol

from .common import DEVICE, ISSUE, PRODUCT, REPORT


def test_topics() -> None:
    assert protocol.report_topic(PRODUCT, DEVICE) == REPORT
    assert protocol.issue_topic(PRODUCT, DEVICE) == ISSUE
    assert protocol.parse_report_topic(REPORT) == (PRODUCT, DEVICE)


@pytest.mark.parametrize(
    "topic",
    [
        ISSUE,
        f"rlink/v1/{PRODUCT}/{DEVICE}/report",
        f"x/rlink/v2/{PRODUCT}/{DEVICE}/report",
        f"rlink/v2/{PRODUCT}/report",
        f"rlink/v2/{PRODUCT}/{DEVICE}/extra/report",
        f"rlink/v2/{PRODUCT}/+/report",
        "rlink/v2/abc/def/report",
    ],
)
def test_parse_report_topic_rejects(topic: str) -> None:
    assert protocol.parse_report_topic(topic) is None


def test_discovery_topic_matches_the_manifest() -> None:
    manifest = Path(protocol.__file__).with_name("manifest.json")
    assert json.loads(manifest.read_text())["mqtt"] == [protocol.DISCOVERY_TOPIC]


def test_parse_property_report() -> None:
    # Captured from a set.
    message = protocol.parse_message(
        '{"id":"0ySiepnMua","ts":84,"code":"property_report","ack":0,'
        '"data":{"properties":{"switch_led":true}}}'
    )
    assert message == protocol.Message(
        code="property_report", data={"properties": {"switch_led": True}}, uptime=84
    )
    assert message.properties == {"switch_led": True}


def test_parse_info() -> None:
    # Captured from a set.
    message = protocol.parse_message(
        '{"id":"HMQFBuRrKK","ts":29,"code":"info","ack":0,"data":{"checkPwd":0,'
        '"bindStatus":1,"version":"0.3.4","mcuVersion":"0.3.4"}}'
    )
    assert message is not None
    assert (message.code, message.uptime) == ("info", 29)
    assert message.data["version"] == "0.3.4"
    assert message.properties == {}


@pytest.mark.parametrize("payload", ["", "not json", "[]", '{"id":"x"}', b"\xff"])
def test_parse_message_rejects(payload: str | bytes) -> None:
    assert protocol.parse_message(payload) is None


@pytest.mark.parametrize("ts", ['"84"', "-1", "true", "1.5", "null"])
def test_unreadable_uptime(ts: str) -> None:
    message = protocol.parse_message(f'{{"ts":{ts},"code":"info"}}')
    assert message is not None
    assert message.uptime is None


def test_normalize_properties() -> None:
    # In music mode a set reports numbers as strings.
    assert protocol.normalize_properties(
        {
            "bright_value": "100",
            "sensitivity": " 50 ",
            "switch_led": "true",
            "isForward": "False",
            "speed": "fast",
            "work_mode": "music",
            "fixed_scene_3": "ff0000",
        }
    ) == {
        "bright_value": 100,
        "sensitivity": 50,
        "switch_led": True,
        "isForward": False,
        "speed": "fast",
        "work_mode": "music",
        "fixed_scene_3": "ff0000",
    }


def test_build_property_set() -> None:
    command = json.loads(protocol.build_property_set({"switch_led": False}))
    assert len(command.pop("id")) == 10
    assert command.pop("ts") > 1_700_000_000
    assert command == {
        "code": "property_set",
        "ack": 0,
        "data": {"properties": {"switch_led": False}},
    }


@pytest.mark.parametrize(
    ("uptime", "last_uptime", "elapsed", "rebooted"),
    [
        # Captured: a power cut, then a broker restart 270 s later.
        (2, 616, 40.0, True),
        (272, 3, 269.0, False),
        # A boot so slow that it outlasts the uptime last seen.
        (100, 3, 111.0, True),
        # Still running a day later, its clock a little behind.
        (86_300, 3, 86_400.0, False),
        # The same boot, announced again.
        (2, 2, 0.1, False),
        # Without both uptimes, a reboot is assumed.
        (None, 616, 40.0, True),
        (2, None, 40.0, True),
    ],
)
def test_rebooted(
    uptime: int | None, last_uptime: int | None, elapsed: float, rebooted: bool
) -> None:
    assert protocol.rebooted(uptime, last_uptime, elapsed) is rebooted
