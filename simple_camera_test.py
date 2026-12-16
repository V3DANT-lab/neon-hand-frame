import cv2

print("Opening camera...")
cap = cv2.VideoCapture(0)
print(f"Camera opened: {cap.isOpened()}")

if cap.isOpened():
    print("Reading frame...")
    ret, frame = cap.read()
    print(f"Frame read: {ret}")
    if ret:
        print(f"Frame shape: {frame.shape}")
        cv2.imwrite('test_frame.jpg', frame)
        print("Saved test_frame.jpg")
    else:
        print("Failed to read frame")
else:
    print("Failed to open camera")

cap.release()
print("Done")
