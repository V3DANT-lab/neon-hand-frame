import cv2
import time

print("Initializing camera...")
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
print(f"Camera opened: {cap.isOpened()}")

for i in range(10):
    ret, frame = cap.read()
    if ret:
        print(f"Frame {i+1}: {frame.shape}")
        cv2.imwrite(f'test_{i}.jpg', frame)
    else:
        print("Failed to read frame")
    time.sleep(0.5)

cap.release()
print("Done")
