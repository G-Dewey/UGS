import os
import time
import threading
import subprocess
import socket
import json
os.environ["GPIOZERO_PIN_FACTORY"] = "rpigpio"
from gpiozero import MotionSensor
from datetime import datetime, timedelta
from flask import Flask
from flask import send_from_directory
from threading import Lock
import cv2
import shutil


def get_pi_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        #Doesn't actually connect, just triggers IP resolution
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception as e:
        print(f"[!] Failed to get IP address: {e}")
        return "127.0.0.1"  #Fallback to localhost

PI_IP = get_pi_ip()
print(f"[*] Pi IP Address: {PI_IP}")

def convert_jpeg_to_geotiff(jpeg_path, geotiff_path, template_worldfile):
    """
    Calls geotiffize.sh to convert JPEG to GeoTIFF, create TFW, and upload to WinTAK.
    """
    tfw_path = os.path.splitext(geotiff_path)[0] + ".tfw"

    # Ensure JPEG exists before conversion
    if not os.path.exists(jpeg_path):
        print(f"Error: JPEG not found at {jpeg_path}")
        return None, None

    # Call shell script in bash with quoted paths
    try:
        cmd = f"bash /home/pi/geotiffize.sh '{jpeg_path}' '{geotiff_path}' '{template_worldfile}'"
        subprocess.run(cmd, shell=True, check=True)
    except subprocess.CalledProcessError as e:
        print("GeoTIFF conversion/upload failed:", e)
        return None, None

    # Confirm files exist locally after conversion
    if not os.path.exists(geotiff_path):
        print(f"Error: GeoTIFF not created at {geotiff_path}")
        return None, None
    if not os.path.exists(tfw_path):
        print(f"Warning: TFW not created at {tfw_path}")
        return geotiff_path, None

    return geotiff_path, tfw_path


def save_detected_frame(annotated_frame):
    """
    Saves detection results in multiple formats:
    - JPEG with annotation overlays
    - Associated .jgw world file
    - JSON metadata
    - GeoTIFF & matching .tfw (uploaded to WinTAK)
    """
    # Create unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"person_{timestamp}"

    # Define directories and paths
    detections_dir = "/home/pi/detections"
    metadata_dir = "/home/pi/metadata"
    os.makedirs(detections_dir, exist_ok=True)
    os.makedirs(metadata_dir, exist_ok=True)

    image_path = os.path.join(detections_dir, base_name + ".jpg")
    metadata_path = os.path.join(metadata_dir, base_name + ".json")
    #####
    #geotiff_path = os.path.join(detections_dir, base_name + ".tif")
    #jgw_template = "/home/pi/wintak_pipeline/template.jgw"
    #jgw_target = os.path.splitext(image_path)[0] + ".jgw"

    # Save annotated JPEG
    cv2.imwrite(image_path, annotated_frame)
    time.sleep(0.2)  # small delay to ensure file is flushed

####
    # Copy template world file for JPEG
    #shutil.copyfile(jgw_template, jgw_target)

    # Save detection metadata
    detection_metadata = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "source": "TCam 1",
        "type": "person",
        "notes": "YOLOv8 detection of person"
    }
    with open(metadata_path, 'w') as f:
        json.dump(detection_metadata, f)
    #####
    # Convert to GeoTIFF, create TFW, and upload
    #geotiff_path, tfw_path = convert_jpeg_to_geotiff(image_path, geotiff_path, jgw_template)
    #if geotiff_path:
        #print(f"GeoTIFF created at {geotiff_path}, TFW at {tfw_path}")

    # Build URL for web access
    image_url = f"http://{PI_IP}:5000/detections/{os.path.basename(base_name)}.jpg"
    send_cot()
    return image_path, metadata_path, timestamp, image_url
    




def get_gateway_ip():
    try:
        output = subprocess.check_output("ip route | grep default", shell=True).decode()
        gateway_ip = output.split()[2]
        return gateway_ip
    except Exception as e:
        print(f"[!] Could not determine gateway IP: {e}")
        return None
        
TAK_IP = get_gateway_ip()
#temp
TAK_IP = "192.168.137.1"
TAK_IP = "239.2.3.1"

if TAK_IP:
    print(f"[*] TAK device IP assumed as: {TAK_IP}")
else:
    TAK_IP = "239.2.3.1"  # fallback multicast
    print("[!] Using fallback multicast IP")

  
# CoT Message section
def send_cot():
    log_file = "/home/pi/trails.txt"
    Ip = "169.254.253.218"
    PORT = 4242
    #if not message:
    #    with open(log_file, "a") as f:
    #        f.write(f"{time.ctime()}: CoT message was None, skipping send.\n")
    #    return  # Avoid calling encode on None
    
    try:
        # Get current time and stale time in ISO 8601 format (UTC)
        now = datetime.utcnow()
        start_time = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        stale_time = (now + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        

        # Load CoT XML from file
        with open("/home/pi/cot_file.xml", "r", encoding="utf-8") as file:
            cot = file.read()

        # Create UDP socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
        # Replace old timestamps with current ones
        cot = cot.replace("{{time}}", start_time)
        cot = cot.replace("{{start}}", start_time)
        cot = cot.replace("{{stale}}", stale_time)
        
        # Send CoT message
        sock.sendto(cot.encode('utf-8'), (Ip, PORT))
        with open(log_file, "a") as f:
            f.write(f"{time.ctime()}: CoT message was sent\n")
        return  # Avoid calling encode on None
    except Exception as e:
        with open(log_file, "a") as f:
            f.write(f"{time.ctime()}: Failed to send CoT to {Ip}:{PORT}: {e}\n")


            
def detect_person_yolo():
    from ultralytics import YOLO
    import cv2

    model = YOLO("yolov8n.pt")  # Lightweight model for Pi
    cap = cv2.VideoCapture(0)

    try:
        with open('/home/pi/motion.log', 'a') as f:
            if not cap.isOpened():
                f.write(f"[{datetime.now()}] [!] Failed to open camera.\n")
                cap = cv2.VideoCapture(1)
                if not cap.isOpened():
                    f.write(f"[{datetime.now()}] [!] switching to cam 1 fail. \n")
                    return False
                

            ret, frame = cap.read()
            if not ret:
                f.write(f"[{datetime.now()}] [!] Failed to capture frame.\n")
                return False

            f.write(f"[{datetime.now()}] Camera opened and frame captured.\n")

            # Run YOLO prediction
            results = model.predict(source=frame, conf=0.3, verbose=False)

            for result in results:
                for cls in result.boxes.cls:
                    if int(cls) == 0:  # COCO class ID 0 = person
                        annotated_frame = result.plot()

                        image_path, metadata_path, timestamp, image_url = save_detected_frame(annotated_frame)

                        f.write(f"{timestamp} - YOLO detected person\n")
                        f.write(f"  Image saved to: {image_path}\n")
                        f.write(f"  Metadata saved to: {metadata_path}\n")
                        f.write(f"  URL saved as: {image_url}\n")

                        return True

            f.write(f"[{datetime.now()}] YOLO: No person detected.\n")
            return False

    except Exception as e:
        with open('/home/pi/motion.log', 'a') as f:
            f.write(f"[{datetime.now()}] [!] Exception in detect_person_yolo: {e}\n")
        return False

    finally:
        cap.release()
        cv2.destroyAllWindows()
        with open('/home/pi/motion.log', 'a') as f:
            f.write(f"[{datetime.now()}] Camera released.\n")




#Ethernet detection code
def is_ethernet_connected():
    try:
        with open('/sys/class/net/eth0/operstate') as f:
            return f.read().strip() == 'up'
    except Exception as e:
        print(f"[!] Ethernet check error: {e}")
        return False

def test_ethernet_check():
    try:
        result = is_ethernet_connected()
        with open("/home/pi/ethernet_check.log", "a") as log:
            log.write(f"[{datetime.now()}] Ethernet connected: {result}\n")
    except Exception as e:
        with open("/home/pi/ethernet_check.log", "a") as log:
            log.write(f"[!] Error during Ethernet check: {e}")
            
def ethernet_signal_listener():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 9999))  #Listen on all interfaces, including eth0
        s.listen(1)
        print("[*] Ethernet signal listener started on port 9999.")

        while True:
            conn, addr = s.accept()
            with conn:
                print(f"[?] Ethernet signal received from {addr}")
                subprocess.Popen(['/home/pi/start_local_stream.sh'])
                conn.sendall(b"Stream started.\n")  #Optional acknowledgment


camera_lock = Lock()
camera_in_use = False

app = Flask(__name__)

@app.route('/detections/<path:filename>')
def get_detection(filename):
    return send_from_directory('/home/pi/detections', filename)

#Call for starting
@app.route('/start')
def start_stream():
    global camera_in_use, streaming, process, recording, timer

    #If recording is active, stop it immediately
    if recording and process:
        print("[*] Stopping recording to start stream.")
        process.terminate()
        process.wait()
        process = None
        recording = False
        camera_in_use = False
        if camera_lock.locked():
            camera_lock.release()
        if timer:
            timer.cancel()
            timer = None
    #Initiate streaming 
    streaming = True
    subprocess.Popen(['/home/pi/start_stream.sh'])
    return "Streaming started"

#Call for stopping
@app.route('/stop')
def stop_stream():
    import subprocess
    # Kill the RTSP server process
    subprocess.run(['pkill', '-f', 'rtsp_server.py'])
    time.sleep(1)  # Optional: gives it a moment to shut down
    return "RTSP streaming stopped"

#Basic parameters and variables
pir = MotionSensor(17)
pir.wait_for_no_motion()
save_dir = "/home/pi/videos"
os.makedirs(save_dir, exist_ok=True)
recording = False
timer = None
process = None

#Peocess to end recording and release camera control
def stop_recording():
    global process, recording, camera_in_use

    if process:
        process.terminate()
        process.wait()
        process = None

    if camera_lock.locked():
        camera_lock.release()

    camera_in_use = False
    recording = False
    print("[*] Recording stopped and camera released.")

#Motion recording with CoT activation
def start_recording():
    global process, recording, timer, camera_in_use

    if camera_lock.locked():
        print("[!] Camera in use, skipping recording.")
        return

    if not camera_lock.acquire(blocking=False):
        print("[!] Could not lock camera.")
        return

    camera_in_use = True

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(save_dir, f"motion_{timestamp}.mp4")
    #Adjust for own requirements
    process = subprocess.Popen([
        'ffmpeg',
        '-f', 'v4l2',
        '-framerate', '24',
        '-video_size', '1280x720',
        '-i', '/dev/video0',
        '-vcodec', 'h264_v4l2m2m',
        '-b:v', '4000k',
        '-preset', 'faster',
        '-t', '00:10:00',
        filename
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    recording = True
    print(f"[+] Started recording to {filename}")

    timer = threading.Timer(10, stop_recording)
    timer.start()


def motion_detected():
    global recording, timer
    print("[!] Motion detected.")

    with open("/home/pi/motion.log", "a") as log:
        log.write(f"[!] Motion detected at {datetime.now()}\n")
    time.sleep(0.5)
    #Run YOLO person detection
    if detect_person_yolo():
        if recording:
            if timer:
                timer.cancel()
                timer = threading.Timer(10, stop_recording)
                timer.start()
                print("[*] Timer reset.")
        else:
            start_recording()
    else:
        print("[-] Skipping recording - no person detected.")




def motion_loop():
    print("[*] Motion detection loop started.")
    while True:
        pir.wait_for_motion()
        motion_detected()
        time.sleep(1)

#Start Flask in a thread
def flask_thread():
    app.run(host='0.0.0.0', port=5000)

#Start both
if __name__ == "__main__":
    test_ethernet_check()
    threading.Thread(target=motion_loop, daemon=True).start()
    threading.Thread(target=flask_thread, daemon=True).start()
    threading.Thread(target=ethernet_signal_listener, daemon=True).start()


    while True:
        time.sleep(1)  #Keep main thread alive
