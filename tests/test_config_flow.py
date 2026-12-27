"""Define tests for the Meteo IMGW-PIB config flow."""

from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientError
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from imgw_pib.exceptions import ApiError
from pytest_homeassistant.common import MockConfigEntry

from custom_components.meteo_imgw_pib.const import CONF_STATION_ID, DOMAIN

USER_INPUT = {CONF_STATION_ID: "12200"}


async def test_create_entry(
    hass: HomeAssistant, mock_setup_entry: AsyncMock, mock_imgw_pib_client: AsyncMock
) -> None:
    """Test that the user step works."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == config_entries.SOURCE_USER
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Warszawa"
    assert result["data"][CONF_STATION_ID] == "12200"
    assert result["result"].unique_id == "12200"


async def test_duplicate_error(
    hass: HomeAssistant,
    mock_imgw_pib_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test that errors are shown when duplicates are added."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_USER},
        data={CONF_STATION_ID: "12200"},
    )

    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("exc", "error"),
    [
        (ApiError("exception"), "cannot_connect"),
        (ClientError, "cannot_connect"),
        (TimeoutError, "cannot_connect"),
        (Exception, "unknown"),
    ],
)
async def test_form_errors(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_imgw_pib_client: AsyncMock,
    exc: Exception,
    error: str,
) -> None:
    """Test that errors are shown and the flow recovers once the cause is fixed."""
    mock_imgw_pib_client.get_weather_data.side_effect = exc

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == config_entries.SOURCE_USER

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    mock_imgw_pib_client.get_weather_data.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Warszawa"
    assert result["data"][CONF_STATION_ID] == "12200"
    assert result["result"].unique_id == "12200"


@pytest.mark.parametrize("exc", [ApiError("exception"), ClientError, TimeoutError])
async def test_station_list_error(
    hass: HomeAssistant, mock_imgw_pib_client: AsyncMock, exc: Exception
) -> None:
    """Test that the flow aborts when the station list cannot be loaded."""
    mock_imgw_pib_client.update_weather_stations.side_effect = exc

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"
