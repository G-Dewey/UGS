#!/bin/bash
LOG=/home/pi/stream.log
echo "[START STREAM] $(date)" >> "$LOG"

# If RTSP server already running, skip starting another
if pgrep -f rtsp_server.py > /dev/null; then
    echo "[INFO] RTSP server already running, no new instance started." >> "$LOG"
    exit 0
fi

# Clean any stale sockets and start a fresh server
pkill -f rtsp_server.py
sleep 1
nohup python3 /home/pi/rtsp_server.py >> "$LOG" 2>&1 &
echo "[INFO] RTSP server started." >> "$LOG"
