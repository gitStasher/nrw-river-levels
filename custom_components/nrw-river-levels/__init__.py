from homeassistant.core import HomeAssistant
import homeassistant.helpers.device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.config_entries import ConfigEntry
from .const import DOMAIN, ENTRY_TYPE, ENTRY_TYPE_FLOOD
from homeassistant.const import Platform
from .coordinator import (
    RiverLevelsCoordinator,
    FloodWarningsCoordinator,
)
import logging

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
        Platform.SENSOR,
        Platform.BINARY_SENSOR,
        Platform.DEVICE_TRACKER
]

FLOOD_PLATFORMS = [
        Platform.SENSOR,
        Platform.BINARY_SENSOR,
]


def is_flood_entry(entry: ConfigEntry) -> bool:
    return entry.data.get(ENTRY_TYPE) == ENTRY_TYPE_FLOOD


def platforms_for(entry: ConfigEntry) -> list[Platform]:
    return FLOOD_PLATFORMS if is_flood_entry(entry) else PLATFORMS


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:

    _LOGGER.info(
        "Setting up Natural Resources Wales integration for entry: %s.",
        entry.entry_id
    )
    if is_flood_entry(entry):
        coordinator = FloodWarningsCoordinator(hass, entry)
    else:
        coordinator = RiverLevelsCoordinator(hass, entry)

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"coordinator": coordinator}

    await hass.config_entries.async_forward_entry_setups(
        entry,
        platforms_for(entry)
    )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:

    unload_ok = await hass.config_entries.async_unload_platforms(
        entry,
        platforms_for(entry)
    )
    hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def async_migrate_entry(
    hass: HomeAssistant, config_entry: ConfigEntry
) -> bool:
    if config_entry.version == 1:
        data = {
            "api_key": config_entry.data["apiKey"],
            "stations": [config_entry.data["stationId"]],
        }
        title = f"River Levels ({data['api_key'][-5:]})"
        hass.config_entries.async_update_entry(
            config_entry,
            data=data,
            version=2,
            title=title
        )

        return True

    if config_entry.version == 2 and config_entry.minor_version == 1:
        """This is to fix a regression where config entries would not save"""

        dev_registry = dr.async_get(hass)
        devices = dr.async_entries_for_config_entry(
            dev_registry,
            config_entry.entry_id
        )

        current_stations = set(config_entry.data.get("stations", []))
        found_stations = set()

        for device in devices:
            for ident in device.identifiers:
                if len(ident) >= 2 and ident[0] == DOMAIN and isinstance(
                    ident[1], int
                ):
                    found_stations.add(ident[1])

        new_stations = sorted(current_stations | found_stations)

        hass.config_entries.async_update_entry(
            config_entry,
            data={**config_entry.data, "stations": new_stations},
            version=2,
            minor_version=2,
        )
        return True


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    entry: ConfigEntry,
    device_entry: DeviceEntry
) -> bool:
    """Allows user to delete device"""
    identifier = next(
        (ident[1] for ident in device_entry.identifiers
         if len(ident) == 2 and ident[0] == DOMAIN),
        None
    )

    if is_flood_entry(entry):
        areas = entry.data.get("areas", [])
        remaining = [a for a in areas if a["id"] != identifier]
        if len(remaining) == len(areas) or not remaining:
            return False
        new_data = {**entry.data, "areas": remaining}
    else:
        stations = entry.data.get("stations", [])
        remaining = [s for s in stations if s != identifier]
        if len(remaining) == len(stations) or not remaining:
            return False
        new_data = {**entry.data, "stations": remaining}

    hass.config_entries.async_update_entry(entry, data=new_data)
    await hass.config_entries.async_reload(entry.entry_id)
    return True
