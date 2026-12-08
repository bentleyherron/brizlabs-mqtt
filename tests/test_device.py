"""A set's messages, and what Home Assistant keeps of its state."""

from unittest.mock import patch

import pytest
from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_EFFECT
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import SERVICE_TURN_ON, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_restore_cache_with_extra_data,
)
from pytest_homeassistant_custom_component.typing import MqttMockHAClient

from custom_components.brizlabs_mqtt.const import DOMAIN

from .common import BLUE, DEVICE, RAINBOW_SCENE
from .conftest import (
    LIGHT,
    REVERSE,
    SPEED,
    call,
    info,
    published,
    receive,
    report,
)


async def boot(hass: HomeAssistant, client: MqttMockHAClient) -> list[dict]:
    """Power cycle the set, as captured; returns the commands that follow."""
    client.async_publish.reset_mock()
    await receive(hass, *[info(2)] * 9, report(3, switch_led=True))
    return published(client)


async def test_unreadable_messages_are_ignored(hass: HomeAssistant, client) -> None:
    await receive(hass, "garbage", '{"code":"mystery"}', report(switch_led=True))
    assert hass.states.get(LIGHT).state == STATE_ON


@pytest.mark.usefixtures("client")
async def test_info_sets_the_firmware_version(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    await receive(hass, info(3))
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, DEVICE), config_entry.entry_id
    )
    assert device is not None
    assert (device.manufacturer, device.sw_version) == ("BrizLabs", "0.3.4")


async def test_state_outlasts_a_restart(
    hass: HomeAssistant, mqtt_mock: MqttMockHAClient, config_entry: MockConfigEntry
) -> None:
    saved = {"switch_led": True, "bright_value": "100", "speed": 80, **RAINBOW_SCENE}
    mock_restore_cache_with_extra_data(hass, [(State(LIGHT, STATE_ON), saved)])
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(LIGHT)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_EFFECT] == "Rainbow"
    assert state.attributes[ATTR_BRIGHTNESS] == 255
    assert hass.states.get(SPEED).state == "80.0"

    # What the set says wins over what was saved.
    await receive(hass, report(switch_led=False))
    assert hass.states.get(LIGHT).state == STATE_OFF


async def test_reboot_restores_the_look(hass: HomeAssistant, client) -> None:
    on_blue = {"switch_led": True, "bright_value": 40, **BLUE}
    await receive(hass, report(countdown=60, **on_blue))
    assert await boot(hass, client) == [on_blue]

    # A scene follows the color it replaced.
    scene = {**RAINBOW_SCENE, "fixed_scene_3": "ff0000"}
    await receive(hass, report(**scene))
    assert await boot(hass, client) == [
        on_blue,
        {"switch_led": True, "bright_value": 40, **scene},
    ]


async def test_reboot_forgets_what_is_not_restored(hass: HomeAssistant, client) -> None:
    # A scene alone can't be shown again.
    await receive(hass, report(bright_value=40, **RAINBOW_SCENE))
    assert await boot(hass, client) == []
    state = hass.states.get(LIGHT)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_EFFECT) is None
    assert state.attributes.get(ATTR_BRIGHTNESS) is None


async def test_reboot_keeps_the_scene_settings(hass: HomeAssistant, client) -> None:
    settings = {"speed": 0, "isForward": False}
    await receive(hass, report(switch_led=True, **settings))
    assert await boot(hass, client) == [settings]
    assert hass.states.get(SPEED).state == "0.0"
    assert hass.states.get(REVERSE).state == STATE_ON


async def test_reboot_when_commands_fail(hass: HomeAssistant, client, caplog) -> None:
    await receive(hass, report(switch_led=True, **BLUE))
    client.async_publish.side_effect = HomeAssistantError("broker gone")
    await receive(hass, info(2), report(3, switch_led=True))
    assert "Could not restore" in caplog.text
    assert hass.states.get(LIGHT).state == STATE_ON


async def test_reconnect_is_no_reboot(hass: HomeAssistant, client) -> None:
    """A set sends info when it reconnects to the broker too."""
    await receive(hass, report(switch_led=True, bright_value=40, **BLUE))
    client.async_publish.reset_mock()
    await receive(hass, info(601), report(601, switch_led=True))
    assert published(client) == []
    assert hass.states.get(LIGHT).attributes[ATTR_BRIGHTNESS] == 102


async def test_false_off_report(hass: HomeAssistant, client, freezer) -> None:
    """A lit set answers an isForward change with a report that it is off."""
    await receive(hass, report(switch_led=True))
    await call(hass, SWITCH_DOMAIN, SERVICE_TURN_ON, REVERSE)
    await receive(hass, report(switch_led=False))
    assert hass.states.get(LIGHT).state == STATE_ON

    # Only the first one is false, and only right after the command.
    await receive(hass, report(switch_led=False))
    assert hass.states.get(LIGHT).state == STATE_OFF

    await receive(hass, report(switch_led=True))
    await call(hass, SWITCH_DOMAIN, SERVICE_TURN_ON, REVERSE)
    freezer.tick(60)
    await receive(hass, report(switch_led=False))
    assert hass.states.get(LIGHT).state == STATE_OFF


async def test_on_report_after_a_command_is_true(hass: HomeAssistant, client) -> None:
    await receive(hass, report(switch_led=False))
    await call(hass, SWITCH_DOMAIN, SERVICE_TURN_ON, REVERSE)
    await receive(hass, report(switch_led=True))
    assert hass.states.get(LIGHT).state == STATE_ON


async def test_setup_waits_for_mqtt(
    hass: HomeAssistant, mqtt_mock: MqttMockHAClient, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    with patch(
        "homeassistant.components.mqtt.async_wait_for_mqtt_client", return_value=False
    ):
        assert not await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("client")
async def test_unload(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.NOT_LOADED
