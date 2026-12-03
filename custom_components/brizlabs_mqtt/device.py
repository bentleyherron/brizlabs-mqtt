"""One light set's MQTT link: subscribes to its reports and sends commands."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from homeassistant.components import mqtt
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback

from . import protocol

_LOGGER = logging.getLogger(__name__)


class BrizLabsDevice:
    """State and messaging for one set.

    ``properties`` holds the last known value of each data point, from the
    set's reports and from commands sent to it (the set echoes every command).
    """

    def __init__(self, hass: HomeAssistant, product_id: str, device_id: str) -> None:
        self.hass = hass
        self.product_id = product_id
        self.device_id = device_id
        self.properties: dict[str, Any] = {}
        self.firmware: str | None = None
        self._listeners: list[Callable[[], None]] = []
        self._unsubscribe: CALLBACK_TYPE | None = None

    @property
    def report_topic(self) -> str:
        return protocol.report_topic(self.product_id, self.device_id)

    @property
    def issue_topic(self) -> str:
        return protocol.issue_topic(self.product_id, self.device_id)

    async def async_start(self) -> None:
        """Subscribe to the set's reports."""
        self._unsubscribe = await mqtt.async_subscribe(
            self.hass, self.report_topic, self._handle_message, qos=1
        )

    @callback
    def async_stop(self) -> None:
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Call listener after each state change; returns the remover."""
        self._listeners.append(listener)

        @callback
        def remove() -> None:
            self._listeners.remove(listener)

        return remove

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def _handle_message(self, msg: mqtt.ReceiveMessage) -> None:
        message = protocol.parse_message(msg.payload)
        if message is None:
            _LOGGER.debug("Ignoring unreadable message on %s", msg.topic)
            return
        if message.code == protocol.CODE_PROPERTY_REPORT:
            if message.properties:
                self.properties.update(message.properties)
                self._notify()
        elif message.code == protocol.CODE_INFO:
            version = message.data.get("version")
            if isinstance(version, str) and version != self.firmware:
                self.firmware = version
                self._notify()
        else:
            _LOGGER.debug("Unhandled %s message from %s", message.code, self.device_id)

    @callback
    def restore(self, properties: dict[str, Any]) -> None:
        """Seed state saved before a restart, without overwriting newer reports."""
        for key, value in protocol.normalize_properties(properties).items():
            self.properties.setdefault(key, value)
        self._notify()

    async def async_set(self, properties: dict[str, Any]) -> None:
        """Send a property_set and apply it optimistically."""
        await mqtt.async_publish(
            self.hass,
            self.issue_topic,
            protocol.build_property_set(properties),
            qos=1,
        )
        self.properties.update(properties)
        self._notify()
