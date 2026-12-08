"""The Scene reverse switch."""

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant

from .conftest import REVERSE, call, receive, report, sent


async def test_unknown_until_reported(hass: HomeAssistant, client) -> None:
    assert hass.states.get(REVERSE).state == STATE_UNKNOWN

    await receive(hass, report(isForward=False))
    assert hass.states.get(REVERSE).state == STATE_ON

    await receive(hass, report(isForward="true"))
    assert hass.states.get(REVERSE).state == STATE_OFF


async def test_turn_on_and_off(hass: HomeAssistant, client) -> None:
    await call(hass, SWITCH_DOMAIN, SERVICE_TURN_ON, REVERSE)
    assert sent(client) == {"isForward": False}
    assert hass.states.get(REVERSE).state == STATE_ON

    await call(hass, SWITCH_DOMAIN, SERVICE_TURN_OFF, REVERSE)
    assert sent(client) == {"isForward": True}
    assert hass.states.get(REVERSE).state == STATE_OFF
