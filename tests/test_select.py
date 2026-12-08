"""The Scene, Color scheme and Color selects."""

import pytest
from homeassistant.components.light import ATTR_EFFECT, ATTR_HS_COLOR, EFFECT_OFF
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.components.select import (
    ATTR_OPTION,
    ATTR_OPTIONS,
    SERVICE_SELECT_OPTION,
)
from homeassistant.components.select import DOMAIN as SELECT_DOMAIN
from homeassistant.const import SERVICE_TURN_ON, STATE_ON, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.brizlabs_mqtt import catalog

from .common import BLUE, WHITE_RED
from .conftest import COLOR, LIGHT, SCENE, SCHEME, call, receive, report, sent


async def select(hass: HomeAssistant, entity_id: str, option: str) -> None:
    await call(
        hass, SELECT_DOMAIN, SERVICE_SELECT_OPTION, entity_id, **{ATTR_OPTION: option}
    )


@pytest.mark.parametrize(
    ("entity_id", "choices"),
    [(SCENE, catalog.SCENES), (SCHEME, catalog.SCHEMES), (COLOR, catalog.COLORS)],
)
async def test_options(
    hass: HomeAssistant, client, entity_id: str, choices: catalog.Choices
) -> None:
    state = hass.states.get(entity_id)
    assert state.state == STATE_UNKNOWN
    assert state.attributes[ATTR_OPTIONS] == choices.names

    with pytest.raises(ServiceValidationError):
        await select(hass, entity_id, "nope")
    client.async_publish.assert_not_called()


async def test_select_scene(hass: HomeAssistant, client) -> None:
    await select(hass, SCENE, "Stripe Flow")
    assert sent(client) == {
        "switch_led": True,
        "work_mode": "scene",
        "fixed_scene_1": 18,
    }
    assert hass.states.get(SCENE).state == "Stripe Flow"
    assert hass.states.get(LIGHT).attributes[ATTR_EFFECT] == "Stripe Flow"


async def test_select_scheme(hass: HomeAssistant, client) -> None:
    await select(hass, SCHEME, "White/Red")
    assert sent(client) == {"switch_led": True, **WHITE_RED}
    assert hass.states.get(SCHEME).state == "White/Red"
    light = hass.states.get(LIGHT)
    assert light.state == STATE_ON
    assert light.attributes[ATTR_EFFECT] == EFFECT_OFF


async def test_select_color(hass: HomeAssistant, client) -> None:
    await select(hass, COLOR, "Blue")
    assert sent(client) == {"switch_led": True, **BLUE}
    assert hass.states.get(COLOR).state == "Blue"
    assert hass.states.get(LIGHT).attributes[ATTR_HS_COLOR] == (240, 100)

    # A color with no name.
    await call(hass, LIGHT_DOMAIN, SERVICE_TURN_ON, LIGHT, hs_color=(200, 100))
    assert hass.states.get(COLOR).state == STATE_UNKNOWN


async def test_a_color_and_a_scheme_replace_each_other(
    hass: HomeAssistant, client
) -> None:
    await select(hass, SCHEME, "Blue/Green")
    await select(hass, COLOR, "Blue")
    assert hass.states.get(SCHEME).state == STATE_UNKNOWN

    await select(hass, SCHEME, "Blue/Green")
    assert hass.states.get(COLOR).state == STATE_UNKNOWN


async def test_a_scene_takes_the_colors_of_the_scheme(
    hass: HomeAssistant, client
) -> None:
    await select(hass, SCHEME, "White/Red")
    await select(hass, SCENE, "Wave")
    assert sent(client) == {
        "switch_led": True,
        "work_mode": "scene",
        "fixed_scene_1": 19,
        "fixed_scene_3": "ffffff,ff0000",
    }
    # The scheme stays selected, as the scene's colors.
    assert hass.states.get(SCHEME).state == "White/Red"

    # Selecting it again ends the scene.
    await select(hass, SCHEME, "White/Red")
    assert hass.states.get(SCENE).state == STATE_UNKNOWN
    assert hass.states.get(SCHEME).state == "White/Red"


async def test_a_scene_in_other_colors_shows_no_scheme(
    hass: HomeAssistant, client
) -> None:
    await select(hass, SCHEME, "Rainbow")
    await receive(
        hass, report(work_mode="scene", fixed_scene_1=4, fixed_scene_3="ff0000")
    )
    assert hass.states.get(SCHEME).state == STATE_UNKNOWN
