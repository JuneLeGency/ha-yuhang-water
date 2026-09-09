"""Run inside the installed HA Python environment; all API responses are mocked."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch


async def main():
    from homeassistant.data_entry_flow import AbortFlow

    from custom_components.yuhang_water.config_flow import WaterConfigFlow
    from custom_components.yuhang_water.models import AuthError

    module = "custom_components.yuhang_water.config_flow"
    link = "https://weixinbeginning.hzyhwater.com/app/home?companyid=yuhang&token=synthetic-token"
    account = {"account": "11112222", "bussystem": ""}
    with patch(module + ".async_get_clientsession"), patch(module + ".WaterApi") as api_class:
        api = api_class.return_value
        api.accounts = AsyncMock(return_value=[account])
        api.fetch = AsyncMock(return_value={})

        def flow(source):
            f = WaterConfigFlow()
            f.hass = MagicMock()
            f.context = {"source": source}
            f.async_set_unique_id = AsyncMock()
            f._abort_if_unique_id_configured = MagicMock()
            f.async_create_entry = MagicMock(return_value={"type": "create_entry"})
            return f

        f = flow("user")
        result = await f.async_step_user({"authorization_link": link})
        assert result["type"] == "create_entry"
        f.async_create_entry.assert_called_once()
        assert set(f.async_create_entry.call_args.kwargs["data"]) == {"access_token", "account"}
        duplicate = flow("user")
        duplicate._abort_if_unique_id_configured.side_effect = AbortFlow("already_configured")
        try:
            await duplicate.async_step_user({"authorization_link": link})
        except AbortFlow:
            pass
        else:
            raise AssertionError("Duplicate not rejected")
        duplicate.async_create_entry.assert_not_called()
        for source in ["reauth", "reconfigure"]:
            f = flow(source)
            entry = SimpleNamespace(data={"account": "11112222", "access_token": "old"})
            setattr(
                f,
                "_get_" + ("reauth" if source == "reauth" else "reconfigure") + "_entry",
                MagicMock(return_value=entry),
            )
            f.async_update_reload_and_abort = MagicMock(return_value={"type": "abort"})
            await f._authorize(
                "reauth_confirm" if source == "reauth" else source, {"authorization_link": link}
            )
            f.async_update_reload_and_abort.assert_called_once_with(
                entry, data_updates={"access_token": "synthetic-token"}
            )
            f.async_create_entry.assert_not_called()
        f = flow("reauth")
        f._get_reauth_entry = MagicMock(return_value=SimpleNamespace(data={"account": "other"}))
        result = await f.async_step_reauth_confirm({"authorization_link": link})
        assert result["reason"] == "wrong_account"
        f.async_create_entry.assert_not_called()
        api.accounts.side_effect = AuthError("Authorization expired")
        result = await flow("user").async_step_user({"authorization_link": link})
        assert result["errors"]["base"] == "invalid_auth"
    print(
        "6 HA runtime flow checks passed: creation, duplicate, reauth, reconfigure, account mismatch, expired credential"
    )


if __name__ == "__main__":
    asyncio.run(main())
