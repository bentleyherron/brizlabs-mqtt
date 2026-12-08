"""One light set: its known state, and the messages to and from it."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from homeassistant.components import mqtt
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo

from . import look, protocol
from .const import DOMAIN, MANUFACTURER, MODEL

_LOGGER = logging.getLogger(__name__)

# A set answers a command without switch_led (seen after every isForward change)
# with a switch_led report that is wrong. One report that contradicts what is
# known is ignored for this long after the command.
_FALSE_SWITCH_REPORT_WINDOW = 3.0


class BrizLabsDevice:
    """A set's state, kept from its reports and from the commands sent to it.

    A set can't be asked for its state and reports little of it, so
    ``properties`` holds the last known value of each data point.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        product_id: str,
        device_id: str,
        name: str,
    ) -> None:
        self.hass = hass
        self._entry_id = entry_id
        self.product_id = product_id
        self.device_id = device_id
        self.properties: dict[str, Any] = {}
        self._name = name
        self._firmware: str | None = None
        self._report_topic = protocol.report_topic(product_id, device_id)
        self._issue_topic = protocol.issue_topic(product_id, device_id)
        self._listeners: list[Callable[[], None]] = []
        self._unsubscribe: CALLBACK_TYPE | None = None
        self._last_uptime: int | None = None
        self._last_heard = 0.0
        self._restore_pending = False
        self._ignore_switch_report_until = 0.0

    @property
    def device_info(self) -> DeviceInfo:
        info = DeviceInfo(
            identifiers={(DOMAIN, self.device_id)},
            name=self._name,
            manufacturer=MANUFACTURER,
            model=MODEL,
            model_id=self.product_id,
            serial_number=self.device_id,
        )
        # Left out while unknown, so as not to clear the version on record.
        if self._firmware is not None:
            info["sw_version"] = self._firmware
        return info

    async def async_start(self) -> None:
        self._unsubscribe = await mqtt.async_subscribe(
            self.hass, self._report_topic, self._handle_message, qos=1
        )

    @callback
    def async_stop(self) -> None:
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def seed(self, properties: dict[str, Any]) -> None:
        """Take properties saved before a restart, where none are known yet."""
        self._update({**protocol.normalize_properties(properties), **self.properties})

    async def async_set(self, properties: dict[str, Any]) -> None:
        """Send properties, completed so that the set shows the right thing."""
        await self.async_send(look.complete_properties(properties, self.properties))

    async def async_send(self, properties: dict[str, Any]) -> None:
        """Send properties as given, and take them as the set's state."""
        await mqtt.async_publish(
            self.hass,
            self._issue_topic,
            protocol.build_property_set(properties),
            qos=1,
        )
        self._ignore_switch_report_until = (
            0.0
            if protocol.SWITCH_LED in properties
            else time.monotonic() + _FALSE_SWITCH_REPORT_WINDOW
        )
        self._update(look.merged(self.properties, properties))

    @callback
    def _update(self, properties: dict[str, Any]) -> None:
        self.properties = properties
        for listener in list(self._listeners):
            listener()

    @callback
    def _handle_message(self, msg: mqtt.ReceiveMessage) -> None:
        message = protocol.parse_message(msg.payload)
        if message is None:
            _LOGGER.debug("Ignoring unreadable message on %s", msg.topic)
            return
        now = time.monotonic()
        rebooted = protocol.rebooted(
            message.uptime, self._last_uptime, now - self._last_heard
        )
        self._last_uptime, self._last_heard = message.uptime, now

        if message.code == protocol.CODE_INFO:
            # A booting set sends info several times, then reports switch_led.
            # Its look is sent again on that report, which says if it is on.
            self._restore_pending = self._restore_pending or rebooted
            self._set_firmware(message.data.get("version"))
        elif message.code == protocol.CODE_PROPERTY_REPORT:
            self._handle_report(message.properties)
        else:
            _LOGGER.debug("Unhandled %s message from %s", message.code, self.device_id)

    @callback
    def _handle_report(self, properties: dict[str, Any]) -> None:
        if self._is_false_switch_report(properties):
            _LOGGER.debug("Ignoring a false switch_led report from %s", self.device_id)
            return
        if properties:
            self._update(look.merged(self.properties, properties))
        if self._restore_pending:
            self._restore_pending = False
            self.hass.async_create_task(self._async_restore_after_reboot())

    def _is_false_switch_report(self, properties: dict[str, Any]) -> bool:
        if (
            properties.keys() != {protocol.SWITCH_LED}
            or properties[protocol.SWITCH_LED]
            == self.properties.get(protocol.SWITCH_LED)
            or time.monotonic() >= self._ignore_switch_report_until
        ):
            return False
        self._ignore_switch_report_until = 0.0
        return True

    async def _async_restore_after_reboot(self) -> None:
        commands = look.commands_after_reboot(self.properties)
        self._update(look.kept_through_reboot(self.properties))
        try:
            for properties in commands:
                await self.async_send(properties)
        except HomeAssistantError as err:
            _LOGGER.warning(
                "Could not restore %s after a reboot: %s", self.device_id, err
            )

    @callback
    def _set_firmware(self, version: Any) -> None:
        if not isinstance(version, str) or version == self._firmware:
            return
        self._firmware = version
        registry = dr.async_get(self.hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, self.device_id), self._entry_id
        )
        if device is not None:
            registry.async_update_device(device.id, sw_version=version)
