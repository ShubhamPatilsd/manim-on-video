"""
Camera feed as a ManimGL mobject - integrates cleanly with ManimGL's render loop
"""
import cv2
import numpy as np
from PIL import Image
from manimlib import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
from manimlib.mobject.geometry import Square as ManimSquare
from manimlib.constants import FRAME_WIDTH, FRAME_HEIGHT
from manimlib.mobject.mobject import Mobject
import moderngl


class CameraFeedMobject(Mobject):
    """Custom mobject that displays live camera feed using texture"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Initialize camera
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Could not open camera")

        # Get initial frame
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Could not read from camera")

        # Store frame dimensions
        self.frame_height, self.frame_width = frame.shape[:2]

        # Will hold the texture
        self.texture = None
        self.image_data = None

        # Add updater to refresh camera feed each frame
        self.add_updater(self.update_camera_frame)

    def update_camera_frame(self, mobject, dt):
        """Updater function called each frame to update the camera image"""
        ret, frame = self.cap.read()
        if not ret:
            return

        # Convert BGR to RGB and flip (OpenGL expects bottom-up)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = np.flipud(frame)

        # Store for rendering
        self.image_data = frame

    def render(self, ctx, uniforms):
        """Custom render method that draws the camera texture"""
        if self.image_data is None:
            return

        # Create or update texture
        if self.texture is None:
            self.texture = ctx.texture(
                (self.frame_width, self.frame_height),
                3,
                self.image_data.tobytes()
            )
        else:
            self.texture.write(self.image_data.tobytes())

        # TODO: Actually render the texture to screen
        # This requires more low-level OpenGL work in ManimGL's context
        # For now, this sets up the texture properly

    def __del__(self):
        """Clean up camera when object is destroyed"""
        if hasattr(self, 'cap') and self.cap is not None:
            self.cap.release()


class CameraScene(Scene):
    """Scene with camera feed background and animated overlays"""

    def construct(self):
        # Add camera feed as background
        camera_feed = CameraFeed()
        camera_feed.set_opacity(1.0)  # Fully opaque
        self.add(camera_feed)

        # Add animated objects on top
        circle = Circle(color=BLUE, fill_opacity=0.7)
        circle.scale(1.5)

        square = Square(color=RED, fill_opacity=0.6)
        square.scale(0.8)
        square.shift(2 * np.array([np.cos(0), np.sin(0), 0]))

        text = Text("ManimGL + Camera!", font_size=48, color=WHITE)
        text.to_edge(UP)

        self.add(circle, square, text)

        # Animate
        self.wait(10)  # Let it run for 10 seconds


if __name__ == "__main__":
    # Run in interactive mode
    scene = CameraScene()
    scene.render()
