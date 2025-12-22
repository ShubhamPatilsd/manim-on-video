import cv2
import numpy as np
from manimlib import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
import tempfile
import os
import threading


class RealtimeManimScene(Scene):
    """A Manim scene for real-time rendering"""

    def construct(self):
        # Create animated shapes
        self.circle = Circle(color=BLUE, fill_opacity=0.7)
        self.circle.scale(1.5)

        self.square = Square(color=RED, fill_opacity=0.6)
        self.square.scale(0.8)
        self.square.shift(2 * np.array([np.cos(0), np.sin(0), 0]))

        self.text = Text("Manim + Camera", font_size=48, color=WHITE)
        self.text.to_edge(UP)

        # Add objects without animation for static rendering
        self.add(self.circle, self.square, self.text)

    def update_scene(self, dt):
        """Update the scene for animation"""
        # Rotate circle
        self.circle.rotate(0.02)
        # Orbit square around center
        angle = self.time * 0.5
        self.square.move_to(2 * np.array([np.cos(angle), np.sin(angle), 0]))
        self.square.rotate(0.03)


class ManimCameraApp:
    """Application that overlays Manim animations on camera feed"""

    def __init__(self):
        self.cap = None
        self.manim_scene = None
        self.running = False
        self.manim_frame = None
        self.lock = threading.Lock()
        self.fps = 0
        self.frame_times = []

    def setup_camera(self):
        """Initialize camera capture"""
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Could not open camera")

        # Get camera dimensions
        self.cam_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.cam_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"Camera resolution: {self.cam_width}x{self.cam_height}")

    def setup_manim(self):
        """Initialize ManimGL scene"""
        try:
            # ManimGL Scene - OpenGL accelerated!
            self.manim_scene = RealtimeManimScene()
            # Manually call construct to set up the scene
            self.manim_scene.construct()
            self.frame_count = 0
            print("ManimGL scene initialized (OpenGL accelerated)")
        except Exception as e:
            print(f"Error initializing ManimGL: {e}")
            import traceback
            traceback.print_exc()
            print("Running without Manim overlay")
            self.manim_scene = None

    def get_manim_frame(self):
        """Get the current Manim frame as a numpy array"""
        if self.manim_scene is None:
            return None

        try:
            # Update the scene time at 60 FPS
            if hasattr(self.manim_scene, 'update_scene'):
                self.manim_scene.update_scene(1/60)

            # Get frame from ManimGL camera (OpenGL accelerated!)
            frame = self.manim_scene.camera.get_image()

            # Resize frame to match camera if needed
            if frame.shape[:2] != (self.cam_height, self.cam_width):
                frame = cv2.resize(frame, (self.cam_width, self.cam_height))

            # Debug: print frame info on first frame
            if self.frame_count == 0:
                print(f"Manim frame shape: {frame.shape}, dtype: {frame.dtype}")
                print(f"Manim frame min: {frame.min()}, max: {frame.max()}")
                print(f"Manim frame mean: {frame.mean()}")

                # Save the raw frame to see what Manim is producing
                cv2.imwrite("debug_manim_frame.png", cv2.cvtColor(frame[:,:,:3], cv2.COLOR_RGB2BGR))
                print("Saved debug_manim_frame.png - check this file!")

            # Convert to uint8 if needed
            if frame.dtype != np.uint8:
                frame = (frame * 255).astype(np.uint8) if frame.max() <= 1.0 else frame.astype(np.uint8)

            # Handle both RGB and RGBA frames
            if len(frame.shape) == 3:
                if frame.shape[2] == 4:
                    # Frame already has alpha, but we need to replace it
                    # Extract RGB only
                    rgb = frame[:, :, :3]
                elif frame.shape[2] == 3:
                    rgb = frame
                else:
                    return None

                # Create alpha channel based on brightness
                # Make black areas (background) transparent, keep colored areas visible
                gray = np.mean(rgb, axis=2)

                # Debug on first frame
                if self.frame_count == 0:
                    print(f"Gray values - min: {gray.min()}, max: {gray.max()}, mean: {gray.mean()}")
                    print(f"Non-black pixels (>10): {np.count_nonzero(gray > 10)}")

                alpha = np.clip((gray - 5) * 3, 0, 200).astype(np.uint8)

                if self.frame_count == 0:
                    print(f"Calculated alpha - min: {alpha.min()}, max: {alpha.max()}, mean: {alpha.mean()}")
                    print(f"Visible pixels (alpha > 50): {np.count_nonzero(alpha > 50)}")

                # Combine RGB with our new alpha
                frame = np.dstack([rgb, alpha])

            self.frame_count += 1
            return frame

        except Exception as e:
            print(f"Error getting Manim frame: {e}")
            import traceback
            traceback.print_exc()
            return None

    def overlay_frames(self, camera_frame, manim_frame):
        """Overlay Manim frame on camera frame with transparency"""
        if manim_frame is None:
            return camera_frame

        # Manim frame is RGBA format (RGB + alpha channel)
        if len(manim_frame.shape) == 3 and manim_frame.shape[2] == 4:
            # Split RGBA into RGB and alpha
            rgb = manim_frame[:, :, :3]
            alpha = manim_frame[:, :, 3]

            # Debug: print alpha info on first overlay
            if not hasattr(self, '_overlay_debug_done'):
                print(f"Alpha channel - min: {alpha.min()}, max: {alpha.max()}, mean: {alpha.mean()}")
                print(f"Non-zero alpha pixels: {np.count_nonzero(alpha)}")
                self._overlay_debug_done = True

            # Convert RGB to BGR for OpenCV
            manim_bgr = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2BGR)

            # Normalize alpha to 0-1 range
            alpha_float = alpha.astype(float) / 255.0
            alpha_float = np.stack([alpha_float] * 3, axis=2)

            # Blend frames
            blended = (camera_frame * (1 - alpha_float) + manim_bgr * alpha_float).astype(np.uint8)
            return blended

        return camera_frame

    def run(self):
        """Main application loop"""
        self.setup_camera()
        self.setup_manim()

        cv2.namedWindow("Manim Camera", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("Manim Camera", 1280, 720)  # Reasonable window size

        print("Press 'q' or 'ESC' to exit")
        print("Press 's' to toggle Manim overlay")

        show_overlay = True
        self.running = True
        import time

        try:
            while self.running:
                frame_start = time.time()

                ret, camera_frame = self.cap.read()

                if not ret:
                    print("Error: Could not read frame")
                    break

                # Get Manim overlay
                if show_overlay and self.manim_scene:
                    manim_frame = self.get_manim_frame()
                    display_frame = self.overlay_frames(camera_frame, manim_frame)
                else:
                    display_frame = camera_frame

                # Calculate and display FPS
                frame_end = time.time()
                frame_time = frame_end - frame_start
                self.frame_times.append(frame_time)
                if len(self.frame_times) > 30:
                    self.frame_times.pop(0)
                avg_frame_time = sum(self.frame_times) / len(self.frame_times)
                fps = 1.0 / avg_frame_time if avg_frame_time > 0 else 0

                # Draw FPS on frame
                cv2.putText(display_frame, f"FPS: {fps:.1f}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                # Display
                cv2.imshow("Manim Camera", display_frame)

                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # q or ESC
                    break
                elif key == ord('s'):  # Toggle overlay
                    show_overlay = not show_overlay
                    print(f"Overlay: {'ON' if show_overlay else 'OFF'}")

        finally:
            self.cleanup()

    def cleanup(self):
        """Clean up resources"""
        self.running = False
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        print("Cleanup complete")


def main():
    app = ManimCameraApp()
    app.run()


if __name__ == "__main__":
    main()
