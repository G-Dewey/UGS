import socket

Ip = "169.254.253.218"
PORT = 4242

# Load CoT XML from file
with open("/home/pi/cot_file.xml", "r", encoding="utf-8") as file:
    cot = file.read()

# Create UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Send CoT message
sock.sendto(cot.encode('utf-8'), (Ip, PORT))
print("Sent CoT event.")
