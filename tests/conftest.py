"""Fixtures and helpers for the tests that run in Home Assistant."""

import json
from typing import Any

import pytest
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
)
from pytest_homeassistant_custom_component.typing import MqttMockHAClient

from custom_components.brizlabs_mqtt.const import (
    CONF_DEVICE_ID,
    CONF_PRODUCT_ID,
    DOMAIN,
)

from .common import DEVICE, ISSUE, PRODUCT, REPORT

LIGHT = "light.front_string_1"
SCENE = "select.front_string_1_scene"
SCHEME = "select.front_string_1_color_scheme"
COLOR = "select.front_string_1_color"
SPEED = "number.front_string_1_scene_speed"
SENSITIVITY = "number.front_string_1_music_sensitivity"
TIMER = "number.front_string_1_off_timer"
REVERSE = "switch.front_string_1_scene_reverse"

# A set that has been running for a while.
RUNNING = 600


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load integrations from custom_components/."""
    yield


@pytest.fixture
def expected_lingering_timers() -> bool:
    """The mocked MQTT client leaves its housekeeping timer running."""
    return True


@pytest.fixture
def config_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Front String 1",
        unique_id=DEVICE,
        data={CONF_PRODUCT_ID: PRODUCT, CONF_DEVICE_ID: DEVICE},
    )


@pytest.fixture
async def client(
    hass: HomeAssistant, mqtt_mock: MqttMockHAClient, config_entry: MockConfigEntry
) -> MqttMockHAClient:
    """The MQTT client, with the set added to Home Assistant."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return mqtt_mock


def report(uptime: int = RUNNING, **properties: Any) -> str:
    """A property_report as a set sends it."""
    return json.dumps(
        {
            "id": "r",
            "ts": uptime,
            "code": "property_report",
            "ack": 0,
            "data": {"properties": properties},
        }
    )


def info(uptime: int) -> str:
    """An info message as a set sends it when it boots or reconnects."""
    return json.dumps(
        {
            "id": "i",
            "ts": uptime,
            "code": "info",
            "ack": 0,
            "data": {
                "checkPwd": 0,
                "bindStatus": 1,
                "version": "0.3.4",
                "mcuVersion": "0.3.4",
            },
        }
    )


async def receive(hass: HomeAssistant, *payloads: str) -> None:
    """Deliver messages from the set."""
    for payload in payloads:
        async_fire_mqtt_message(hass, REPORT, payload)
    await hass.async_block_till_done()


def published(client: MqttMockHAClient) -> list[dict[str, Any]]:
    """The properties of each command sent to the set, oldest first."""
    commands = []
    for publish in client.async_publish.call_args_list:
        topic, payload, qos, _retain = publish.args
        message = json.loads(payload)
        assert (topic, qos, message["code"]) == (ISSUE, 1, "property_set")
        commands.append(message["data"]["properties"])
    return commands


def sent(client: MqttMockHAClient) -> dict[str, Any]:
    """The properties of the last command sent to the set."""
    return published(client)[-1]


async def call(
    hass: HomeAssistant, domain: str, service: str, entity_id: str, **data: Any
) -> None:
    await hass.services.async_call(
        domain, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True
    )
