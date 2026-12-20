from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .const import DOMAIN, ENTRY_TYPE, ENTRY_TYPE_FLOOD
from .entity import FloodAreaEntity, RiverStationEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    if entry.data.get(ENTRY_TYPE) == ENTRY_TYPE_FLOOD:
        async_add_entities(
            FloodWarningActiveSensor(coordinator, area["id"])
            for area in coordinator.areas
        )
    else:
        async_add_entities(
            StationStatusSensor(coordinator, station_id)
            for station_id in entry.data.get("stations", [])
        )


class StationStatusSensor(RiverStationEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator, station_id: int) -> None:
        super().__init__(
            coordinator,
            station_id,
            "station_status",
            "Station Status",
        )

    @property
    def is_on(self):
        return self.station.get("statusEN") == "Online"


class FloodWarningActiveSensor(FloodAreaEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.SAFETY

    def __init__(self, coordinator, area_id: str) -> None:
        super().__init__(
            coordinator,
            area_id,
            "flood_warning_active",
            "Flood Warning Active",
        )

    @property
    def is_on(self):
        return bool(self.warnings)
