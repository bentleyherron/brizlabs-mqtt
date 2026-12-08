"""Config flow tests."""

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.mqtt import MqttServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.brizlabs_mqtt.const import DOMAIN

from .common import DEVICE, PRODUCT, REPORT

DATA = {"product_id": PRODUCT, "device_id": DEVICE}


@pytest.fixture(autouse=True)
def no_setup():
    with patch(
        "custom_components.brizlabs_mqtt.async_setup_entry", return_value=True
    ) as mock:
        yield mock


def _discovery(topic: str = REPORT) -> MqttServiceInfo:
    return MqttServiceInfo(
        topic=topic,
        payload='{"id":"x","ts":1,"code":"property_report","ack":0,'
        '"data":{"properties":{"switch_led":true}}}',
        qos=0,
        retain=False,
        subscribed_topic="rlink/v2/+/+/report",
        timestamp=0,
    )


async def test_discovery(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_MQTT}, data=_discovery()
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "mqtt_confirm"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Front String 1"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Front String 1"
    assert result["data"] == DATA
    assert result["result"].unique_id == DEVICE


async def test_discovery_bad_topic(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_MQTT},
        data=_discovery("rlink/v2/x/report"),
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "invalid_discovery_info"


async def test_discovery_already_configured(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_MQTT}, data=_discovery()
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"product_id": PRODUCT, "device_id": f" {DEVICE} "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "BrizLabs 30B7"
    assert result["data"] == DATA


async def test_user_invalid_then_fixed(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"product_id": "ab", "device_id": "rn/01#"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"product_id": "invalid_id", "device_id": "invalid_id"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"product_id": PRODUCT, "device_id": DEVICE, "name": "Porch"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Porch"


async def test_user_already_configured(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"product_id": PRODUCT, "device_id": DEVICE}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
