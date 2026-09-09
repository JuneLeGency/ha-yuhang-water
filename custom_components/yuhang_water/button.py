"""Manually refresh read-only water data."""

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from .entity import WaterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([RefreshButton(entry.runtime_data, "refresh")])


class RefreshButton(WaterEntity, ButtonEntity):
    _attr_name = "刷新水费数据"
    _attr_icon = "mdi:refresh"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    async def async_press(self):
        await self.coordinator.async_request_refresh()
