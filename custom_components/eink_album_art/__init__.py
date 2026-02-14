"""E-Ink Album Art custom component for Home Assistant."""
import logging

from .service import async_setup_services

_LOGGER = logging.getLogger(__name__)

DOMAIN = "eink_album_art"


async def async_setup(hass, config):
    """Set up the E-Ink Album Art component."""
    await async_setup_services(hass)
    return True


async def async_setup_entry(hass, entry):
    """Set up from a config entry."""
    return True
