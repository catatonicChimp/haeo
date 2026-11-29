"""Migration for config entry version 1.8.

Appliance windows get their missing deadline filled with the default one day,
through the pure transformation in the core schema migrations.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from custom_components.haeo.const import DOMAIN
from custom_components.haeo.core.const import CONF_ELEMENT_TYPE
from custom_components.haeo.core.schema.migrations import v1_8
from custom_components.haeo.core.schema.migrations.v1_8 import MINOR_VERSION

__all__ = ["MINOR_VERSION", "async_migrate_entry"]

_LOGGER = logging.getLogger(__name__)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate existing config entries to version 1.8."""
    if entry.minor_version >= MINOR_VERSION:
        return True

    _LOGGER.info(
        "Migrating %s entry %s to version 1.%s",
        DOMAIN,
        entry.entry_id,
        MINOR_VERSION,
    )

    for subentry in list(entry.subentries.values()):
        migrated = v1_8.migrate_element_config({CONF_ELEMENT_TYPE: subentry.subentry_type, **subentry.data})
        if migrated is not None:
            hass.config_entries.async_update_subentry(entry, subentry, data=migrated)

    hass.config_entries.async_update_entry(entry, minor_version=MINOR_VERSION)
    _LOGGER.info("Migration complete for %s entry %s", DOMAIN, entry.entry_id)
    return True
