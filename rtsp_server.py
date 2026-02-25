#!/usr/bin/env python3
import gi
gi.require_version('Gst', '1.0')
gi.require_version('GstRtspServer', '1.0')
from gi.repository import Gst, GstRtspServer, GLib

Gst.init(None)

class RTSPMediaFactory(GstRtspServer.RTSPMediaFactory):
    def __init__(self):
        super().__init__()
        self.set_launch(
            "( v4l2src device=/dev/video0 ! "
            "image/jpeg,width=1280,height=720,framerate=30/1 ! "
            "jpegdec ! videoconvert ! "
            "x264enc tune=zerolatency bitrate=800 speed-preset=ultrafast ! "
            "rtph264pay name=pay0 pt=96 )"
        )
        self.set_shared(True)

class RTSPServer:
    def __init__(self):
        self.server = GstRtspServer.RTSPServer()
        self.server.set_service("8554")
        factory = RTSPMediaFactory()
        self.server.get_mount_points().add_factory("/test", factory)
        self.server.attach(None)
        print("RTSP Server running at rtsp://<pi-ip>:8554/test")

RTSPServer()
loop = GLib.MainLoop()
loop.run()
