#!/bin/bash
# geotiffize.sh
# Converts JPEG to GeoTIFF, creates matching TFW, compresses, and uploads via SMB

JPEG_PATH="$1"           # Input JPEG
GEOTIFF_PATH="$2"        # Output GeoTIFF
TEMPLATE_WFILE="$3"      # Template world file

# Build TFW path for output GeoTIFF
TFW_PATH="${GEOTIFF_PATH%.*}.tfw"

# Copy template world file (optional, GDAL will also create one)
cp "$TEMPLATE_WFILE" "$TFW_PATH"

# Convert JPEG -> GeoTIFF with embedded WGS84 CRS and LZW compression
gdal_translate -of GTiff -a_srs EPSG:4326 -co COMPRESS=LZW "$JPEG_PATH" "$GEOTIFF_PATH"

# Ensure files exist before uploading
if [ -f "$GEOTIFF_PATH" ] && [ -f "$TFW_PATH" ]; then
    # Upload GeoTIFF
    smbclient //169.254.253.218/GRG -N \
        -c "lcd $(dirname "$GEOTIFF_PATH"); put $(basename "$GEOTIFF_PATH")" \
        || echo "Failed to upload $GEOTIFF_PATH"

    # Upload TFW
    smbclient //169.254.253.218/GRG -N \
        -c "lcd $(dirname "$TFW_PATH"); put $(basename "$TFW_PATH")" \
        || echo "Failed to upload $TFW_PATH"
else
    echo "GeoTIFF or TFW missing, aborting upload"
fi
