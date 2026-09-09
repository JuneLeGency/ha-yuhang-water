"""Common water meter identity without personal address attributes."""

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME


class WaterEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self._attr_unique_id = f"yuhang_{coordinator.account}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.account)},
            name=f"{NAME} · {coordinator.account[-4:]}",
            manufacturer="杭州余杭水务控股集团有限公司",
            model="网上营业厅水表",
        )
