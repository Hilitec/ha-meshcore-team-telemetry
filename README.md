# MeshCore Team Telemetry for Home Assistant

A Home Assistant custom integration that listens to `meshcore_message` events from the official MeshCore integration and dynamically creates entities for contacts sending MeshCore Team Edition `#TEL:` messages.

[![Open your Home Assistant instance and open a repository inside HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=hilitec&repository=ha-meshcore-team-telemetry&category=integration)

**Current release:** `1.0.4`  
**Integration domain:** `meshcore_telemetry`

## Features

For each discovered contact, the integration can create:

- Battery voltage (V)
- Estimated battery level (%)
- Phone battery level (%), when present in the payload
- Forward status
- Last-seen timestamp
- GPS device tracker (latitude/longitude)

Entities are grouped under one Home Assistant device. The stable device identifier is the sender's lowercase public-key prefix, not the contact display name. Data is persisted in Home Assistant storage and restored after restart.

<img width="839" height="466" alt="image" src="https://github.com/user-attachments/assets/d0e9d756-270f-403d-b3f5-21a2fcfc2fb0" />

<img width="304" height="305" alt="image" src="https://github.com/user-attachments/assets/8198d2e4-f367-45eb-958e-5b6556f1c79a" />

## Requirements

- Home Assistant
- The official MeshCore Home Assistant integration, installed and configured first
- A MeshCore Team Edition sender transmitting valid `#TEL:` channel messages (Firmware: https://github.com/tmacinc/MeshCore-TEAM)

For multiple MeshCore companion receivers, add one instance of this integration per companion.

## Installation via HACS

### Option 1 — Custom repository

Until this integration is available in the official HACS catalog, follow these steps:

1. Open **HACS** in Home Assistant.
2. Open the three-dot menu in the top-right corner.
3. Select **Custom repositories**.
4. Add the following repository URL:

   `https://github.com/hilitec/ha-meshcore-team-telemetry`

5. Select **Integration** as the category.
6. Click **Add**.
7. Search for **MeshCore Team Telemetry** in HACS.
8. Open the integration and click **Download**.
9. Restart Home Assistant.

### Option 2 — Official HACS catalog (not available yet)

Once the integration is included in the official HACS catalog:

1. Open **HACS → Integrations**.
2. Search for **MeshCore Team Telemetry**.
3. Open the integration and click **Download**.
4. Restart Home Assistant.

### Configure the integration

After installation:

1. Go to **Settings → Devices & services**.
2. Click **Add integration**.
3. Search for **MeshCore Team Telemetry**.
4. Select the MeshCore companion to monitor.
5. Optionally configure a channel index. Leave it empty to listen on all channels.

## Manual installation

1. Copy `custom_components/meshcore_telemetry` into your Home Assistant configuration directory (`config/custom_components/meshcore_telemetry`).
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**.
4. Search for **MeshCore Team Telemetry**.
5. Select the existing MeshCore companion and optionally set a channel index.

## Payload format

The Team Edition payload is 11 bytes after Base64 decoding:

| Byte(s) | Meaning |
|---|---|
| 0–3 | Signed Int32BE latitude × 10,000,000 |
| 4–7 | Signed Int32BE longitude × 10,000,000 |
| 8 | Battery code; mV = `((byte - 2) × 6) + 2750` |
| 9 | Phone battery percentage; `255` means unavailable |
| 10 | Forward status |

## Battery percentage caveat

The protocol provides battery voltage, not a fuel-gauge percentage. The percentage entity is an estimate based on a generic single-cell Li-ion voltage curve. It is affected by load, temperature, aging and the cell's actual discharge curve. Treat voltage as the raw measurement.

## Filtering and validation

Only incoming channel messages with a valid contact `pubkey_prefix` and an 11-byte `#TEL:` payload are accepted. Outgoing messages, direct messages, malformed Base64 and invalid coordinates are ignored.

## Support and issue reporting

Please open a GitHub issue and include your Home Assistant version, the integration version, relevant log excerpts and reproduction steps. Remove public keys, precise GPS coordinates and other private information before posting logs.

- Issues: https://github.com/hilitec/ha-meshcore-team-telemetry/issues
- Source: https://github.com/hilitec/ha-meshcore-team-telemetry

## License

This project is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License v3.0 or later**.

This program is distributed in the hope that it will be useful, but **WITHOUT ANY WARRANTY**, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

See the [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html) for details.

## Project information

| | |
| --- | --- |
| **Project** | MeshCore Team Telemetry |
| **Version** | 1.0.4 |
| **Release date** | 2026-11-29 |
| **Copyright** | © 2026 Hilitec |
| **Author** | Andre Liechti |
| **License** | GNU GPL v3.0 or later |
| **SPDX identifier** | `GPL-3.0-or-later` |
| **Repository** | [hilitec/ha-meshcore-team-telemetry](https://github.com/hilitec/ha-meshcore-team-telemetry) |

---

*Developed by Hilitec.*
