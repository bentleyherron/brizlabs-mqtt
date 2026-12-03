"""Scaffold test: the integration loads."""

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.brizlabs_mqtt.const import DOMAIN


async def test_setup(hass: HomeAssistant) -> None:
    """The integration sets up with no configuration."""
    assert await async_setup_component(hass, DOMAIN, {})
    assert DOMAIN in hass.data
