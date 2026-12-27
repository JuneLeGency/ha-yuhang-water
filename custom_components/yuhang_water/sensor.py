"""Meter snapshots and billing periods are deliberately distinct."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfVolume

from .entity import WaterEntity

SENSORS = (
    SensorEntityDescription(
        key="balance",
        name="预存余额",
        native_unit_of_measurement="CNY",
        device_class=SensorDeviceClass.MONETARY,
    ),
    SensorEntityDescription(
        key="amount_due",
        name="当前欠费",
        native_unit_of_measurement="CNY",
        device_class=SensorDeviceClass.MONETARY,
    ),
    SensorEntityDescription(key="unpaid_count", name="欠费笔数", icon="mdi:receipt-text"),
    SensorEntityDescription(
        key="year_usage",
        name="本年阶梯用水量",
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        icon="mdi:water",
    ),
    SensorEntityDescription(
        key="meter_reading",
        name="累计表读数",
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    SensorEntityDescription(
        key="bill_usage",
        name="最近一期用水量",
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        icon="mdi:water",
    ),
    SensorEntityDescription(
        key="bill_amount",
        name="最近一期账单金额",
        native_unit_of_measurement="CNY",
        device_class=SensorDeviceClass.MONETARY,
    ),
    SensorEntityDescription(key="bill_period", name="最近账单月份", icon="mdi:calendar-month"),
    SensorEntityDescription(
        key="reading_date", name="最近抄表日期", device_class=SensorDeviceClass.DATE
    ),
    SensorEntityDescription(
        key="last_success",
        name="最近查询成功时间",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(WaterSensor(entry.runtime_data, desc) for desc in SENSORS)


class WaterSensor(WaterEntity, SensorEntity):
    def __init__(self, coordinator, description):
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.key)

    @property
    def extra_state_attributes(self):
        if self.entity_description.key == "bill_period":
            return {"bill_history_count": len(self.coordinator.data.get("bill_history", []))}
        if self.entity_description.key in {"meter_reading", "bill_usage", "bill_amount"}:
            data = self.coordinator.data
            return {
                k: data[k].isoformat() if hasattr(data[k], "isoformat") else data[k]
                for k in ("bill_period", "reading_date", "previous_reading_date")
            }
        return None
