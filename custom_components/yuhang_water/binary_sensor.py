"""Payment state read from the bill; no payment actions."""

from homeassistant.components.binary_sensor import BinarySensorEntity

from .entity import WaterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BillPaidSensor(entry.runtime_data, "bill_paid")])


class BillPaidSensor(WaterEntity, BinarySensorEntity):
    _attr_name = "最近一期已缴清"
    _attr_icon = "mdi:receipt-text-check"

    @property
    def is_on(self):
        return self.coordinator.data.get("bill_paid")
