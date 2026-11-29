"""Tests for the v1.8 pure schema migration."""

from custom_components.haeo.core.const import CONF_ELEMENT_TYPE
from custom_components.haeo.core.schema import as_constant_value
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.appliance import (
    CONF_DEADLINE_HOURS,
    DEFAULT_DEADLINE_HOURS,
    SECTION_WINDOW,
)
from custom_components.haeo.core.schema.migrations.v1_8 import migrate_element_config


def _appliance_without_deadline() -> dict[str, object]:
    return {
        CONF_ELEMENT_TYPE: ElementType.APPLIANCE,
        "name": "Dishwasher",
        SECTION_WINDOW: {
            "earliest_start": as_constant_value(0.0),
            "latest_finish": as_constant_value(24.0),
        },
    }


def test_migrate_element_config_adds_the_default_deadline() -> None:
    """A window without a deadline gets the default one day."""
    result = migrate_element_config(_appliance_without_deadline())
    assert result is not None

    window = result[SECTION_WINDOW]
    assert isinstance(window, dict)
    assert window[CONF_DEADLINE_HOURS] == as_constant_value(DEFAULT_DEADLINE_HOURS)


def test_migrate_element_config_is_idempotent() -> None:
    """Applying the pure transformation twice gives the same result as once."""
    first = migrate_element_config(_appliance_without_deadline())
    assert first is not None
    second = migrate_element_config(first)
    assert second is not None
    assert first == second


def test_migrate_element_config_preserves_an_existing_deadline() -> None:
    """An appliance that already has a deadline passes through unchanged."""
    config = {
        CONF_ELEMENT_TYPE: ElementType.APPLIANCE,
        "name": "Dishwasher",
        SECTION_WINDOW: {
            "earliest_start": as_constant_value(0.0),
            "latest_finish": as_constant_value(24.0),
            CONF_DEADLINE_HOURS: as_constant_value(8.0),
        },
    }
    assert migrate_element_config(config) == config


def test_migrate_element_config_ignores_non_appliance_elements() -> None:
    """Other element types are not migrated."""
    assert migrate_element_config({CONF_ELEMENT_TYPE: ElementType.BATTERY, "name": "Battery"}) is None
