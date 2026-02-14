# E-Ink Album Art for Home Assistant

A custom Home Assistant component that downloads album artwork from media players and processes it with ImageMagick for e-ink displays.

## Installation

1. Copy the `custom_components/eink_album_art` directory to your Home Assistant `config/custom_components/` directory
2. Add the following to your `configuration.yaml`:

```yaml
eink_album_art:
```

3. Restart Home Assistant

## Important: ImageMagick Installation (Home Assistant OS)

**If you're running Home Assistant OS**, ImageMagick is NOT included by default and gets removed after every Home Assistant Core update. The component will **automatically install ImageMagick** when needed, but you can also manually install it:

### Option 1: Automatic (Recommended)
The component automatically checks for ImageMagick and installs it if missing. Just use the service and it will handle installation.

### Option 2: Manual Installation
If you want to install it manually or via automation:

1. Install the "Terminal & SSH" add-on from the Add-on Store
2. Connect to your Home Assistant via SSH
3. Run: `docker exec -it homeassistant /bin/bash`
4. Run: `apk add --no-cache imagemagick`
5. Exit the container

**Note**: You'll need to reinstall ImageMagick after each Home Assistant Core update. Consider creating a startup automation that calls a shell script to reinstall it automatically.

### Optional: Startup Automation for Persistent Installation

Add this to your `configuration.yaml`:
```yaml
shell_command:
  install_imagemagick: "apk add --no-cache imagemagick"

automation:
  - alias: "Install ImageMagick on Startup"
    trigger:
      - platform: homeassistant
        event: start
    action:
      - service: shell_command.install_imagemagick
```

## Usage

The component provides a service called `eink_album_art.process_album_art` that you can call from automations.

The service automatically processes album art with the following ImageMagick pipeline:
- Center-crops to square
- Resizes to 224x224
- Converts to grayscale
- Applies Floyd-Steinberg dithering with 2 colors
- Outputs as BMP3 format

### Service Parameters

- **entity_id** (required): The media player entity to get album art from (e.g., `media_player.office`)
- **output_filename** (optional): Filename to save in `/config/www/` directory (default: `album_art.bmp`)

### Example Automation

```yaml
automation:
  - alias: "Update E-Ink Display Album Art"
    trigger:
      - platform: state
        entity_id: media_player.office
        attribute: entity_picture
    action:
      - service: eink_album_art.process_album_art
        data:
          entity_id: media_player.office
          output_filename: "album_art.bmp"
```

## Accessing the Processed Image

After processing, the image will be available at:
```
http://your-home-assistant-ip:8123/local/album_art.bmp
```

Your e-ink display can fetch the image from this URL.

The output is a 224x224 BMP file with 2-color Floyd-Steinberg dithering, optimized for e-ink displays.

## Requirements

- Home Assistant OS (or any Home Assistant installation)
- ImageMagick (auto-installed on first use, or install manually as described above)

## Troubleshooting

### ImageMagick Not Found
If you see errors about ImageMagick not being found:
1. The component tries to auto-install it. Check the logs to see if installation succeeded.
2. If auto-install fails, manually install it using the instructions above.
3. Remember that ImageMagick is removed after Home Assistant Core updates—consider using the startup automation.

### Check Logs
Settings -> System -> Logs

Look for entries starting with `eink_album_art`.
