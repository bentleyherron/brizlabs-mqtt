"""The set_scene_colors and set_properties services."""

import probatio
import pytest
from homeassistant.components.light import ATTR_EFFECT
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant

from custom_components.brizlabs_mqtt.const import DOMAIN

from .conftest import LIGHT, REVERSE, SPEED, call, receive, report, sent


async def test_set_scene_colors(hass: HomeAssistant, client) -> None:
    await receive(hass, report(switch_led=True))
    await call(hass, DOMAIN, "set_scene_colors", LIGHT, colors=["ff0000", [0, 255, 0]])
    assert sent(client) == {"fixed_scene_3": "ff0000,00ff00"}

    await call(
        hass, DOMAIN, "set_scene_colors", LIGHT, colors="#0000ff", scene="Chasing"
    )
    assert sent(client) == {
        "work_mode": "scene",
        "fixed_scene_1": 4,
        "fixed_scene_3": "0000ff",
    }
    assert hass.states.get(LIGHT).attributes[ATTR_EFFECT] == "Chasing"


@pytest.mark.parametrize(
    "data",
    [
        {"colors": []},
        {"colors": ["red"]},
        {"colors": ["ff0000"] * 37},
        {"colors": ["ff0000"], "scene": "Music: Jazz"},
    ],
)
async def test_set_scene_colors_rejects(
    hass: HomeAssistant, client, data: dict
) -> None:
    with pytest.raises(probatio.Invalid):
        await call(hass, DOMAIN, "set_scene_colors", LIGHT, **data)
    client.async_publish.assert_not_called()


async def test_set_properties(hass: HomeAssistant, client) -> None:
    properties = {"speed": 20, "isForward": False}
    await call(hass, DOMAIN, "set_properties", LIGHT, properties=properties)
    assert sent(client) == properties
    assert hass.states.get(SPEED).state == "20.0"
    assert hass.states.get(REVERSE).state == STATE_ON


async def test_set_properties_sends_them_as_given(hass: HomeAssistant, client) -> None:
    await receive(hass, report(work_mode="scene", fixed_scene_1=9, bright_value=40))
    await call(hass, DOMAIN, "set_properties", LIGHT, properties={"switch_led": True})
    assert sent(client) == {"switch_led": True}


@pytest.mark.parametrize("properties", [{}, {1: True}, "speed"])
async def test_set_properties_rejects(
    hass: HomeAssistant, client, properties: object
) -> None:
    with pytest.raises(probatio.Invalid):
        await call(hass, DOMAIN, "set_properties", LIGHT, properties=properties)
    client.async_publish.assert_not_called()
