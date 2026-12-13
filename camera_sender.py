"""Script to read and send camera data from pi5 to pi zero 2w
processes and sends image in real time to the 2w via TCP socket"""

import socket
import time
import cv2
import numpy as np
from picamera2 import Picamera2

GRANTPI_HOST = 'GrantPi.local'   # or GrantPi's LAN IP if .local resolution is flaky
PORT = 5005
WIDTH = 64
HEIGHT = 64

# -- EFFECTS Parameters ---
CANNY_LOW = 50
CANNY_HIGH = 150
TRAIL_DECAY = 0.95 # higher number = longer-lasting
EDGE_COLOR = (0,255,120) # RGB Color for edges. Adjust accordingly

def main():
    picam2 = Picamera2()
    config = picam2.create_video_configuration(
        main={"size": (640, 480), "format": "RGB888"}
    )
    picam2.configure(config)
    picam2.start()

    while True:
        sock = None
        try:
            print(f"Connecting to {GRANTPI_HOST}:{PORT}...")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((GRANTPI_HOST, PORT))
            print("Connected. Streaming...")

            #Loop to send stream camera data and condense it to 64x64 pixels.
            while True:
                frame = picam2.capture_array()
                small = cv2.resize(frame, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
                # picamera2's "RGB888" format is actually BGR-ordered in memory —
                # swap channels so colors display correctly on the matrix

                # --- Edge detection computation
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                gray = cv2.GaussianBlur(gray,(3,3), 0) #Add slight blur to edges
                edges = cv2.Canny(gray,CANNY_LOW,CANNY_HIGH) # 0 or 255 canny edge


                # color edges
                colored_edges = np.zeros((HEIGHT,WIDTH,3), dtype= np.float32)
                mask = edges>0
                colored_edges[mask] = EDGE_COLOR

                # -- Motion trail: fade old trail, add new edges on top---
                trail *= TRAIL_DECAY
                trail = np.maximum(trail,colored_edges) #new edges brighter

                # Re-apply this without the edge detection and mask for full streaming 
                # small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                output = np.clip(trail,0,255).astype(np.uint8)

                sock.sendall(small.astype(np.uint8).tobytes())

        except (ConnectionRefusedError, BrokenPipeError, OSError) as e:
            print(f"Connection issue: {e}. Retrying in 2s...")
            time.sleep(2)
        finally:
            if sock:
                sock.close()


if __name__ == '__main__':
    main()