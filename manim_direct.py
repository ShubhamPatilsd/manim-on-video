"""
Direct ManimGL to OpenCV window - maximum performance
"""
import cv2
import numpy as np
from manimlib import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
import time


class TestScene(Scene):
    """Simple test scene"""

    def construct(self):
        # Create shapes
        self.circle = Circle(color=BLUE, fill_opacity=0.7)
        self.circle.scale(1.5)

        self.square = Square(color=RED, fill_opacity=0.6)
        self.square.scale(0.8)
        self.square.shift(2 * np.array([np.cos(0), np.sin(0), 0]))

        self.text = Text("ManimGL Direct", font_size=48, color=WHITE)
        self.text.to_edge(UP)

        # Add to scene
        self.add(self.circle, self.square, self.text)
        self.time_val = 0

    def update_scene(self, dt):
        """Animate the scene"""
        self.time_val += dt
        self.circle.rotate(0.05)

        # Orbit square
        angle = self.time_val * 0.5
        self.square.move_to(2 * np.array([np.cos(angle), np.sin(angle), 0]))
        self.square.rotate(0.03)


def main():
    # Setup camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera")
        return

    cam_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    cam_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"Camera resolution: {cam_width}x{cam_height}")

    # Create scene
    scene = TestScene()
    scene.construct()

    # Create window
    cv2.namedWindow("ManimGL + Camera", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("ManimGL + Camera", 1280, 720)

    print("Press 'q' to exit")
    print("Press 's' to toggle overlay")

    frame_times = []
    show_overlay = True

    while True:
        frame_start = time.time()

        # Capture camera frame
        ret, camera_frame = cap.read()
        if not ret:
            print("Error: Could not read camera frame")
            break

        if show_overlay:
            # Update scene
            scene.update_scene(1/60)

            # Force camera to capture the mobjects
            scene.camera.capture(*scene.mobjects)

            # Get frame from ManimGL camera (returns PIL Image)
            frame_pil = scene.camera.get_image()

            # Convert PIL Image to numpy array
            manim_frame = np.array(frame_pil)

            # Resize to match camera resolution
            if manim_frame.shape[:2] != (cam_height, cam_width):
                manim_frame = cv2.resize(manim_frame, (cam_width, cam_height))

            # Create alpha channel based on brightness (dark = transparent)
            gray = np.mean(manim_frame, axis=2)
            alpha = np.clip((gray - 5) * 3, 0, 200).astype(np.uint8)

            # Convert RGB to BGR
            manim_bgr = cv2.cvtColor(manim_frame, cv2.COLOR_RGB2BGR)

            # Blend with camera
            alpha_float = alpha.astype(float) / 255.0
            alpha_float = np.stack([alpha_float] * 3, axis=2)
            display_frame = (camera_frame * (1 - alpha_float) + manim_bgr * alpha_float).astype(np.uint8)
        else:
            display_frame = camera_frame

        # Calculate FPS
        frame_end = time.time()
        frame_time = frame_end - frame_start
        frame_times.append(frame_time)
        if len(frame_times) > 30:
            frame_times.pop(0)
        fps = 1.0 / (sum(frame_times) / len(frame_times))

        # Draw FPS
        cv2.putText(display_frame, f"FPS: {fps:.1f}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Display
        cv2.imshow("ManimGL + Camera", display_frame)

        # Handle keys
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            show_overlay = not show_overlay
            print(f"Overlay: {'ON' if show_overlay else 'OFF'}")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
