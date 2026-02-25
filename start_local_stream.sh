#!/bin/bash

# Stop any existing RTSP or MJPG stream processes
pkill mjpg_streamer
pkill -f rtsp_server.py

# Start RTSP server
/usr/bin/python3 /home/pi/rtsp_server.py &
