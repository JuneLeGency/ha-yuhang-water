"""User-owned portal authorization; no password or payment access."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WaterApi
from .const import CONF_HH, CONF_LINK, CONF_TOKEN, DOMAIN, NAME
from .models import AuthError, WaterError, parse_link

LINK_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_LINK): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        )
    }
)


class WaterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        return await self._authorize("user", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._authorize("reauth_confirm", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self._authorize("reconfigure", user_input)

    async def _authorize(self, step, user_input):
        errors = {}
        if user_input is not None:
            try:
                token = parse_link(user_input[CONF_LINK])
                api = WaterApi(async_get_clientsession(self.hass), token)
                accounts = await api.accounts()
                if not accounts:
                    return self.async_abort(reason="no_accounts")
                existing = (
                    self._get_reauth_entry()
                    if self.source == "reauth"
                    else self._get_reconfigure_entry()
                    if self.source == "reconfigure"
                    else None
                )
                if existing:
                    account = existing.data[CONF_HH]
                    if account not in {b[CONF_HH] for b in accounts}:
                        return self.async_abort(reason="wrong_account")
                    await api.fetch(account)
                    return self.async_update_reload_and_abort(
                        existing, data_updates={CONF_TOKEN: token}
                    )
                self._token = token
                self._accounts = accounts
                if len(accounts) == 1:
                    return await self.async_step_account({CONF_HH: accounts[0][CONF_HH]})
                return await self.async_step_account()
            except ValueError:
                errors[CONF_LINK] = "invalid_link"
            except AuthError:
                errors["base"] = "invalid_auth"
            except WaterError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id=step, data_schema=LINK_SCHEMA, errors=errors)

    async def async_step_account(self, user_input=None):
        choices = {b[CONF_HH]: f"水表 · {b[CONF_HH][-4:]}" for b in self._accounts}
        errors = {}
        if user_input is not None:
            account = user_input[CONF_HH]
            if account not in choices:
                return self.async_abort(reason="wrong_account")
            await self.async_set_unique_id(f"yuhang_{account}")
            self._abort_if_unique_id_configured()
            try:
                await WaterApi(async_get_clientsession(self.hass), self._token).fetch(account)
            except AuthError:
                return self.async_abort(reason="invalid_auth")
            except WaterError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"{NAME} · {account[-4:]}",
                    data={CONF_TOKEN: self._token, CONF_HH: account},
                )
        return self.async_show_form(
            step_id="account",
            data_schema=vol.Schema({vol.Required(CONF_HH): vol.In(choices)}),
            errors=errors,
        )
