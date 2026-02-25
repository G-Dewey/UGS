import socket
import time
import uuid
from datetime import datetime, timedelta

WINTAK_IP = "169.254.253.218"
WINTAK_PORT = 8087

def make_cot_image_event(uid, image_path):
    time_now = datetime.utcnow()
    time_start = time_now.strftime("%Y-%m-%dT%H:%M:%SZ")
    time_stale = (time_now + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Dummy coordinates for the event
    lat, lon = 34.0, -117.0

    cot = f"""<event version="2.0" uid="{uid}" type="b-f-A" how="m-g" time="{time_start}" start="{time_start}" stale="{time_stale}" >
  <point lat="{lat}" lon="{lon}" hae="0" ce="9999999" le="9999999"/>
  <detail>
    <link uid="{uid}" type="image/jpeg" relation="pnt" />
    <contact callsign="RaspberryPiCam"/>
    <remarks>Image available from {image_path}</remarks>
  </detail>
</event>"""
    return cot

def main():
    uid = f"image-{uuid.uuid4()}"
    cot_event = make_cot_image_event(uid, "/home/pi/image1.jpg")

    with socket.create_connection((WINTAK_IP, WINTAK_PORT)) as s:
        while True:
            print("Sending CoT...")
            s.sendall(cot_event.encode('utf-8'))
            time.sleep(10)  # Wait before sending again (adjust as needed)

if __name__ == "__main__":
    main()
