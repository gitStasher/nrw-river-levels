DOMAIN = "nrw_river_levels"
API_BASE_URL = "https://api.naturalresources.wales"
API_STATIONDATA_EP = "/rivers-and-seas/v1/api/StationData"
UPDATE_INTERVAL = 60
RIVER_LEVEL = "River Level"
DEVICE_MANUFACTURER = "Natural Resources Wales"
DEVICE_MODEL = "River Gauge"
API_FLOODWARNINGS_EP = (
    "/floodwarnings/v3/distance/{distance}/latlon/{lat}/{lon}"
)
FLOOD_DEVICE_MODEL = "Flood Warnings"
FLOOD_SECONDS_PER_AREA = 60
FLOOD_MAX_AREAS = 10
FLOOD_DEFAULT_RADIUS = 5000
FLOOD_EVENT = f"{DOMAIN}_flood_warning"
FLOOD_SEVERITIES = {1: "severe", 2: "warning", 3: "alert"}
ENTRY_TYPE = "type"
ENTRY_TYPE_FLOOD = "flood"
