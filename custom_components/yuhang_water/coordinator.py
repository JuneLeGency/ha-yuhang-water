"""One low-frequency coordinator for all water sensors."""

import logging
from datetime import timedelta

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import WaterApi
from .const import CONF_HH, CONF_TOKEN, NAME, UPDATE_HOURS
from .models import AuthError, WaterError


class WaterCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=NAME,
            config_entry=entry,
            update_interval=timedelta(hours=UPDATE_HOURS),
        )
        self.api = WaterApi(async_get_clientsession(hass), entry.data[CONF_TOKEN])
        self.account = entry.data[CONF_HH]

    async def _async_update_data(self):
        try:
            result = await self.api.fetch(self.account)
        except AuthError:
            raise ConfigEntryAuthFailed("请重新打开余杭水务公众号并更新授权链接") from None
        except WaterError as err:
            raise UpdateFailed(str(err)) from None
        result["last_success"] = dt_util.utcnow()
        return result
