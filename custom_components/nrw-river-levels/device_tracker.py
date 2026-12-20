from homeassistant.components.device_tracker import SourceType, TrackerEntity

from .const import DOMAIN
from .entity import RiverStationEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        StationDeviceTracker(coordinator, station_id)
        for station_id in entry.data.get("stations", [])
    )


class StationDeviceTracker(RiverStationEntity, TrackerEntity):
    _attr_source_type = SourceType.GPS

    def __init__(self, coordinator, station_id: int) -> None:
        super().__init__(
            coordinator,
            station_id,
            "device_tracker",
            "Station Location",
        )

    @property
    def latitude(self):
        return (self.station.get("coordinates") or {}).get("latitude")

    @property
    def longitude(self):
        return (self.station.get("coordinates") or {}).get("longitude")
