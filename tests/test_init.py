"""Test init of Meteo IMGW-PIB integration."""

import dataclasses
from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import ClientError
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from imgw_pib.exceptions import ApiError
from pytest_homeassistant.common import MockConfigEntry

from custom_components.meteo_imgw_pib.const import DOMAIN

from . import init_integration
from .conftest import WEATHER_DATA


async def test_config_entry_not_ready(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_imgw_pib_client: AsyncMock,
) -> None:
    """Test for setup failure if connection to IMGW-PIB is missing."""
    mock_imgw_pib_client.get_weather_data.side_effect = ApiError("exception")

    await init_integration(hass, mock_config_entry)

    assert mock_config_entry.state == config_entries.ConfigEntryState.SETUP_RETRY


@pytest.mark.parametrize("exc", [ApiError("exception"), ClientError, TimeoutError])
async def test_config_entry_not_ready_on_client_create(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_imgw_pib_client: AsyncMock,
    exc: Exception | type[Exception],
) -> None:
    """Test for setup retry if creating the IMGW-PIB client fails."""
    with patch("custom_components.meteo_imgw_pib.ImgwPib.create", side_effect=exc):
        await init_integration(hass, mock_config_entry)

    assert mock_config_entry.state == config_entries.ConfigEntryState.SETUP_RETRY


async def test_unload_entry(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_imgw_pib_client: AsyncMock,
) -> None:
    """Test successful unload of entry."""
    await init_integration(hass, mock_config_entry)

    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
    assert mock_config_entry.state == config_entries.ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state == config_entries.ConfigEntryState.NOT_LOADED
    assert not hass.data.get(DOMAIN)


async def test_device_configuration_url(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    mock_config_entry: MockConfigEntry,
    mock_imgw_pib_client: AsyncMock,
) -> None:
    """Test the device has a configuration URL when coordinates are available."""
    mock_imgw_pib_client.get_weather_data.return_value = dataclasses.replace(
        WEATHER_DATA, latitude=52.1, longitude=21.0
    )

    await init_integration(hass, mock_config_entry)

    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, "12200"), mock_config_entry.entry_id
    )
    assert device is not None
    assert device.configuration_url == "https://meteo.imgw.pl/?lat=52.1&lon=21.0"
