"""Shared fixtures."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.brizlabs_mqtt.const import (
    CONF_DEVICE_ID,
    CONF_PRODUCT_ID,
    DOMAIN,
)

PRODUCT = "CI9BbKosSSJaab"
DEVICE = "rn01A120ffe630B7"
REPORT = f"rlink/v2/{PRODUCT}/{DEVICE}/report"
ISSUE = f"rlink/v2/{PRODUCT}/{DEVICE}/issue"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load integrations from custom_components/."""
    yield


@pytest.fixture
def config_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Front String 1",
        unique_id=DEVICE,
        data={CONF_PRODUCT_ID: PRODUCT, CONF_DEVICE_ID: DEVICE},
    )
