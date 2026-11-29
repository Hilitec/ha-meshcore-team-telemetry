# Contributing

Bug reports, documentation improvements and pull requests are welcome.

Before opening a pull request:

1. Keep the integration domain and directory name as `meshcore_telemetry`.
2. Preserve compatibility with existing entity/device identifiers unless a migration is explicitly implemented.
3. Do not log raw telemetry payloads, public keys or GPS coordinates.
4. Run the HACS validation and Home Assistant hassfest workflows.
5. Update `CHANGELOG.md` when changing user-visible behavior.

Use focused pull requests and include the Home Assistant version and steps used to test changes.
