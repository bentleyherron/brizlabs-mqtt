"""BrizLabs RY string lights over local MQTT.

Scaffold only: the config flow, protocol module and entities arrive in the
next change.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration (nothing to do until config entries exist)."""
    hass.data.setdefault(DOMAIN, {})
    return True
