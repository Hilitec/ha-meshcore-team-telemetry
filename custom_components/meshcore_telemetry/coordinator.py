import base64
import binascii
import logging
import re
import struct
from datetime import datetime, timezone

from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORE_VERSION

_LOGGER = logging.getLogger(__name__)
_PREFIX_RE = re.compile(r"^[0-9a-fA-F]{6,64}$")


def decode_telemetry(message):
    """Decode the MeshCore Team Edition 11-byte #TEL payload."""
    if not isinstance(message, str) or not message.startswith("#TEL:"):
        raise ValueError("Missing #TEL: prefix")
    try:
        raw = base64.b64decode(message[5:].strip(), validate=True)
    except (binascii.Error, ValueError) as err:
        raise ValueError("Invalid Base64 payload") from err
    if len(raw) != 11:
        raise ValueError(f"Expected 11 bytes, got {len(raw)}")

    lat_raw, lon_raw = struct.unpack_from(">ii", raw, 0)
    latitude = lat_raw / 10_000_000
    longitude = lon_raw / 10_000_000
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("Invalid GPS coordinates")

    voltage = ((raw[8] - 2) * 6 + 2750) / 1000
    if not 0 <= voltage <= 6:
        raise ValueError("Invalid battery voltage")
    phone_battery = None if raw[9] == 255 or raw[9] > 100 else raw[9]

    return {
        "latitude": latitude,
        "longitude": longitude,
        "battery_voltage": round(voltage, 3),
        "phone_battery": phone_battery,
        "forward_status": raw[10],
    }


def estimate_liion_percentage(voltage):
    """Approximate percentage for a generic single-cell Li-ion battery."""
    if voltage is None:
        return None
    curve = (
        (3.30, 0), (3.50, 5), (3.60, 10), (3.65, 15),
        (3.70, 20), (3.75, 30), (3.80, 40), (3.85, 50),
        (3.90, 60), (4.00, 80), (4.10, 90), (4.20, 100),
    )
    if voltage <= curve[0][0]:
        return 0
    if voltage >= curve[-1][0]:
        return 100
    for (v0, p0), (v1, p1) in zip(curve, curve[1:]):
        if v0 <= voltage <= v1:
            return round(p0 + (voltage - v0) * (p1 - p0) / (v1 - v0))
    return None


class TelemetryCoordinator:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.store = Store(hass, STORE_VERSION, f"{DOMAIN}_{entry.entry_id}")
        self.devices = {}

    async def async_load(self):
        stored = await self.store.async_load()
        if isinstance(stored, dict):
            self.devices = stored.get("devices", {})
        _LOGGER.debug("Restored %d MeshCore telemetry devices", len(self.devices))

    def decode_event(self, event_data):
        prefix = event_data.get("pubkey_prefix")
        if not isinstance(prefix, str) or not _PREFIX_RE.fullmatch(prefix):
            _LOGGER.warning("Ignoring #TEL without valid contact public-key prefix")
            return None, False
        prefix = prefix.lower()
        try:
            decoded = decode_telemetry(event_data.get("message", ""))
        except ValueError as err:
            _LOGGER.warning("Invalid #TEL payload from %s: %s", prefix, err)
            return None, False

        old = self.devices.get(prefix, {})
        name = event_data.get("sender_name")
        if not isinstance(name, str) or not name.strip():
            name = old.get("name") or f"MeshCore {prefix[:6]}"
        record = {
            **old,
            **decoded,
            "pubkey_prefix": prefix,
            "name": name.strip(),
            "channel_idx": event_data.get("channel_idx"),
            "last_seen": datetime.now(timezone.utc).isoformat(),
        }
        self.devices[prefix] = record
        self.store.async_delay_save(lambda: {"devices": self.devices}, 2)
        _LOGGER.debug("Decoded telemetry from %s (%s)", prefix, "new device" if not old else "known device")
        return record, not bool(old)

    def get_device(self, prefix):
        return self.devices[prefix]
