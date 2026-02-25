#!/bin/bash
set -e  # Exit immediately if a command fails

echo "=========================================="
echo "Starting Global System Setup..."
echo "=========================================="

# -------------------------------------
# 1. System Update & Upgrade
# -------------------------------------
echo "[1/4] Updating system packages..."
sudo apt update && sudo apt upgrade -y

# -------------------------------------
# 2. Core System Packages
# -------------------------------------
echo "[2/4] Installing core dependencies..."
# Merged apt installs.
# Replaced 'libatlas-base-dev' with 'libopenblas-dev' (modern standard).
# Added 'python3-opencv' to avoid long pip builds.
sudo apt install -y \
    python3 \
    python3-pip \
    python3-dev \
    python3-gst-1.0 \
    python3-gpiozero \
    python3-opencv \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    libjpeg-dev \
    libxml2-dev \
    libxslt1-dev \
    libgirepository1.0-dev \
    libcairo2-dev \
    gir1.2-gstreamer-1.0 \
    gir1.2-gst-rtsp-server-1.0 \
    ffmpeg \
    v4l-utils \
    libcamera-apps \
    git \
    tree \
    build-essential \
    pkg-config \
    cmake \
    libv4l-dev \
    libopenblas-dev \
    libblas-dev \
    liblapack-dev

# -------------------------------------
# 3. Python Dependencies (Global Install)
# -------------------------------------
echo "[3/4] Installing Python libraries globally..."

# WARNING: We use --break-system-packages to bypass PEP 668.
# This installs libraries into /usr/local/lib/python3.x/dist-packages/
# making them available to all users and scripts system-wide.

# 1. Upgrade pip first
sudo pip3 install --upgrade pip --break-system-packages

# 2. Install Python libraries
# 'opencv-python' is omitted because we installed 'python3-opencv' via apt (faster/safer)
sudo pip3 install \
    ultralytics \
    numpy \
    pillow \
    flask \
    requests \
    lxml \
    PyGObject \
    --break-system-packages

# -------------------------------------
# 4. MJPG-Streamer
# -------------------------------------
echo "[4/4] Installing MJPG-Streamer..."

if [ ! -d "mjpg-streamer" ]; then
    git clone https://github.com/jacksonliam/mjpg-streamer.git
    cd mjpg-streamer/mjpg-streamer-experimental
    make
    sudo make install
    cd ../..
else
    echo "MJPG-Streamer already exists. Skipping..."
fi

# -------------------------------------
# 5. Service Configuration
# -------------------------------------
# Note: Since we installed globally, your existing service file
# pointing to /usr/bin/python3 will work without changes.

if [ -f "motiondetect.service" ]; then
    echo "Configuring Service..."
    sudo cp motiondetect.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable motiondetect.service
    echo "Service enabled."
fi

echo "=========================================="
echo "Setup Complete!"
echo "You can now run your code directly: python3 main.py"
echo "=========================================="