"""What the parts of the helper have in common, with nothing of Home Assistant's."""

from typing import Final

DOMAIN: Final = "psm_reloader"
VERSION: Final = "1.4.16"  # keep in step with manifest.json; the add-on compares it with its own
FREEZES: Final = "psm_freezes"  # in the configuration directory
