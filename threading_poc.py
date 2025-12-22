"""
POC: Threading for smooth camera (60 FPS) + async ManimGL rendering
"""
import cv2
import numpy as np
from manimlib import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
import threading
import time


class SimpleScene(Scene):
    """Simple animated scene"""

    def construct(self):
        self.circle = Circle(color=BLUE, fill_opacity=0.7)
        self.circle.scale(1.5)
        self.square = Square(color=RED, fill_opacity=0.6)
        self.square.scale(0.8)
        self.text = Text("ManimGL", font_size=48, color=WHITE)
        self.text.to_edge(UP)
        self.add(self.circle, self.square, self.text)
        self.time_val = 0

    def update_animation(self, dt):
        self.time_val += dt
        self.circle.rotate(0.05)
        angle = self.time_val * 0.5
        self.square.move_to(2 * np.array([np.cos(angle), np.sin(angle), 0]))
        self.square.rotate(0.03)


class SharedState:
    """Thread-safe shared state"""

    def __init__(self):
        self.lock = threading.Lock()
        self.manim_frame = None
        self.manim_alpha = None
        self.running = True
        self.manim_fps = 0
        self.camera_fps = 0


def manim_render_thread(shared_state, width, height):
    """Background thread: Render ManimGL frames"""
    print("[Manim Thread] Starting...")

    scene = SimpleScene()
    scene.construct()

    frame_times = []

    while shared_state.running:
        frame_start = time.time()

        # Update and render
        scene.update_animation(1/60)
        scene.camera.capture(*scene.mobjects)
        frame_pil = scene.camera.get_image()
        frame = np.array(frame_pil)

        # Resize and process
        if frame.shape[:2] != (height, width):
            frame = cv2.resize(frame, (width, height))

        if frame.shape[2] == 4:  # RGBA
            frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB)

        # Create alpha (fully opaque for bright areas, transparent for dark)
        gray = np.mean(frame, axis=2)
        alpha = np.clip((gray - 5) * 3, 0, 255).astype(np.uint8)

        # Convert to BGR
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # Update shared state
        with shared_state.lock:
            shared_state.manim_frame = frame_bgr
            shared_state.manim_alpha = alpha

        # Calculate FPS
        frame_end = time.time()
        frame_time = frame_end - frame_start
        frame_times.append(frame_time)
        if len(frame_times) > 30:
            frame_times.pop(0)
        shared_state.manim_fps = 1.0 / (sum(frame_times) / len(frame_times))

    print("[Manim Thread] Stopped")


def main():
    """Main thread: Camera at 60 FPS"""
    # Setup camera
    cap = cv2.VideoCapture(0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"Camera: {width}x{height}")

    # Shared state
    shared = SharedState()

    # Start Manim thread
    manim_thread = threading.Thread(
        target=manim_render_thread,
        args=(shared, width, height),
        daemon=True
    )
    manim_thread.start()
    print("[Main Thread] Started Manim background thread")

    # Window
    cv2.namedWindow("Threading POC", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Threading POC", 1280, 720)

    print("\nPress 's' to toggle overlay, 'q' to quit\n")

    show_overlay = True
    frame_times = []

    while True:
        frame_start = time.time()

        # CAMERA CAPTURE (Main thread - should be fast!)
        ret, camera_frame = cap.read()
        if not ret:
            break

        # OVERLAY (use latest Manim frame if available)
        if show_overlay:
            with shared.lock:
                manim_frame = shared.manim_frame
                manim_alpha = shared.manim_alpha

            if manim_frame is not None:
                # Blend
                alpha_float = manim_alpha.astype(float) / 255.0
                alpha_float = np.stack([alpha_float] * 3, axis=2)
                display_frame = (camera_frame * (1 - alpha_float) + manim_frame * alpha_float).astype(np.uint8)
            else:
                display_frame = camera_frame
        else:
            display_frame = camera_frame

        # Calculate camera FPS
        frame_end = time.time()
        frame_time = frame_end - frame_start
        frame_times.append(frame_time)
        if len(frame_times) > 30:
            frame_times.pop(0)
        camera_fps = 1.0 / (sum(frame_times) / len(frame_times))

        # Draw FPS info
        cv2.putText(display_frame, f"Camera FPS: {camera_fps:.1f}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(display_frame, f"Manim FPS: {shared.manim_fps:.1f}", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.putText(display_frame, f"Overlay: {'ON' if show_overlay else 'OFF'}", (10, 110),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # Display
        cv2.imshow("Threading POC", display_frame)

        # Keys
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            show_overlay = not show_overlay

    shared.running = False
    cap.release()
    cv2.destroyAllWindows()
    print("\nShutting down...")


if __name__ == "__main__":
    main()
