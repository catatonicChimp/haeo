"""Tests for the config entry version 1.8 migration."""

from types import MappingProxyType

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.haeo.const import DOMAIN
from custom_components.haeo.core.const import CONF_ELEMENT_TYPE, CONF_NAME
from custom_components.haeo.core.schema import as_constant_value
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.appliance import (
    CONF_DEADLINE_HOURS,
    DEFAULT_DEADLINE_HOURS,
    SECTION_WINDOW,
)
from custom_components.haeo.migrations import v1_8


@pytest.fixture
async def migrated_appliance(hass: HomeAssistant) -> tuple[MockConfigEntry, ConfigSubentry]:
    """Create and migrate a v1.7-era appliance without a deadline."""
    entry = MockConfigEntry(domain=DOMAIN, title="Hub", data={CONF_NAME: "Hub"}, version=1, minor_version=7)
    entry.add_to_hass(hass)

    data: dict[str, object] = {
        CONF_ELEMENT_TYPE: ElementType.APPLIANCE,
        CONF_NAME: "Dishwasher",
        SECTION_WINDOW: {
            "earliest_start": as_constant_value(0.0),
            "latest_finish": as_constant_value(24.0),
        },
    }
    subentry = ConfigSubentry(
        data=MappingProxyType(data), subentry_type=ElementType.APPLIANCE, title="Dishwasher", unique_id=None
    )
    hass.config_entries.async_add_subentry(entry, subentry)

    assert await v1_8.async_migrate_entry(hass, entry)
    updated_entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert updated_entry is not None
    return entry, updated_entry.subentries[subentry.subentry_id]


async def test_migration_adds_the_default_deadline(
    hass: HomeAssistant, migrated_appliance: tuple[MockConfigEntry, ConfigSubentry]
) -> None:
    """An appliance window without a deadline gains the default one day."""
    _entry, subentry = migrated_appliance
    window = subentry.data[SECTION_WINDOW]
    assert window[CONF_DEADLINE_HOURS] == as_constant_value(DEFAULT_DEADLINE_HOURS)


async def test_migration_updates_minor_version(
    hass: HomeAssistant, migrated_appliance: tuple[MockConfigEntry, ConfigSubentry]
) -> None:
    """The entry minor version is bumped to 1.8."""
    entry, _subentry = migrated_appliance
    assert entry.minor_version == v1_8.MINOR_VERSION


async def test_migration_is_idempotent(
    hass: HomeAssistant, migrated_appliance: tuple[MockConfigEntry, ConfigSubentry]
) -> None:
    """Running the migration again leaves the already-migrated appliance unchanged."""
    entry, before = migrated_appliance
    assert await v1_8.async_migrate_entry(hass, entry)
    updated_entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert updated_entry is not None
    after = updated_entry.subentries[before.subentry_id]
    assert dict(before.data) == dict(after.data)


async def test_migration_passes_through_non_appliance_elements(hass: HomeAssistant) -> None:
    """Elements that are not appliances are not modified."""
    entry = MockConfigEntry(domain=DOMAIN, title="Hub", data={CONF_NAME: "Hub"}, version=1, minor_version=7)
    entry.add_to_hass(hass)
    data: dict[str, object] = {
        CONF_ELEMENT_TYPE: ElementType.NODE,
        CONF_NAME: "Switchboard",
        "role": {"is_source": False},
    }
    subentry = ConfigSubentry(
        data=MappingProxyType(data), subentry_type=ElementType.NODE, title="Switchboard", unique_id=None
    )
    hass.config_entries.async_add_subentry(entry, subentry)

    assert await v1_8.async_migrate_entry(hass, entry)

    assert entry.minor_version == v1_8.MINOR_VERSION
    assert dict(entry.subentries[subentry.subentry_id].data) == data
