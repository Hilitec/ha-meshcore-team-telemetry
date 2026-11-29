import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_CHANNEL_IDX, CONF_MESHCORE_ENTRY_ID, DOMAIN


class MeshCoreTelemetryConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        meshcore_entries = self.hass.config_entries.async_entries("meshcore")
        if not meshcore_entries:
            return self.async_abort(reason="meshcore_not_configured")

        if user_input is not None:
            companion_id = user_input[CONF_MESHCORE_ENTRY_ID]
            channel_text = user_input.get(CONF_CHANNEL_IDX, "").strip()
            if channel_text and (not channel_text.isdigit() or not 0 <= int(channel_text) <= 255):
                return self.async_show_form(
                    step_id="user",
                    data_schema=self._schema(meshcore_entries, user_input),
                    errors={"base": "invalid_channel"},
                )
            await self.async_set_unique_id(companion_id)
            self._abort_if_unique_id_configured()
            title = next((e.title for e in meshcore_entries if e.entry_id == companion_id), "MeshCore")
            return self.async_create_entry(
                title=f"MeshCore telemetry ({title})",
                data={
                    CONF_MESHCORE_ENTRY_ID: companion_id,
                    CONF_CHANNEL_IDX: int(channel_text) if channel_text else None,
                },
            )
        return self.async_show_form(step_id="user", data_schema=self._schema(meshcore_entries))

    def _schema(self, entries, user_input=None):
        options = [selector.SelectOptionDict(value=e.entry_id, label=e.title) for e in entries]
        return vol.Schema({
            vol.Required(CONF_MESHCORE_ENTRY_ID): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.DROPDOWN)
            ),
            vol.Optional(CONF_CHANNEL_IDX, default=(user_input or {}).get(CONF_CHANNEL_IDX, "")): selector.TextSelector(),
        })

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MeshCoreTelemetryOptionsFlow()


class MeshCoreTelemetryOptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            value = user_input.get(CONF_CHANNEL_IDX, "").strip()
            if value and (not value.isdigit() or not 0 <= int(value) <= 255):
                return self.async_show_form(step_id="init", data_schema=self._schema(value), errors={"base": "invalid_channel"})
            return self.async_create_entry(title="", data={CONF_CHANNEL_IDX: int(value) if value else None})
        current = self.config_entry.options.get(CONF_CHANNEL_IDX, self.config_entry.data.get(CONF_CHANNEL_IDX))
        return self.async_show_form(step_id="init", data_schema=self._schema("" if current is None else str(current)))

    @staticmethod
    def _schema(default):
        return vol.Schema({
            vol.Optional(CONF_CHANNEL_IDX, default=default): selector.TextSelector()
        })
