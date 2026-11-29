import logging

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfElectricPotential
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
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
        _LOGGER.debug("Creating telemetry sensors for MeshCore device %s", prefix)
        async_add_entities([
            VoltageSensor(coordinator, prefix),
            BatterySensor(coordinator, prefix),
            PhoneBatterySensor(coordinator, prefix),
            ForwardStatusSensor(coordinator, prefix),
            LastSeenSensor(coordinator, prefix),
        ])

    for prefix in coordinator.devices:
        add_device(prefix)
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, add_device))


class MeshCoreSensor(SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, prefix, suffix, name):
        self.coordinator = coordinator
        self.prefix = prefix
        self._attr_unique_id = f"{prefix}_{suffix}"
        self._attr_name = name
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

    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATE_DEVICE, self._handle_update))

    @callback
    def _handle_update(self, prefix):
        if prefix == self.prefix:
            self.async_write_ha_state()


class VoltageSensor(MeshCoreSensor):
    _attr_icon = "mdi:battery"
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_device_class = SensorDeviceClass.VOLTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, prefix):
        super().__init__(coordinator, prefix, "battery_voltage", "Battery voltage")

    @property
    def native_value(self):
        return self.record.get("battery_voltage")


class BatterySensor(MeshCoreSensor):
    _attr_icon = "mdi:battery"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, prefix):
        super().__init__(coordinator, prefix, "battery_percentage", "Battery")

    @property
    def native_value(self):
        return estimate_liion_percentage(self.record.get("battery_voltage"))


class PhoneBatterySensor(MeshCoreSensor):
    _attr_icon = "mdi:cellphone"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, prefix):
        super().__init__(coordinator, prefix, "phone_battery", "Phone battery")

    @property
    def native_value(self):
        return self.record.get("phone_battery")


class ForwardStatusSensor(MeshCoreSensor):
    _attr_icon = "mdi:swap-horizontal"

    def __init__(self, coordinator, prefix):
        super().__init__(coordinator, prefix, "forward_status", "Forward status")

    @property
    def native_value(self):
        return self.record.get("forward_status")


class LastSeenSensor(MeshCoreSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator, prefix):
        super().__init__(coordinator, prefix, "last_seen", "Last seen")

    @property
    def native_value(self):
        value = self.record.get("last_seen")
        return datetime.fromisoformat(value) if value else None
