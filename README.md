# Natural Resources Wales

A Home Assistant integration for river levels and flood warnings from Natural Resources Wales (NRW).

## Requirements

- Home Assistant 2026.12.2 or later
- An API key from the [NRW API portal](https://api-portal.naturalresources.wales) for each feature you use:
  - River levels: "Open Data - River Levels, Rainfall and Sea Data API"
  - Flood warnings: "Open Data - Live Flood Warnings and Alerts API - Version 3"

## Installation

### HACS

1. Add `https://github.com/gitStasher/nrw-river-levels` as a custom repository in HACS, with type `Integration`.
2. Install "Natural Resources Wales" from HACS.
3. Restart Home Assistant when prompted.

### Manual

1. Clone this repository.
2. Copy `custom_components/nrw-river-levels` into your Home Assistant `custom_components` directory.
3. Restart Home Assistant.

## River levels

### Setup

Add the integration, choose **River Level Sensor**, enter your API key, then select a monitoring station. To add more stations, add the integration again; your saved key is reused.

Updates are fetched every 60 seconds. NRW does not necessarily publish readings that often, so not every update will contain new data.

### Entities

Each station gets its own device with:

- `sensor.<station>_river_level` - the current level in metres
- `sensor.<station>_river_level_last_updated` - when NRW last published that reading
- `sensor.<station>_river_level_status` - whether the level is rising, falling or steady
- `binary_sensor.<station>_station_status` - whether the station is online
- `device_tracker.<station>_station_location` - the station's position

## Flood warnings

> [!WARNING]
> Flood warnings can be delayed, missed or unavailable, and your home may not sit inside a warning area at all. Do not rely on Home Assistant as your only source of flood warnings. Sign up to Floodline Warnings Direct and follow advice from NRW and the emergency services.

### Setup

Add the integration, choose **Flood Warnings and Alerts**, confirm the warning, then enter your flood warnings API key and pick an area on the map. Any active warning or alert within the radius is reported.

To monitor more areas, add the integration again; your saved key is reused. Up to 10 areas are supported.

Each area is checked once per minute per area configured, so one area is checked every minute and two areas every two minutes. This keeps usage within NRW's limit of 2880 calls a day.

### Entities

Each area gets its own device with:

- `sensor.<area>_flood_severity` - `none`, `alert`, `warning` or `severe`, with details of each active warning as attributes
- `sensor.<area>_active_flood_warnings` - the number of active warnings and alerts
- `binary_sensor.<area>_flood_warning_active` - on while any warning or alert is active

### Event

`nrw_river_levels_flood_warning` fires when a new warning appears in an area, or an existing one becomes more severe. It does not fire for warnings already active when Home Assistant starts.

| Field | Description |
|---|---|
| `area` | The name you gave the area |
| `code` | NRW's warning area code |
| `description` | NRW's name for the warning area |
| `severity` | `alert`, `warning` or `severe` |
| `message` | NRW's current situation message |

Example automation:

```yaml
triggers:
  - trigger: event
    event_type: nrw_river_levels_flood_warning
actions:
  - action: notify.notify
    data:
      title: "Flood {{ trigger.event.data.severity }}: {{ trigger.event.data.description }}"
      message: "{{ trigger.event.data.message }}"
```

## Removing stations and areas

Delete a station or area by deleting its device. The last one in an entry cannot be removed this way; delete the integration entry instead.

## Obtaining API keys

1. [Sign up](https://api-portal.naturalresources.wales/signup) for the NRW API portal.
2. Open the [products](https://api-portal.naturalresources.wales/products) page and subscribe to the product you need (see [Requirements](#requirements)).
3. Two keys are issued per product. Only one is needed here.
