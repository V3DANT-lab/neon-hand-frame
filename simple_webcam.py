import cv2
import time
import threading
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
                <p style="color: #888; font-family: Arial, sans-serif;">Camera feed loading...</p>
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


class SimpleCamera:
    def __init__(self):
        print("Initializing camera...")
        self.current_frame = None
        self.frame_lock = threading.Lock()
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        print("Camera initialized")

    def run(self):
        print("Starting camera loop...")
        while True:
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.flip(frame, 1)
                # Add FPS counter
                cv2.putText(frame, "Camera Test", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                with self.frame_lock:
                    self.current_frame = frame.copy()
            time.sleep(0.033)


if __name__ == "__main__":
    app = SimpleCamera()

    class VideoStreamingServer(HTTPServer):
        def __init__(self, *args, **kwargs):
            self.app = kwargs.pop('app')
            super().__init__(*args, **kwargs)

        def get_frame(self):
            with self.app.frame_lock:
                if self.app.current_frame is not None:
                    return self.app.current_frame.copy()
            return None

    server = VideoStreamingServer(('localhost', 8080), StreamHandler, app=app)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    print("=" * 60)
    print("Web server started at http://localhost:8080")
    print("Open this URL in your browser to view the camera feed")
    print("=" * 60)

    app.run()
