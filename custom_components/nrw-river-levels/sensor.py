from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, ENTRY_TYPE, ENTRY_TYPE_FLOOD, FLOOD_SEVERITIES
from .entity import FloodAreaEntity, RiverStationEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback
):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities: list[SensorEntity] = []

    if entry.data.get(ENTRY_TYPE) == ENTRY_TYPE_FLOOD:
        for area in coordinator.areas:
            entities.append(FloodSeveritySensor(coordinator, area["id"]))
            entities.append(FloodWarningCountSensor(coordinator, area["id"]))
    else:
        for station_id in entry.data.get("stations", []):
            entities.append(RiverLevelSensor(coordinator, station_id))
            entities.append(
                RiverLevelLastUpdatedSensor(coordinator, station_id)
            )
            entities.append(RiverLevelStatusSensor(coordinator, station_id))

    async_add_entities(entities)


class RiverLevelSensor(RiverStationEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.METERS

    def __init__(self, coordinator, station_id: int) -> None:
        super().__init__(coordinator, station_id, "river_level", "River Level")

    @property
    def icon(self) -> str:
        return _trend_icon(self.river_level)

    @property
    def native_value(self):
        value = (self.river_level or {}).get("latestValue")
        return float(value) if value is not None else None


class RiverLevelLastUpdatedSensor(RiverStationEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, station_id: int) -> None:
        super().__init__(
            coordinator,
            station_id,
            "river_level_last_updated",
            "River Level Last Updated",
        )

    @property
    def native_value(self):
        time_str = (self.river_level or {}).get("latestTime")
        if not time_str:
            return None
        try:
            return datetime.fromisoformat(time_str.replace("Z", "+00:00"))
        except ValueError:
            return None


class RiverLevelStatusSensor(RiverStationEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, coordinator, station_id: int) -> None:
        super().__init__(
            coordinator,
            station_id,
            "river_level_status",
            "River Level Status",
        )

    @property
    def icon(self) -> str:
        return _trend_icon(self.river_level)

    @property
    def native_value(self):
        return (self.river_level or {}).get("parameterStatusEN")


class FloodSeveritySensor(FloodAreaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["none", *reversed(FLOOD_SEVERITIES.values())]
    _attr_icon = "mdi:home-flood"

    def __init__(self, coordinator, area_id: str) -> None:
        super().__init__(
            coordinator,
            area_id,
            "flood_severity",
            "Flood Severity",
        )

    @property
    def native_value(self):
        return self.warnings[0]["severity"] if self.warnings else "none"

    @property
    def extra_state_attributes(self):
        return {
            "warnings": [
                {
                    **warning,
                    "raised": _isoformat(warning["raised"]),
                    "updated": _isoformat(warning["updated"]),
                }
                for warning in self.warnings
            ]
        }


class FloodWarningCountSensor(FloodAreaEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:alert"

    def __init__(self, coordinator, area_id: str) -> None:
        super().__init__(
            coordinator,
            area_id,
            "flood_warning_count",
            "Active Flood Warnings",
        )

    @property
    def native_value(self):
        return len(self.warnings)


def _trend_icon(river_level) -> str:
    status = (river_level or {}).get("parameterStatusEN")
    if status == "Level Rising":
        return "mdi:waves-arrow-up"
    if status == "Level Falling":
        return "mdi:wave-arrow-down"
    return "mdi:waves"


def _isoformat(value):
    return value.isoformat() if value else None
