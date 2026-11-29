"""Tests for the appliance adapter's deadline on the committed run."""

from collections.abc import Mapping
from datetime import UTC, datetime

import numpy as np
import pytest

from custom_components.haeo.core.adapters.elements.appliance import adapter
from custom_components.haeo.core.model import ModelOutputName, ModelOutputValue
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.model.element import ELEMENT_POWER_BALANCE
from custom_components.haeo.core.model.output_data import OutputData
from custom_components.haeo.core.schema import as_connection_target
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.appliance import ApplianceConfigData

# The appliance's source node, whose power-balance price prices each candidate
SOURCE = "Switchboard"


def _config(*, deadline_hours: float, energy: float = 1.0, duration: float = 1.0) -> ApplianceConfigData:
    """Build an armed appliance over three one-hour periods with a deadline mask."""
    return ApplianceConfigData(
        name="Dishwasher",
        element_type=ElementType.APPLIANCE,
        connection=as_connection_target(SOURCE),
        schedule={"armed": True, "energy": energy, "duration": duration},
        window={
            "earliest_start": 0.0,
            "latest_finish": 24.0,
            "in_window": np.ones(3),
            "deadline_hours": deadline_hours,
            "deadline_mask": (np.arange(3) < deadline_hours).astype(np.float64),
        },
    )


def _commit(config: ApplianceConfigData, prices: tuple[float, ...]) -> tuple[tuple[float, ...], datetime | None]:
    """Commit the appliance's run from a single solve and return its power and planned start."""
    model_outputs: Mapping[str, Mapping[ModelOutputName, ModelOutputValue]] = {
        "Dishwasher": {
            "appliance_power": OutputData(type=OutputType.POWER, unit="kW", values=(0.0, 0.0, 0.0), direction="-"),
        },
        SOURCE: {
            ELEMENT_POWER_BALANCE: OutputData(type=OutputType.SHADOW_PRICE, unit="$/kWh", values=prices),
        },
    }
    device = adapter.outputs(
        "Dishwasher",
        model_outputs,
        config=config,
        periods=(1.0, 1.0, 1.0),
        forecast_times=[datetime(2024, 1, 1, hour, tzinfo=UTC) for hour in range(4)],
    )[ElementType.APPLIANCE]
    start = device["appliance_planned_start"].state
    return device["appliance_power"].values, start if isinstance(start, datetime) else None


def test_deadline_ignores_a_cheaper_block_outside_it() -> None:
    """A free period past the deadline is skipped for a paid period inside it."""
    config = _config(deadline_hours=1.0)

    power, start = _commit(config, prices=(0.5, 0.5, 0.0))

    assert power == pytest.approx((1.0, 0.0, 0.0))
    assert start == datetime(2024, 1, 1, 0, tzinfo=UTC)


def test_block_completing_exactly_at_the_deadline_is_allowed() -> None:
    """A run that finishes at the deadline boundary still fits."""
    config = _config(deadline_hours=2.0, duration=2.0)

    power, start = _commit(config, prices=(0.5, 0.5, 0.0))

    assert power == pytest.approx((0.5, 0.5, 0.0))
    assert start == datetime(2024, 1, 1, 0, tzinfo=UTC)


def test_duration_longer_than_the_deadline_reports_no_run() -> None:
    """A run that cannot finish inside the deadline commits no power and no start."""
    config = _config(deadline_hours=1.0, duration=2.0)

    power, start = _commit(config, prices=(0.5, 0.5, 0.0))

    assert power == pytest.approx((0.0, 0.0, 0.0))
    assert start is None
