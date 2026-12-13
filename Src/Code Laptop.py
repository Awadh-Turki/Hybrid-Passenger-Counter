import cv2
import numpy as np
import csv
import requests
import time
import os
from datetime import datetime

BLYNK_TOKEN = ""
BLYNK_URL = f"http://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&v2="

video_capture = cv2.VideoCapture(0)

lower_red1 = np.array([0, 120, 70])
upper_red1 = np.array([10, 255, 255])
lower_red2 = np.array([170, 120, 70])
upper_red2 = np.array([180, 255, 255])

RED_PIXEL_THRESHOLD = 15000 
MIN_PAWN_AREA = 300 

system_started = False

script_dir = os.path.dirname(os.path.abspath(__file__))
csv_file_name = os.path.join(script_dir, "passenger_log.csv")

with open(csv_file_name, mode='a', newline='') as file:
    writer = csv.writer(file)
    file.seek(0, 2)
    if file.tell() == 0:
        writer.writerow(["Timestamp", "AI_Passenger_Count", "System_Status"])

print(f"AI Engine Started. CSV will be saved at: {csv_file_name}")
print("Show BIG Red Color to BEGIN. Press 'q' to quit.")

last_logged_count = -1
last_blynk_sync_time = 0

while True:
    ret, frame = video_capture.read()
    if not ret:
        print("Failed to grab frame.")
        break

    frame_resized = cv2.resize(frame, (640, 480))
    hsv_frame = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2HSV)
    
    mask1 = cv2.inRange(hsv_frame, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv_frame, lower_red2, upper_red2)
    combined_red_mask = cv2.bitwise_or(mask1, mask2)

    if not system_started:
        red_pixel_count = cv2.countNonZero(combined_red_mask)
        cv2.putText(frame_resized, f"Waiting... Red Pixels: {red_pixel_count}/{RED_PIXEL_THRESHOLD}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
        cv2.imshow("Red Vision (Debug)", combined_red_mask)

        if red_pixel_count > RED_PIXEL_THRESHOLD:
            system_started = True
            print("SYSTEM ACTIVATED! Starting Passenger Counting Mode...")
            cv2.destroyWindow("Red Vision (Debug)")
            time.sleep(1)
            
    else:
        contours, _ = cv2.findContours(combined_red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        ai_persons_count = 0
        
        for cnt in contours:
            area = cv2.contourArea(cnt)
            
            if area > MIN_PAWN_AREA:
                x, y, w, h = cv2.boundingRect(cnt)
                cv2.rectangle(frame_resized, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame_resized, "Passenger", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                ai_persons_count = ai_persons_count + 1

        cv2.putText(frame_resized, f"Count: {ai_persons_count} (ACTIVE)", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        current_time_now = time.time()
        
        if ai_persons_count != last_logged_count:
            if (current_time_now - last_blynk_sync_time) > 1.5:
                
                current_str_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                status = "FULL!" if ai_persons_count >= 5 else "Normal"
                
                with open(csv_file_name, mode='a', newline='') as file:
                    writer = csv.writer(file)
                    writer.writerow([current_str_time, ai_persons_count, status])
                    print(f"[{current_str_time}] Logged: {ai_persons_count} passengers ({status})")
                    
                try:
                    response = requests.get(BLYNK_URL + str(ai_persons_count), timeout=3)
                    server_reply = response.text
                    
                    if response.status_code == 200:
                        print(f"Blynk Received Correctly! Sent: {ai_persons_count} | Server Reply: '{server_reply}'")
                    else:
                        print(f"Blynk Error! Status code: {response.status_code}")
                    response.close()
                except Exception as e:
                    print("Cloud Sync Error from Laptop:", e)

                last_logged_count = ai_persons_count
                last_blynk_sync_time = current_time_now

    cv2.imshow("Smart Transit - Laptop AI Path", frame_resized)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

video_capture.release()
cv2.destroyAllWindows()
print("System shutdown safely.")