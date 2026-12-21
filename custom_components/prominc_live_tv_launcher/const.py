"""Constants for PromInc Live TV Launcher."""
DOMAIN = "prominc_live_tv_launcher"
CONF_URL = "url"
CONF_RULES = "rules"
PLATFORMS = ["sensor"]
# Coordinator checks the persistent cache hourly; network downloads are rate-limited
# independently to one attempt per 24 hours per unique URL.
DEFAULT_SCAN_INTERVAL = 60
