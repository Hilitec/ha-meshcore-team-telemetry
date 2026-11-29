import logging

from homeassistant.components.device_tracker import TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, SIGNAL_NEW_DEVICE, SIGNAL_UPDATE_DEVICE

from .coordinator import TelemetryCoordinator, estimate_liion_percentage

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    known = set()

    @callback
    def add_device(prefix):
        if prefix in known or prefix not in coordinator.devices:
            return
        known.add(prefix)
        _LOGGER.debug("Creating tracker for MeshCore device %s", prefix)
        async_add_entities([MeshCoreTracker(coordinator, prefix)])

    for prefix in coordinator.devices:
        add_device(prefix)
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, add_device))


class MeshCoreTracker(TrackerEntity):
    _attr_has_entity_name = True
    _attr_name = "Position"
    _attr_icon = "mdi:crosshairs-gps"

    def __init__(self, coordinator, prefix):
        self.coordinator = coordinator
        self.prefix = prefix
        self._attr_unique_id = f"{prefix}_position"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, prefix)},
            name=coordinator.get_device(prefix).get("name", f"MeshCore {prefix[:6]}"),
            manufacturer="MeshCore",
            model="Team Edition telemetry",
            serial_number=prefix,
        )

    @property
    def record(self):
        return self.coordinator.get_device(self.prefix)

    @property
    def latitude(self):
        return self.record.get("latitude")

    @property
    def longitude(self):
        return self.record.get("longitude")

    @property
    def location_accuracy(self):
        return 10

    @property
    def extra_state_attributes(self):
        return {
            "pubkey_prefix": self.prefix,
            "last_seen": self.record.get("last_seen"),
            "battery_voltage": self.record.get("battery_voltage"),
            "battery_percentage": estimate_liion_percentage(self.record.get("battery_voltage")),
            "channel_idx": self.record.get("channel_idx"),
            "forward_status": self.record.get("forward_status"),
        }

    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATE_DEVICE, self._handle_update))

    @callback
    def _handle_update(self, prefix):
        if prefix == self.prefix:
            self.async_write_ha_state()
