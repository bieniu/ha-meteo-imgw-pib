"""Tests for the diagnostics data provided by the Meteo IMGW PIB integration."""

import dataclasses
from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant.typing import ClientSessionGenerator
from syrupy.assertion import SnapshotAssertion

from . import init_integration
from .conftest import WEATHER_DATA


async def test_diagnostics(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_config_entry: MockConfigEntry,
    mock_imgw_pib_client: AsyncMock,
    snapshot: SnapshotAssertion,
) -> None:
    """Test diagnostics."""
    mock_imgw_pib_client.get_weather_data.return_value = dataclasses.replace(
        WEATHER_DATA, latitude=52.1, longitude=21.0
    )
    await init_integration(hass, mock_config_entry)

    diagnostics = await get_diagnostics_for_config_entry(
        hass, hass_client, mock_config_entry
    )

    assert isinstance(diagnostics["config_entry_data"], dict)
    diagnostics["config_entry_data"].pop("created_at")
    diagnostics["config_entry_data"].pop("modified_at")
    diagnostics["config_entry_data"].pop("entry_id")

    assert diagnostics == snapshot
