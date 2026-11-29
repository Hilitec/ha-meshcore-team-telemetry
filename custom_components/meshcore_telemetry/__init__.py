import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_CHANNEL_IDX, CONF_MESHCORE_ENTRY_ID, DOMAIN, EVENT_MESSAGE,
    PLATFORMS, SIGNAL_NEW_DEVICE, SIGNAL_UPDATE_DEVICE,
)
from .coordinator import TelemetryCoordinator

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = TelemetryCoordinator(hass, entry)
    await coordinator.async_load()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def process_message(event):
        """Process a MeshCore event on Home Assistant's event loop."""
        data = event.data
        message = data.get("message")
        _LOGGER.debug(
            "MeshCore event received: entry_id=%s, type=%s, outgoing=%s, "
            "channel=%s, message_prefix=%s",
            data.get("entry_id"),
            data.get("message_type"),
            data.get("outgoing", False),
            data.get("channel_idx"),
            message[:5] if isinstance(message, str) else type(message).__name__,
        )
        if data.get("entry_id") != entry.data[CONF_MESHCORE_ENTRY_ID]:
            _LOGGER.debug("Ignoring MeshCore event: companion entry_id mismatch")
            return
        if data.get("message_type") != "channel" or data.get("outgoing", False):
            _LOGGER.debug("Ignoring MeshCore event: not an incoming channel message")
            return
        channel = entry.options.get(CONF_CHANNEL_IDX, entry.data.get(CONF_CHANNEL_IDX))
        if channel is not None and data.get("channel_idx") != channel:
            _LOGGER.debug("Ignoring MeshCore event: channel %s does not match %s", data.get("channel_idx"), channel)
            return
        if not isinstance(message, str) or not message.startswith("#TEL:"):
            _LOGGER.debug("Ignoring MeshCore event: message does not have #TEL: prefix")
            return

        _LOGGER.debug(
            "Received MeshCore telemetry event from %s on channel %s",
            data.get("sender_name", "unknown"),
            data.get("channel_idx", "unknown"),
        )
        record, is_new = coordinator.decode_event(data)
        if record is None:
            return
        if is_new:
            async_dispatcher_send(hass, SIGNAL_NEW_DEVICE, record["pubkey_prefix"])
        async_dispatcher_send(hass, SIGNAL_UPDATE_DEVICE, record["pubkey_prefix"])
        _LOGGER.debug(
            "Updated telemetry for %s (new_device=%s)",
            record["pubkey_prefix"],
            is_new,
        )

    _LOGGER.debug(
        "MeshCore Telemetry listening for %s from MeshCore entry %s",
        EVENT_MESSAGE,
        entry.data[CONF_MESHCORE_ENTRY_ID],
    )

    entry.async_on_unload(hass.bus.async_listen(EVENT_MESSAGE, process_message))
    @callback
    def cleanup_coordinator():
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)

    entry.async_on_unload(cleanup_coordinator)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
