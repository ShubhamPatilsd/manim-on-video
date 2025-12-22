"""
Test script to verify Manim scenes render correctly
"""
from manim import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
import numpy as np


class TestScene(Scene):
    def construct(self):
        # Create animated shapes
        circle = Circle(color=BLUE, fill_opacity=0.7)
        circle.scale(1.5)

        square = Square(color=RED, fill_opacity=0.6)
        square.scale(0.8)
        square.shift(2 * np.array([np.cos(0), np.sin(0), 0]))

        text = Text("Manim + Camera", font_size=48, color=WHITE)
        text.to_edge(UP)

        # Add objects
        self.add(circle, square, text)
        self.wait(1)


if __name__ == "__main__":
    # Render the scene
    from manim import config
    config.quality = "low_quality"  # Fast render for testing
    config.preview = True  # Open the video after rendering

    scene = TestScene()
    scene.render()

    print("✓ Scene rendered successfully!")
    print("Check the media/videos folder for the output")
