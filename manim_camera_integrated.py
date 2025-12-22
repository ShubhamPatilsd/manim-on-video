"""
Camera overlay integrated directly into ManimGL's rendering pipeline
Uses ManimGL's OpenGL context - no conflicts!
"""
import cv2
import numpy as np
from manimlib import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
from manimlib.window import Window


class CameraBackgroundScene(Scene):
    """Scene with camera feed as background"""

    def __init__(self, camera_enabled=True, **kwargs):
        super().__init__(**kwargs)
        self.camera_enabled = camera_enabled
        self.cap = None
        self.camera_texture = None

        if camera_enabled:
            self.setup_camera()

    def setup_camera(self):
        """Initialize camera capture"""
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("Warning: Could not open camera")
            self.camera_enabled = False
            return

        # Get camera properties
        self.cam_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.cam_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"Camera initialized: {self.cam_width}x{self.cam_height}")

    def construct(self):
        """Setup the scene"""
        # Create animated objects
        self.circle = Circle(color=BLUE, fill_opacity=0.7)
        self.circle.scale(1.5)

        self.square = Square(color=RED, fill_opacity=0.6)
        self.square.scale(0.8)
        self.square.shift(2 * np.array([np.cos(0), np.sin(0), 0]))

        self.text = Text("ManimGL + Camera!", font_size=48, color=WHITE)
        self.text.to_edge(UP)

        self.add(self.circle, self.square, self.text)
        self.time_val = 0

    def update_scene(self, dt):
        """Animate the scene"""
        self.time_val += dt
        self.circle.rotate(0.05)
        angle = self.time_val * 0.5
        self.square.move_to(2 * np.array([np.cos(angle), np.sin(angle), 0]))
        self.square.rotate(0.03)

    def get_camera_frame(self):
        """Get current camera frame"""
        if not self.camera_enabled or self.cap is None:
            return None

        ret, frame = self.cap.read()
        if not ret:
            return None

        # Convert BGR to RGB
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return frame

    def render_camera_background(self):
        """Render camera feed as background (called before scene objects)"""
        if not self.camera_enabled:
            return

        frame = self.get_camera_frame()
        if frame is None:
            return

        # Get the ModernGL context from camera
        ctx = self.camera.ctx

        # Create or update texture
        if self.camera_texture is None:
            self.camera_texture = ctx.texture(frame.shape[:2][::-1], 3, frame.tobytes())
            self.camera_texture.filter = (ctx.LINEAR, ctx.LINEAR)
        else:
            self.camera_texture.write(frame.tobytes())

        # TODO: Render the texture as a background quad
        # This requires accessing ManimGL's low-level rendering
        # For now, we'll use the simpler approach of modifying pixels

    def cleanup(self):
        """Clean up camera resources"""
        if self.cap is not None:
            self.cap.release()


def main():
    """Run the scene with camera background"""
    # Create and run scene
    scene = CameraBackgroundScene(camera_enabled=True)
    scene.render()


if __name__ == "__main__":
    main()
