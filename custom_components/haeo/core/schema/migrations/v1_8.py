"""Pure config transformation logic for the v1.8 migration.

Appliance windows gain a deadline the run must complete within. A stored
window without a deadline gets the default of one day, so an appliance armed
today runs within 24 hours of arming rather than floating across the horizon.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from custom_components.haeo.core.const import CONF_ELEMENT_TYPE
from custom_components.haeo.core.schema import as_constant_value
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.appliance import (
    CONF_DEADLINE_HOURS,
    DEFAULT_DEADLINE_HOURS,
    SECTION_WINDOW,
)
from custom_components.haeo.core.schema.migrations import section_dict

# The config entry minor version these migrations bring an entry to
MINOR_VERSION: Final = 8


def migrate_element_config(config: Mapping[str, object]) -> dict[str, object] | None:
    """Return an appliance config given the default deadline, or None for other element types."""
    if config.get(CONF_ELEMENT_TYPE) != ElementType.APPLIANCE:
        return None

    window = section_dict(config, SECTION_WINDOW)
    if CONF_DEADLINE_HOURS in window:
        return dict(config)

    window[CONF_DEADLINE_HOURS] = as_constant_value(DEFAULT_DEADLINE_HOURS)
    return {**config, SECTION_WINDOW: window}
