"""The Scene speed, Music sensitivity and Off timer numbers."""

import pytest
from homeassistant.components.number import ATTR_VALUE, SERVICE_SET_VALUE
from homeassistant.components.number import DOMAIN as NUMBER_DOMAIN
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant

from .conftest import SENSITIVITY, SPEED, TIMER, call, receive, report, sent


async def test_unknown_until_reported(hass: HomeAssistant, client) -> None:
    for entity_id in (SPEED, SENSITIVITY, TIMER):
        assert hass.states.get(entity_id).state == STATE_UNKNOWN

    await receive(hass, report(speed=80, sensitivity="50", countdown=3600))
    assert hass.states.get(SPEED).state == "80.0"
    assert hass.states.get(SENSITIVITY).state == "50.0"
    assert hass.states.get(TIMER).state == "60.0"


@pytest.mark.parametrize(
    ("entity_id", "value", "properties"),
    [
        (SPEED, 80, {"speed": 80}),
        (SENSITIVITY, 30, {"sensitivity": 30}),
        # The off timer is set in minutes and sent in seconds.
        (TIMER, 1, {"countdown": 60}),
        (TIMER, 0, {"countdown": 0}),
    ],
)
async def test_set_value(
    hass: HomeAssistant, client, entity_id: str, value: int, properties: dict
) -> None:
    await call(hass, NUMBER_DOMAIN, SERVICE_SET_VALUE, entity_id, **{ATTR_VALUE: value})
    assert sent(client) == properties
    assert hass.states.get(entity_id).state == f"{value}.0"
