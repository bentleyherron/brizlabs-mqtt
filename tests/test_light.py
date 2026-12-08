"""The light."""

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_EFFECT_LIST,
    ATTR_HS_COLOR,
    EFFECT_OFF,
)
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.const import (
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant

from custom_components.brizlabs_mqtt import catalog

from .common import BLUE, ENERGY_MUSIC, RAINBOW_SCENE
from .conftest import LIGHT, call, receive, report, sent


async def turn_on(hass: HomeAssistant, **data) -> None:
    await call(hass, LIGHT_DOMAIN, SERVICE_TURN_ON, LIGHT, **data)


async def test_unknown_until_heard_from(hass: HomeAssistant, client) -> None:
    state = hass.states.get(LIGHT)
    assert state.state == STATE_UNKNOWN
    assert state.attributes[ATTR_EFFECT_LIST] == [
        EFFECT_OFF,
        *catalog.SCENES.names,
        *catalog.MUSIC_MODES.names,
    ]


async def test_reports_set_the_state(hass: HomeAssistant, client) -> None:
    await receive(hass, report(switch_led=True, bright_value=20, **BLUE))
    state = hass.states.get(LIGHT)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_BRIGHTNESS] == 51
    assert state.attributes[ATTR_HS_COLOR] == (240.0, 100.0)
    assert state.attributes[ATTR_EFFECT] == EFFECT_OFF

    await receive(hass, report(**RAINBOW_SCENE))
    assert hass.states.get(LIGHT).attributes[ATTR_EFFECT] == "Rainbow"

    # In music mode a set reports numbers as strings.
    await receive(hass, report(work_mode="music", device_music="3", bright_value="100"))
    state = hass.states.get(LIGHT)
    assert state.attributes[ATTR_EFFECT] == "Music: Energy"
    assert state.attributes[ATTR_BRIGHTNESS] == 255

    await receive(hass, report(switch_led=False))
    assert hass.states.get(LIGHT).state == STATE_OFF


async def test_turn_on_and_off(hass: HomeAssistant, client) -> None:
    await turn_on(hass)
    assert sent(client) == {"switch_led": True}
    assert hass.states.get(LIGHT).state == STATE_ON

    await call(hass, LIGHT_DOMAIN, SERVICE_TURN_OFF, LIGHT)
    assert sent(client) == {"switch_led": False}
    assert hass.states.get(LIGHT).state == STATE_OFF


async def test_brightness_and_color(hass: HomeAssistant, client) -> None:
    await turn_on(hass, brightness=51, hs_color=(240, 100))
    assert sent(client) == {"switch_led": True, "bright_value": 20, **BLUE}


async def test_effects(hass: HomeAssistant, client) -> None:
    await turn_on(hass, effect="Chasing")
    assert sent(client) == {
        "switch_led": True,
        "work_mode": "scene",
        "fixed_scene_1": 4,
    }
    assert hass.states.get(LIGHT).attributes[ATTR_EFFECT] == "Chasing"

    await turn_on(hass, effect="Music: Energy")
    assert sent(client) == {"switch_led": True, **ENERGY_MUSIC}

    await turn_on(hass, effect=EFFECT_OFF)
    assert sent(client) == {"switch_led": True, "work_mode": "colour"}
    assert hass.states.get(LIGHT).attributes[ATTR_EFFECT] == EFFECT_OFF


async def test_turning_on_carries_the_look(hass: HomeAssistant, client) -> None:
    """A set told only to switch on restarts its stock pattern."""
    await receive(hass, report(bright_value=40, **RAINBOW_SCENE))

    await turn_on(hass)
    assert sent(client) == {"switch_led": True, "bright_value": 40, **RAINBOW_SCENE}

    await turn_on(hass, brightness=51)
    assert sent(client) == {"switch_led": True, "bright_value": 20, **RAINBOW_SCENE}
