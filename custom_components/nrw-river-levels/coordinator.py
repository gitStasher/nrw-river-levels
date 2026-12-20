from .const import (
    DOMAIN,
    UPDATE_INTERVAL,
    API_BASE_URL,
    API_STATIONDATA_EP,
    API_FLOODWARNINGS_EP,
    DEVICE_MANUFACTURER,
    DEVICE_MODEL,
    FLOOD_DEVICE_MODEL,
    FLOOD_EVENT,
    FLOOD_SEVERITIES,
    FLOOD_SECONDS_PER_AREA,
)
from homeassistant.core import HomeAssistant
from typing import Any
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed
)
from homeassistant.exceptions import ConfigEntryAuthFailed
from datetime import datetime, timedelta, timezone
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import logging

_LOGGER = logging.getLogger(__name__)


class RiverLevelsCoordinator(DataUpdateCoordinator):

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=UPDATE_INTERVAL),
        )

        self.entry = entry
        self.api_key = entry.data.get("api_key")

    def station(self, station_id: int) -> dict[str, Any] | None:
        return self.data["stations"].get(station_id)

    def station_name(self, station_id: int) -> str:
        return (self.station(station_id) or {}).get(
            "titleEn", f"Station {station_id}"
        )

    def device_info(self, station_id: int) -> dict:
        return {
            "identifiers": {(DOMAIN, station_id)},
            "name": self.station_name(station_id),
            "manufacturer": DEVICE_MANUFACTURER,
            "model": DEVICE_MODEL,
        }

    async def _async_update_data(self) -> dict[str, Any]:
        data = await fetch_json(
            async_get_clientsession(self.hass),
            f"{API_BASE_URL}{API_STATIONDATA_EP}",
            self.api_key,
        )
        selected_ids = {int(s) for s in self.entry.data.get("stations", [])}
        filtered = [s for s in data if int(s["stationId"]) in selected_ids]
        return {"stations": {s["stationId"]: s for s in filtered}}


async def fetch_json(session, url: str, api_key: str) -> Any:
    try:
        response = await session.get(
            url,
            headers={"Ocp-Apim-Subscription-Key": api_key}
        )
        if response.status == 401:
            raise ConfigEntryAuthFailed("API key expired or invalid")
        if response.status in (403, 429):
            body = await response.json(content_type=None) or {}
            message = body.get("message", "")
            if response.status == 429 or "Out of call volume quota" in message:
                raise UpdateFailed(f"API rate limit exceeded: {message}")
        if response.status != 200:
            raise UpdateFailed(
                f"API request failed with status {response.status}"
            )
        return await response.json(content_type=None)
    except (ConfigEntryAuthFailed, UpdateFailed):
        raise
    except Exception as err:
        raise UpdateFailed(f"Request failed: {err}") from err


def flood_warnings_url(latitude: float, longitude: float, radius: int) -> str:
    return API_BASE_URL + API_FLOODWARNINGS_EP.format(
        distance=int(radius),
        lat=round(latitude, 5),
        lon=round(longitude, 5),
    )


def _from_epoch_ms(value):
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000, tz=timezone.utc)


class FloodWarningsCoordinator(DataUpdateCoordinator):

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.api_key = entry.data.get("api_key")
        self.areas = entry.data.get("areas", [])
        self._known: dict[tuple[str, str], int] | None = None

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_flood",
            update_interval=timedelta(
                seconds=FLOOD_SECONDS_PER_AREA * max(len(self.areas), 1)
            ),
        )

    def area_name(self, area_id: str) -> str:
        return next(a["name"] for a in self.areas if a["id"] == area_id)

    def device_info(self, area_id: str) -> dict:
        return {
            "identifiers": {(DOMAIN, area_id)},
            "name": f"{self.area_name(area_id)} Flood Warnings",
            "manufacturer": DEVICE_MANUFACTURER,
            "model": FLOOD_DEVICE_MODEL,
        }

    async def _async_update_data(self) -> dict[str, list[dict[str, Any]]]:
        session = async_get_clientsession(self.hass)
        data = {}

        for area in self.areas:
            url = flood_warnings_url(
                area["latitude"],
                area["longitude"],
                area["radius"],
            )
            body = await fetch_json(session, url, self.api_key)
            data[area["id"]] = _parse_warnings(body)

        self._fire_events(data)
        return data

    def _fire_events(self, data: dict[str, list[dict[str, Any]]]) -> None:
        current = {
            (area_id, w["code"]): w["severity_value"]
            for area_id, warnings in data.items()
            for w in warnings
        }

        if self._known is not None:
            names = {area["id"]: area["name"] for area in self.areas}
            for (area_id, code), severity in current.items():
                previous = self._known.get((area_id, code))
                if previous is not None and severity >= previous:
                    continue
                warning = next(w for w in data[area_id] if w["code"] == code)
                self.hass.bus.async_fire(FLOOD_EVENT, {
                    "area": names[area_id],
                    "code": code,
                    "description": warning["area"],
                    "severity": warning["severity"],
                    "message": warning["message"],
                })

        self._known = current


def _parse_warnings(body) -> list[dict[str, Any]]:
    warnings = []
    for feature in (body or {}).get("features") or []:
        props = feature.get("properties") or {}
        severity = props.get("SEVERITYVALUE")
        if severity not in FLOOD_SEVERITIES:
            continue
        warnings.append({
            "code": props.get("FWACODE"),
            "area": props.get("DESCRIPTION"),
            "region": props.get("AREA"),
            "severity": FLOOD_SEVERITIES[severity],
            "severity_value": severity,
            "tidal": props.get("TIDAL") in (True, "True", "true"),
            "raised": _from_epoch_ms(props.get("TIMERAISED")),
            "updated": _from_epoch_ms(props.get("RIM_CHANGED")),
            "message": props.get("RIM_ENGLISH") or None,
        })

    warnings.sort(key=lambda w: w["severity_value"])
    return warnings
