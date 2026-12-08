"""Config flow: discovery from MQTT reports, or manual add."""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers.service_info.mqtt import MqttServiceInfo

from . import protocol
from .const import CONF_DEVICE_ID, CONF_PRODUCT_ID, DEFAULT_PRODUCT_ID, DOMAIN


def _default_name(device_id: str) -> str:
    return f"BrizLabs {device_id[-4:]}"


class BrizLabsMqttConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add one light set per config entry, keyed by device ID."""

    VERSION = 1

    def __init__(self) -> None:
        self._product_id = ""
        self._device_id = ""

    async def async_step_mqtt(
        self, discovery_info: MqttServiceInfo
    ) -> ConfigFlowResult:
        """A set published a report on rlink/v2/+/+/report."""
        ids = protocol.parse_report_topic(discovery_info.topic)
        if ids is None:
            return self.async_abort(reason="invalid_discovery_info")
        self._product_id, self._device_id = ids

        await self.async_set_unique_id(self._device_id)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"device_id": self._device_id}
        return await self.async_step_mqtt_confirm()

    async def async_step_mqtt_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a name for the discovered set."""
        if user_input is not None:
            return self._create(user_input[CONF_NAME])
        return self.async_show_form(
            step_id="mqtt_confirm",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_NAME, default=_default_name(self._device_id)
                    ): str
                }
            ),
            description_placeholders={"device_id": self._device_id},
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a set by its product and device IDs."""
        errors: dict[str, str] = {}
        if user_input is not None:
            product_id = user_input[CONF_PRODUCT_ID].strip()
            device_id = user_input[CONF_DEVICE_ID].strip()
            if not protocol.valid_id(product_id):
                errors[CONF_PRODUCT_ID] = "invalid_id"
            if not protocol.valid_id(device_id):
                errors[CONF_DEVICE_ID] = "invalid_id"
            if not errors:
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                self._product_id, self._device_id = product_id, device_id
                name = user_input.get(CONF_NAME) or _default_name(device_id)
                return self._create(name)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(
                    {
                        probatio.Required(CONF_PRODUCT_ID): str,
                        probatio.Required(CONF_DEVICE_ID): str,
                        probatio.Optional(CONF_NAME): str,
                    }
                ),
                user_input or {CONF_PRODUCT_ID: DEFAULT_PRODUCT_ID},
            ),
            errors=errors,
        )

    def _create(self, name: str) -> ConfigFlowResult:
        return self.async_create_entry(
            title=name,
            data={
                CONF_PRODUCT_ID: self._product_id,
                CONF_DEVICE_ID: self._device_id,
            },
        )
