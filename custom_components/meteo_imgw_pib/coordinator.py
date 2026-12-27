"""Data Update Coordinator for Meteo IMGW-PIB integration."""

import logging
from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from imgw_pib import ImgwPib
from imgw_pib.exceptions import ApiError
from imgw_pib.model import WeatherData

from .const import DOMAIN, PROXY_UPDATE_INTERVAL, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type MeteoImgwPibConfigEntry = ConfigEntry[MeteoImgwPibData]


class MeteoImgwPibDataUpdateCoordinator(DataUpdateCoordinator[WeatherData]):
    """Class to manage fetching Meteo IMGW-PIB data API."""

    config_entry: MeteoImgwPibConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: MeteoImgwPibConfigEntry,
        imgwpib: ImgwPib,
        station_id: str,
    ) -> None:
        """Initialize."""
        self.imgwpib = imgwpib
        self.station_id = station_id

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )

    async def _async_update_data(self) -> WeatherData:
        """Update data via internal method."""
        try:
            data = await self.imgwpib.get_weather_data()
        except ApiError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_error",
                translation_placeholders={"entry": self.config_entry.title},
            ) from err

        self.update_interval = (
            PROXY_UPDATE_INTERVAL if data.proxy_used else UPDATE_INTERVAL
        )
        return data


@dataclass
class MeteoImgwPibData:
    """Data for the Meteo IMGW-PIB integration."""

    coordinator: MeteoImgwPibDataUpdateCoordinator
