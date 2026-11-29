# Changelog

## 1.0.4

- Registers the MeshCore event handler directly as a Home Assistant event-bus callback, so decoding, storage updates and dispatcher notifications execute on the event loop.
- Marks dispatcher listeners that create entities and update entity state with `@callback`, preventing Home Assistant from running them in worker threads.
- Corrects the manifest version to 1.0.4.

## 1.0.3

- Marshals incoming MeshCore events onto the Home Assistant event loop before decoding, writing storage, and dispatching entity updates.
- Adds DEBUG logs for event listener setup, restored devices, accepted telemetry, and entity creation. Raw telemetry payloads and GPS coordinates are not logged.

## 1.0.2

- Fixes the options flow for Home Assistant 2025.12 and newer by using the inherited `config_entry` property.
- Uses `OptionsFlowWithReload` so changing the channel option reloads the integration.
- Replaces the coordinator cleanup lambda with a named unload callback.
- Rebuilds the package without Python bytecode cache files.
