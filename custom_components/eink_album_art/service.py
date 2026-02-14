"""Service implementation for E-Ink Album Art."""
import asyncio
import logging
import os
import subprocess
import tempfile
from pathlib import Path

import aiohttp
import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.network import get_url
import homeassistant.helpers.config_validation as cv

_LOGGER = logging.getLogger(__name__)

SERVICE_PROCESS_ALBUM_ART = "process_album_art"

SERVICE_PROCESS_SCHEMA = vol.Schema({
    vol.Required("entity_id"): cv.entity_id,
    vol.Optional("output_filename", default="album_art.bmp"): cv.string,
})


async def _ensure_imagemagick():
    """Ensure ImageMagick is installed."""
    try:
        process = await asyncio.create_subprocess_exec(
            "magick", "-version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.communicate()
        if process.returncode == 0:
            return True
            
        # ImageMagick not found, try to install
        _LOGGER.warning("ImageMagick not found, attempting to install...")
        install_process = await asyncio.create_subprocess_shell(
            "apk add --no-cache imagemagick",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await install_process.communicate()
        
        if install_process.returncode != 0:
            _LOGGER.error("Failed to install ImageMagick: %s", stderr.decode())
            return False
            
        _LOGGER.info("ImageMagick installed successfully")
        return True
        
    except Exception as e:
        _LOGGER.error("Error checking/installing ImageMagick: %s", e)
        return False


async def async_setup_services(hass: HomeAssistant):
    """Set up services for E-Ink Album Art."""

    async def handle_process_album_art(call: ServiceCall):
        """Handle the service call to process album art."""
        entity_id = call.data["entity_id"]
        output_filename = call.data["output_filename"]

        # Ensure ImageMagick is available
        if not await _ensure_imagemagick():
            _LOGGER.error("ImageMagick is not available and could not be installed")
            return

        # Get the media player state
        state = hass.states.get(entity_id)
        if state is None:
            _LOGGER.error("Entity %s not found", entity_id)
            return

        # Get the entity picture (album art URL)
        entity_picture = state.attributes.get("entity_picture")
        if not entity_picture:
            _LOGGER.error("No album artwork found for %s", entity_id)
            return

        _LOGGER.info("Processing album art from %s", entity_id)

        # Download the image
        try:
            # Handle relative URLs (Home Assistant internal URLs)
            if entity_picture.startswith("/"):
                base_url = get_url(hass, prefer_external=False)
                image_url = f"{base_url}{entity_picture}"
            else:
                image_url = entity_picture

            async with aiohttp.ClientSession() as session:
                async with session.get(image_url) as response:
                    if response.status != 200:
                        _LOGGER.error("Failed to download image: HTTP %s", response.status)
                        return
                    image_data = await response.read()

            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_input:
                temp_input.write(image_data)
                temp_input_path = temp_input.name

            # Prepare output path
            output_dir = Path(hass.config.path("www"))
            output_dir.mkdir(exist_ok=True)
            output_path = output_dir / output_filename

            # Process with ImageMagick
            cmd = (
                f'magick "{temp_input_path}" '
                f'-gravity center -crop "%[fx:min(w,h)]x%[fx:min(w,h)]+0+0" +repage '
                f'-resize 224x224 '
                f'-type Grayscale '
                f'-dither FloydSteinberg -colors 2 '
                f'-type bilevel '
                f'BMP3:"{output_path}"'
            )
            _LOGGER.debug("Running ImageMagick command: %s", cmd)

            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                _LOGGER.error("ImageMagick failed: %s", stderr.decode())
                return

            _LOGGER.info("Successfully processed album art to %s", output_path)

        except Exception as e:
            _LOGGER.error("Error processing album art: %s", e)
        finally:
            # Clean up temporary file
            if os.path.exists(temp_input_path):
                os.unlink(temp_input_path)

    hass.services.async_register(
        "eink_album_art",
        SERVICE_PROCESS_ALBUM_ART,
        handle_process_album_art,
        schema=SERVICE_PROCESS_SCHEMA,
    )

    return True
