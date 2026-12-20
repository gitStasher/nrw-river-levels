from typing import Any

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, RIVER_LEVEL
from .coordinator import FloodWarningsCoordinator, RiverLevelsCoordinator


class RiverStationEntity(CoordinatorEntity[RiverLevelsCoordinator]):

    def __init__(
        self,
        coordinator: RiverLevelsCoordinator,
        station_id: int,
        key: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        self.station_id = station_id
        self._attr_unique_id = f"{DOMAIN}_{station_id}_{key}"
        self._attr_name = f"{coordinator.station_name(station_id)} {name}"
        self._attr_device_info = coordinator.device_info(station_id)

    @property
    def available(self) -> bool:
        return (
            super().available
            and self.coordinator.station(self.station_id) is not None
        )

    @property
    def station(self) -> dict[str, Any]:
        return self.coordinator.station(self.station_id) or {}

    @property
    def river_level(self) -> dict[str, Any] | None:
        return next(
            (
                p for p in self.station.get("parameters") or []
                if p.get("paramNameEN") == RIVER_LEVEL
            ),
            None,
        )


class FloodAreaEntity(CoordinatorEntity[FloodWarningsCoordinator]):

    def __init__(
        self,
        coordinator: FloodWarningsCoordinator,
        area_id: str,
        key: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        self.area_id = area_id
        self._attr_unique_id = f"{DOMAIN}_{area_id}_{key}"
        self._attr_name = f"{coordinator.area_name(area_id)} {name}"
        self._attr_device_info = coordinator.device_info(area_id)

    @property
    def warnings(self) -> list[dict[str, Any]]:
        return self.coordinator.data.get(self.area_id, [])
