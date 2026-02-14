#!/bin/bash
# Auto-install ImageMagick if missing in Home Assistant container

if ! command -v magick &> /dev/null; then
    echo "ImageMagick not found, installing..."
    apk add --no-cache imagemagick
    echo "ImageMagick installed successfully"
else
    echo "ImageMagick already installed"
fi
