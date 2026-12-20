## 0.1.0

- Slight refactor of code to improve reliability based on odd NRW API scenarios
- Introduction of Flood Warnings/Alerts
- River entity names now include the station name (existing entity IDs are unchanged)
- Fixed device model typo ("River Gauge")
- Requires Home Assistant 2026.12.2 or later

## 0.0.6

* Introduced ability to delete devices from config entries
* Refactored some code
* Fixed an API rate limit issue where the warning would not be correctly displayed

## 0.0.5

### Bug Fixes

* Fixed an issue where sensors would sometimes go Unavailable after a reboot.

### Features

* New sensor for the river status to indicate whether it is falling or rising, with associated icons.
