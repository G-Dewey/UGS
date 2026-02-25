#!/bin/bash
set -e

# -------------------------------------
# 1. System update
# -------------------------------------
sudo apt update
sudo apt upgrade -y

echo "system complete"

# -------------------------------------
# 2. Core system packages
# -------------------------------------

sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    python3-gst-1.0 \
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
    python3-gpiozero \
    cmake \
    libv4l-dev

sudo apt install libblas-dev liblapack-dev

echo "core complete"

# -------------------------------------
# 3. Python dependencies
# -------------------------------------
pip3 install --upgrade pip

pip3 install \
    ultralytics \
    opencv-python \
    numpy \
    pillow \
    flask \
    requests \
    lxml \
    gpiozero \
    RPi.GPIO \
    PyGObject
    # PyGObject enables gi + Gst + GstRtspServer

sudo apt install -y python3-pip git libatlas-base-dev
sudo apt install python3-opencv

# YOLO Install

python3 -m venv yolo-env -system-site-packages
source yolo-env/bin/active
pip install ultralytics 
deactive 

echo "python complete"


# -------------------------------------
# 4. MJPG-Streamer (optional but present in your system)
# -------------------------------------
if [ ! -d "mjpg-streamer" ]; then
    git clone https://github.com/jacksonliam/mjpg-streamer.git
fi

cd mjpg-streamer/mjpg-streamer-experimental
make
sudo make install
cd ../..

echo "MJPG Complete"

# -------------------------------------
# 5. Optional systemd service install
# -------------------------------------
if [ -f "motiondetect.service" ]; then
    sudo cp motiondetect.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable motiondetect.service
fi

echo "Setup complete."
