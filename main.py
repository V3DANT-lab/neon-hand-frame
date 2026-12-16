import cv2
import mediapipe as mp
import numpy as np
import time
import threading
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler


class StreamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b'''
                <html>
                <body style="background-color: #111; margin: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh;">
                <h1 style="color: #0ff; font-family: Arial, sans-serif;">Neon Hand Frame Camera</h1>
                <img src="/stream" width="640" height="480" style="border: 2px solid #0ff; border-radius: 10px;">
                <p style="color: #888; font-family: Arial, sans-serif;">Show your hands to see neon effects</p>
                </body>
                </html>
            ''')
        elif self.path == '/stream':
            self.send_response(200)
            self.send_header('Content-type', 'multipart/x-mixed-replace; boundary=frame')
            self.end_headers()
            while True:
                frame = self.server.get_frame()
                if frame is not None:
                    ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                    frame_bytes = buffer.tobytes()
                    self.wfile.write(b'--frame\r\n')
                    self.wfile.write(b'Content-Type: image/jpeg\r\n\r\n')
                    self.wfile.write(frame_bytes)
                    self.wfile.write(b'\r\n')
                time.sleep(0.033)

    def log_message(self, format, *args):
        pass


class NeonHandFrame:
    def __init__(self):
        print("Setting up frame sharing...", flush=True)
        sys.stdout.flush()
        # Frame sharing for web server
        self.current_frame = None
        self.frame_lock = threading.Lock()

        # Initialize MediaPipe Hands with optimized settings for low-end hardware
        print("Initializing MediaPipe Hands...", flush=True)
        sys.stdout.flush()
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,  # Detect both hands
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5,
            model_complexity=0
        )
        print("MediaPipe Hands initialized", flush=True)
        sys.stdout.flush()

        # Initialize MediaPipe Face Mesh for skull effect
        print("Initializing MediaPipe Face Mesh...", flush=True)
        sys.stdout.flush()
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        print("MediaPipe Face Mesh initialized", flush=True)
        sys.stdout.flush()

        # Initialize webcam with 640x480 resolution
        print("Initializing webcam...", flush=True)
        sys.stdout.flush()
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("Camera 0 failed, trying camera 1...", flush=True)
            sys.stdout.flush()
            self.cap = cv2.VideoCapture(1)
        if not self.cap.isOpened():
            print("Camera 1 failed, trying camera 2...", flush=True)
            sys.stdout.flush()
            self.cap = cv2.VideoCapture(2)
        if not self.cap.isOpened():
            raise RuntimeError("Could not open any camera")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        print("Webcam initialized", flush=True)
        sys.stdout.flush()

        # Smoothing parameters (Exponential Moving Average)
        self.alpha = 0.6  # Increased for rapid response (0.6 = faster, 0.3 = smoother)
        self.prev_landmarks = [None, None]  # Track both hands separately
        self.prev_face_landmarks = None  # Track face landmarks

        # FPS calculation
        self.prev_time = 0
        self.fps = 0

        # Enhanced neon colors (more vibrant)
        self.neon_cyan = (0, 255, 255)
        self.neon_blue = (255, 150, 50)
        self.neon_purple = (200, 100, 255)
        self.neon_green = (0, 255, 150)
        self.neon_orange = (255, 200, 50)
        self.neon_pink = (255, 100, 200)
        self.dark_bg = (0, 0, 0)

        # Ball control variables
        self.ball_position = None
        self.ball_radius = 30
        self.ball_color = self.neon_orange
        self.ball_colors = [self.neon_orange, self.neon_pink, self.neon_cyan, self.neon_green, self.neon_purple]
        self.color_index = 0
        self.color_change_timer = 0

        print("NeonHandFrame initialization complete", flush=True)
        sys.stdout.flush()

    def smooth_landmarks(self, landmarks, hand_index=0):
        """Apply Exponential Moving Average (EMA) to smooth hand coordinates."""
        if self.prev_landmarks[hand_index] is None:
            self.prev_landmarks[hand_index] = landmarks
            return landmarks

        smoothed = []
        for i, (curr, prev) in enumerate(zip(landmarks, self.prev_landmarks[hand_index])):
            # Smooth x, y coordinates and convert to integers
            smoothed_x = int(self.alpha * curr[0] + (1 - self.alpha) * prev[0])
            smoothed_y = int(self.alpha * curr[1] + (1 - self.alpha) * prev[1])
            smoothed.append((smoothed_x, smoothed_y))

        self.prev_landmarks[hand_index] = smoothed
        return smoothed

    def get_hand_contour(self, landmarks):
        """Get hand contour points for neon frame drawing."""
        # MediaPipe hand landmark indices for the hand outline
        # Following the perimeter of the hand: wrist, thumb, index, middle, ring, pinky
        contour_indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
        contour = []
        for i in contour_indices:
            if i < len(landmarks):
                point = landmarks[i]
                # Ensure coordinates are integers
                contour.append([int(point[0]), int(point[1])])
        return np.array(contour, dtype=np.int32)

    def draw_neon_frame(self, frame, landmarks, hand_index=0):
        """Draw futuristic neon frame around the hand."""
        try:
            h, w = frame.shape[:2]

            # Different colors for different hands
            if hand_index == 0:
                primary_color = self.neon_cyan
                secondary_color = self.neon_blue
                fill_color = (0, 50, 100)
            else:
                primary_color = self.neon_purple
                secondary_color = self.neon_green
                fill_color = (50, 0, 100)

            # Convert landmarks to pixel coordinates
            pixel_landmarks = []
            for lm in landmarks:
                x = int(lm.x * w)
                y = int(lm.y * h)
                pixel_landmarks.append((x, y))

            # Smooth the coordinates
            smoothed_landmarks = self.smooth_landmarks(pixel_landmarks, hand_index)

            # Get hand contour
            contour = self.get_hand_contour(smoothed_landmarks)

            if len(contour) < 3:
                return frame  # Not enough points to draw polygon

            # Draw filled polygon with semi-transparent effect
            overlay = frame.copy()
            cv2.fillPoly(overlay, [contour], fill_color)
            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)

            # Draw neon outline (thicker for more visibility)
            cv2.polylines(frame, [contour], True, primary_color, 3)

            # Draw connections between landmarks (secondary color)
            connections = self.mp_hands.HAND_CONNECTIONS
            for connection in connections:
                start_idx, end_idx = connection
                if start_idx < len(smoothed_landmarks) and end_idx < len(smoothed_landmarks):
                    start = tuple(map(int, smoothed_landmarks[start_idx]))
                    end = tuple(map(int, smoothed_landmarks[end_idx]))
                    cv2.line(frame, start, end, secondary_color, 2)

            # Draw landmark points (primary color with larger dots)
            for point in smoothed_landmarks:
                point_int = tuple(map(int, point))
                cv2.circle(frame, point_int, 4, primary_color, -1)
                # Add white center for extra glow effect
                cv2.circle(frame, point_int, 2, (255, 255, 255), -1)

            # Single optimized glow layer for better performance
            neon_layer = np.zeros_like(frame)
            cv2.polylines(neon_layer, [contour], True, primary_color, 8)
            for connection in connections:
                start_idx, end_idx = connection
                if start_idx < len(smoothed_landmarks) and end_idx < len(smoothed_landmarks):
                    start = tuple(map(int, smoothed_landmarks[start_idx]))
                    end = tuple(map(int, smoothed_landmarks[end_idx]))
                    cv2.line(neon_layer, start, end, secondary_color, 8)

            neon_blur = cv2.GaussianBlur(neon_layer, (11, 11), 0)
            cv2.addWeighted(frame, 1.0, neon_blur, 0.5, 0, frame)

            return frame
        except Exception as e:
            print(f"Error in draw_neon_frame: {e}")
            return frame

    def calculate_ball_position(self, hand_landmarks_list):
        """Calculate ball position based on hand gestures."""
        if len(hand_landmarks_list) < 2:
            return None

        # Get palm centers using multiple landmarks for better accuracy
        h, w = 640, 480  # Frame dimensions

        # Calculate hand center using palm landmarks (0, 5, 9, 13, 17 - wrist and finger bases)
        hand1_points = []
        for idx in [0, 5, 9, 13, 17]:
            if idx < len(hand_landmarks_list[0].landmark):
                hand1_points.append((int(hand_landmarks_list[0].landmark[idx].x * w),
                                   int(hand_landmarks_list[0].landmark[idx].y * h)))

        hand2_points = []
        for idx in [0, 5, 9, 13, 17]:
            if idx < len(hand_landmarks_list[1].landmark):
                hand2_points.append((int(hand_landmarks_list[1].landmark[idx].x * w),
                                   int(hand_landmarks_list[1].landmark[idx].y * h)))

        # Calculate center of each hand
        if hand1_points and hand2_points:
            hand1_center = (sum(p[0] for p in hand1_points) // len(hand1_points),
                           sum(p[1] for p in hand1_points) // len(hand1_points))
            hand2_center = (sum(p[0] for p in hand2_points) // len(hand2_points),
                           sum(p[1] for p in hand2_points) // len(hand2_points))
        else:
            # Fallback to wrist only
            hand1_center = (int(hand_landmarks_list[0].landmark[0].x * w),
                           int(hand_landmarks_list[0].landmark[0].y * h))
            hand2_center = (int(hand_landmarks_list[1].landmark[0].x * w),
                           int(hand_landmarks_list[1].landmark[0].y * h))

        # Calculate exact midpoint between hands
        midpoint_x = (hand1_center[0] + hand2_center[0]) // 2
        midpoint_y = (hand1_center[1] + hand2_center[1]) // 2

        # Calculate distance between hands to adjust ball size
        distance = ((hand1_center[0] - hand2_center[0])**2 +
                    (hand1_center[1] - hand2_center[1])**2)**0.5

        # Adjust ball radius based on hand distance (pinch gesture)
        target_radius = int(distance / 4)
        target_radius = max(15, min(60, target_radius))  # Clamp between 15 and 60

        # Smooth radius transition
        if self.ball_radius is None:
            self.ball_radius = target_radius
        else:
            self.ball_radius = int(0.7 * self.ball_radius + 0.3 * target_radius)

        # Check for pinch gesture (both hands close together) to change color
        if distance < 100:  # Hands are close
            self.color_change_timer += 1
            if self.color_change_timer > 30:  # 30 frames of close hands
                self.color_index = (self.color_index + 1) % len(self.ball_colors)
                self.ball_color = self.ball_colors[self.color_index]
                self.color_change_timer = 0
        else:
            self.color_change_timer = 0

        return (midpoint_x, midpoint_y)

    def draw_neon_ball(self, frame, position):
        """Draw a glowing neon ball at the specified position."""
        try:
            if position is None:
                return frame

            x, y = position
            radius = self.ball_radius

            # Optimized glow effect (2 layers instead of 3)
            # Outer glow
            glow_radius = radius + 20
            glow_layer = np.zeros_like(frame)
            cv2.circle(glow_layer, (x, y), glow_radius, self.ball_color, -1)
            glow_blur = cv2.GaussianBlur(glow_layer, (31, 31), 0)
            cv2.addWeighted(frame, 1.0, glow_blur, 0.3, 0, frame)

            # Inner glow
            glow_radius = radius + 10
            glow_layer = np.zeros_like(frame)
            cv2.circle(glow_layer, (x, y), glow_radius, self.ball_color, -1)
            glow_blur = cv2.GaussianBlur(glow_layer, (15, 15), 0)
            cv2.addWeighted(frame, 1.0, glow_blur, 0.2, 0, frame)

            # Main ball
            cv2.circle(frame, (x, y), radius, self.ball_color, -1)

            # Inner highlight (white center for 3D effect)
            highlight_radius = radius // 3
            cv2.circle(frame, (x - radius//4, y - radius//4), highlight_radius, (255, 255, 255), -1)

            # Bright rim
            cv2.circle(frame, (x, y), radius, (255, 255, 255), 2)

            return frame
        except Exception as e:
            print(f"Error in draw_neon_ball: {e}")
            return frame

    def smooth_face_landmarks(self, landmarks):
        """Apply Exponential Moving Average (EMA) to smooth face coordinates."""
        if self.prev_face_landmarks is None:
            self.prev_face_landmarks = landmarks
            return landmarks

        smoothed = []
        for i, (curr, prev) in enumerate(zip(landmarks, self.prev_face_landmarks)):
            smoothed_x = int(self.alpha * curr[0] + (1 - self.alpha) * prev[0])
            smoothed_y = int(self.alpha * curr[1] + (1 - self.alpha) * prev[1])
            smoothed.append((smoothed_x, smoothed_y))

        self.prev_face_landmarks = smoothed
        return smoothed

    def draw_neon_face(self, frame, face_landmarks):
        """Draw a realistic neon human face effect using MediaPipe Face Mesh."""
        try:
            h, w = frame.shape[:2]

            # Convert landmarks to pixel coordinates
            landmarks = []
            for lm in face_landmarks.landmark:
                x = int(lm.x * w)
                y = int(lm.y * h)
                landmarks.append((x, y))

            # Apply smoothing to face landmarks
            landmarks = self.smooth_face_landmarks(landmarks)

            # Accurate facial landmark indices from MediaPipe Face Mesh (478 landmarks)
            # Face oval/boundary (more complete outline)
            face_oval = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]

            # Left eyebrow (corrected indices)
            left_eyebrow = [46, 53, 52, 51, 48, 115, 131, 134, 102, 49, 220, 305]

            # Right eyebrow (corrected indices)
            right_eyebrow = [276, 283, 282, 295, 285, 336, 296, 334, 293, 300, 344, 220]

            # Left eye (complete eye contour with iris)
            left_eye = [33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7]
            left_iris = [468, 469, 470, 471, 472]

            # Right eye (complete eye contour with iris)
            right_eye = [263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390, 249]
            right_iris = [473, 474, 475, 476, 477]

            # Outer lip (corrected order)
            outer_lip = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]

            # Inner lip (corrected order)
            inner_lip = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95]

            # Nose (more accurate bridge and nostrils)
            nose_bridge = [1, 2, 98, 327, 326]
            nose_tip = [4, 45, 51, 275, 281]
            nose_left = [31, 32, 33, 41, 42, 63, 66, 67]
            nose_right = [261, 262, 263, 271, 272, 293, 296, 297]

            # Forehead (top of face)
            forehead = [10, 109, 67, 103, 54, 21, 162, 127, 234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454, 356, 389, 251, 284, 332, 297, 338]

            # Neon colors for realistic human face
            face_color = (0, 255, 200)  # Cyan-green for face outline
            face_fill = (0, 40, 35)  # Dark fill
            eyebrow_color = (255, 120, 220)  # Pink-purple for eyebrows
            eye_color = (0, 220, 255)  # Bright blue for eyes
            eye_fill = (0, 60, 90)  # Dark eye fill
            iris_color = (100, 150, 255)  # Blue iris
            lip_color = (255, 80, 80)  # Red for lips
            lip_fill = (60, 25, 25)  # Dark lip fill
            nose_color = (220, 220, 255)  # Light blue-white for nose
            forehead_color = (0, 200, 180)  # Slightly different for forehead

            # Draw face outline (base layer)
            face_contour = [landmarks[i] for i in face_oval if i < len(landmarks)]
            if len(face_contour) > 2:
                face_contour = np.array(face_contour, dtype=np.int32)
                # Semi-transparent fill
                overlay = frame.copy()
                cv2.fillPoly(overlay, [face_contour], face_fill)
                cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
                # Draw outline
                cv2.polylines(frame, [face_contour], True, face_color, 2)

            # Draw forehead area
            forehead_points = [landmarks[i] for i in forehead if i < len(landmarks)]
            if len(forehead_points) > 2:
                forehead_points = np.array(forehead_points, dtype=np.int32)
                overlay = frame.copy()
                cv2.fillPoly(overlay, [forehead_points], (0, 30, 25))
                cv2.addWeighted(overlay, 0.2, frame, 0.8, 0, frame)

            # Draw eyebrows with better shape
            for eyebrow_indices in [left_eyebrow, right_eyebrow]:
                eyebrow_points = [landmarks[i] for i in eyebrow_indices if i < len(landmarks)]
                if len(eyebrow_points) > 1:
                    eyebrow_points_np = np.array(eyebrow_points, dtype=np.int32)
                    # Fill eyebrow with gradient effect
                    if len(eyebrow_points) >= 3:
                        overlay = frame.copy()
                        cv2.fillPoly(overlay, [eyebrow_points_np], (90, 35, 70))
                        cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
                    # Draw smooth outline using polynomial curve approximation
                    if len(eyebrow_points) >= 3:
                        eyebrow_smooth = cv2.approxPolyDP(eyebrow_points_np, epsilon=2, closed=False)
                        if len(eyebrow_smooth) >= 2:
                            for i in range(len(eyebrow_smooth) - 1):
                                pt1 = tuple(eyebrow_smooth[i][0].tolist())
                                pt2 = tuple(eyebrow_smooth[i+1][0].tolist())
                                cv2.line(frame, pt1, pt2, eyebrow_color, 3)

            # Draw eyes with iris tracking
            for eye_indices, iris_indices in [(left_eye, left_iris), (right_eye, right_iris)]:
                eye_contour = [landmarks[i] for i in eye_indices if i < len(landmarks)]
                if len(eye_contour) > 2:
                    eye_contour = np.array(eye_contour, dtype=np.int32)
                    # Fill eye with dark color
                    overlay = frame.copy()
                    cv2.fillPoly(overlay, [eye_contour], eye_fill)
                    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
                    # Draw eye outline
                    cv2.polylines(frame, [eye_contour], True, eye_color, 2)

                    # Calculate eye center more accurately
                    eye_center = np.mean(eye_contour, axis=0).astype(int)

                    # Draw iris if available
                    iris_points = [landmarks[i] for i in iris_indices if i < len(landmarks)]
                    if len(iris_points) >= 3:
                        iris_center = np.mean(iris_points, axis=0).astype(int)
                        iris_radius = int(np.mean([np.linalg.norm(np.array(p) - iris_center) for p in iris_points]))
                        # Draw iris
                        cv2.circle(frame, tuple(iris_center), iris_radius, iris_color, -1)
                        # Draw pupil
                        cv2.circle(frame, tuple(iris_center), iris_radius // 2, (0, 0, 0), -1)
                        # Add highlight
                        cv2.circle(frame, tuple(iris_center - np.array([iris_radius//3, iris_radius//3])), iris_radius // 4, (255, 255, 255), -1)
                    else:
                        # Fallback: simple eye whites and pupil
                        cv2.circle(frame, tuple(eye_center), 10, (255, 255, 255), -1)
                        cv2.circle(frame, tuple(eye_center), 5, (0, 0, 0), -1)

            # Draw nose with better structure
            # Bridge
            bridge_points = [landmarks[i] for i in nose_bridge if i < len(landmarks)]
            if len(bridge_points) > 1:
                for i in range(len(bridge_points) - 1):
                    cv2.line(frame, bridge_points[i], bridge_points[i+1], nose_color, 2)

            # Tip
            tip_points = [landmarks[i] for i in nose_tip if i < len(landmarks)]
            if len(tip_points) > 1:
                for i in range(len(tip_points) - 1):
                    cv2.line(frame, tip_points[i], tip_points[i+1], nose_color, 2)

            # Left nostril
            left_nostril = [landmarks[i] for i in nose_left if i < len(landmarks)]
            if len(left_nostril) > 1:
                for i in range(len(left_nostril) - 1):
                    cv2.line(frame, left_nostril[i], left_nostril[i+1], nose_color, 2)

            # Right nostril
            right_nostril = [landmarks[i] for i in nose_right if i < len(landmarks)]
            if len(right_nostril) > 1:
                for i in range(len(right_nostril) - 1):
                    cv2.line(frame, right_nostril[i], right_nostril[i+1], nose_color, 2)

            # Draw lips with better shape
            for lip_indices, lip_fill_color in [(outer_lip, lip_fill), (inner_lip, (80, 30, 30))]:
                lip_contour = [landmarks[i] for i in lip_indices if i < len(landmarks)]
                if len(lip_contour) > 2:
                    lip_contour = np.array(lip_contour, dtype=np.int32)
                    # Semi-transparent fill
                    overlay = frame.copy()
                    cv2.fillPoly(overlay, [lip_contour], lip_fill_color)
                    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)
                    # Draw outline
                    cv2.polylines(frame, [lip_contour], True, lip_color, 2)

            # Enhanced glow effect for face features
            glow_layer = np.zeros_like(frame)
            if len(face_contour) > 2:
                cv2.polylines(glow_layer, [face_contour], True, face_color, 5)
            for eye_indices in [left_eye, right_eye]:
                eye_contour = [landmarks[i] for i in eye_indices if i < len(landmarks)]
                if len(eye_contour) > 2:
                    eye_contour = np.array(eye_contour, dtype=np.int32)
                    cv2.polylines(glow_layer, [eye_contour], True, eye_color, 4)
            for lip_indices in [outer_lip]:
                lip_contour = [landmarks[i] for i in lip_indices if i < len(landmarks)]
                if len(lip_contour) > 2:
                    lip_contour = np.array(lip_contour, dtype=np.int32)
                    cv2.polylines(glow_layer, [lip_contour], True, lip_color, 4)
            for eyebrow_indices in [left_eyebrow, right_eyebrow]:
                eyebrow_points = [landmarks[i] for i in eyebrow_indices if i < len(landmarks)]
                if len(eyebrow_points) > 1:
                    eyebrow_points_np = np.array(eyebrow_points, dtype=np.int32)
                    if len(eyebrow_points) >= 3:
                        eyebrow_smooth = cv2.approxPolyDP(eyebrow_points_np, epsilon=2, closed=False)
                        if len(eyebrow_smooth) >= 2:
                            for i in range(len(eyebrow_smooth) - 1):
                                pt1 = tuple(eyebrow_smooth[i][0].tolist())
                                pt2 = tuple(eyebrow_smooth[i+1][0].tolist())
                                cv2.line(glow_layer, pt1, pt2, eyebrow_color, 4)

            glow_blur = cv2.GaussianBlur(glow_layer, (15, 15), 0)
            cv2.addWeighted(frame, 1.0, glow_blur, 0.35, 0, frame)

            return frame
        except Exception as e:
            print(f"Error in draw_neon_face: {e}")
            return frame

    def draw_fps(self, frame):
        """Display FPS on frame."""
        curr_time = time.time()
        self.fps = 1 / (curr_time - self.prev_time) if self.prev_time > 0 else 0
        self.prev_time = curr_time

        cv2.putText(frame, f"FPS: {int(self.fps)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    def run(self):
        """Main loop for hand tracking and neon frame display."""
        print("Starting camera processing...", flush=True)
        sys.stdout.flush()
        print("Controls:", flush=True)
        sys.stdout.flush()
        print("- Face appears as realistic neon human face", flush=True)
        print("- Show 1 hand: Neon frame around hand", flush=True)
        print("- Show 2 hands: Neon frames + ball between hands", flush=True)
        print("- Move hands apart: Ball grows larger", flush=True)
        print("- Move hands close: Ball shrinks", flush=True)
        print("- Pinch hands together: Change ball color", flush=True)
        sys.stdout.flush()

        while True:
            try:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to capture frame")
                    break

                # Flip frame horizontally for mirror effect
                frame = cv2.flip(frame, 1)

                # Convert BGR to RGB for MediaPipe
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                # Process frame with MediaPipe Face Mesh (for skull effect)
                face_results = self.face_mesh.process(rgb_frame)

                # Process frame with MediaPipe Hands
                hand_results = self.hands.process(rgb_frame)

                # Create dark background
                dark_frame = np.zeros_like(frame)

                # Draw neon face on face
                if face_results.multi_face_landmarks:
                    for face_landmarks in face_results.multi_face_landmarks[:1]:  # Only first face
                        dark_frame = self.draw_neon_face(dark_frame, face_landmarks)

                # Draw neon frames on hands
                if hand_results.multi_hand_landmarks:
                    # Draw neon frame for all detected hands (up to 2)
                    for idx, hand_landmarks in enumerate(hand_results.multi_hand_landmarks[:2]):
                        dark_frame = self.draw_neon_frame(dark_frame, hand_landmarks.landmark, idx)

                    # If both hands detected, calculate and draw ball
                    if len(hand_results.multi_hand_landmarks) >= 2:
                        ball_pos = self.calculate_ball_position(hand_results.multi_hand_landmarks)
                        dark_frame = self.draw_neon_ball(dark_frame, ball_pos)
                else:
                    # No hand detected - show instruction
                    cv2.putText(dark_frame, "Show your hand(s)", (180, 240),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.neon_cyan, 2)

                # Display FPS
                self.draw_fps(dark_frame)

                # Share frame with web server
                with self.frame_lock:
                    self.current_frame = dark_frame.copy()

            except Exception as e:
                print(f"Error in main loop: {e}")
                continue

        # Cleanup
        self.cap.release()
        with self.frame_lock:
            self.current_frame = None
        print("Application closed")


if __name__ == "__main__":
    print("Creating NeonHandFrame app...", flush=True)
    sys.stdout.flush()
    app = NeonHandFrame()

    print("Creating VideoStreamingServer...", flush=True)
    sys.stdout.flush()
    # Create a custom HTTP server that can access the app's frames
    class VideoStreamingServer(HTTPServer):
        def __init__(self, *args, **kwargs):
            self.app = kwargs.pop('app')
            super().__init__(*args, **kwargs)

        def get_frame(self):
            with self.app.frame_lock:
                if self.app.current_frame is not None:
                    return self.app.current_frame.copy()
            return None

    print("Starting web server...", flush=True)
    sys.stdout.flush()
    # Start web server in a separate thread
    server = VideoStreamingServer(('localhost', 8081), StreamHandler, app=app)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    print("=" * 60, flush=True)
    print("Web server started at http://localhost:8081", flush=True)
    print("Open this URL in your browser to view the camera feed", flush=True)
    print("=" * 60, flush=True)
    sys.stdout.flush()

    print("Starting main loop...", flush=True)
    sys.stdout.flush()
    app.run()
