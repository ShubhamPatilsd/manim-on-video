"""
Example Manim scenes that can be overlaid on camera feed.
Import these into main.py to use different animations.
"""

import numpy as np
from manim import Scene, Circle, Square, Text, VGroup, Tex
from manim import BLUE, RED, GREEN, YELLOW, PURPLE, WHITE, PINK, ORANGE
from manim import UP, DOWN, LEFT, RIGHT, PI, TAU


class BouncingBalls(Scene):
    """Multiple balls bouncing around the screen"""

    def construct(self):
        self.balls = VGroup()
        colors = [RED, GREEN, BLUE, YELLOW, PURPLE]

        for i, color in enumerate(colors):
            ball = Circle(radius=0.3, color=color, fill_opacity=0.8)
            ball.shift(np.random.uniform(-3, 3) * RIGHT + np.random.uniform(-2, 2) * UP)
            # Store velocity as an attribute
            ball.velocity = np.random.uniform(-0.2, 0.2, 3)
            self.balls.add(ball)

        self.add(self.balls)

    def update_scene(self, dt):
        """Bounce the balls around"""
        for ball in self.balls:
            # Update position
            ball.shift(ball.velocity)

            # Bounce off edges
            pos = ball.get_center()
            if abs(pos[0]) > 6:
                ball.velocity[0] *= -1
            if abs(pos[1]) > 3.5:
                ball.velocity[1] *= -1


class SpinningShapes(Scene):
    """Geometric shapes spinning in formation"""

    def construct(self):
        self.shapes = VGroup()
        self.time_tracker = 0
        n = 6
        radius = 2.5

        for i in range(n):
            angle = i * TAU / n
            if i % 2 == 0:
                shape = Square(side_length=0.5, color=BLUE, fill_opacity=0.7)
            else:
                shape = Circle(radius=0.25, color=PINK, fill_opacity=0.7)

            pos = radius * np.array([np.cos(angle), np.sin(angle), 0])
            shape.move_to(pos)
            shape.initial_angle = angle
            shape.shape_index = i
            self.shapes.add(shape)

        self.title = Text("Geometric Dance", font_size=36, color=WHITE)
        self.title.to_edge(UP)

        self.add(self.shapes, self.title)

    def update_scene(self, dt):
        """Rotate shapes around center"""
        self.time_tracker += dt

        for shape in self.shapes:
            # Rotate individual shape
            shape.rotate(0.03)

            # Orbit around center
            angle = shape.initial_angle + self.time_tracker * 0.5
            pos = 2.5 * np.array([np.cos(angle), np.sin(angle), 0])
            shape.move_to(pos)


class PulsingCircle(Scene):
    """Simple pulsing circle - minimal and elegant"""

    def construct(self):
        self.circle = Circle(radius=2, color=BLUE, fill_opacity=0.5)
        self.text = Text("Real-time Manim", font_size=36, color=WHITE)
        self.text.to_edge(DOWN)

        self.add(self.circle, self.text)
        self.time_tracker = 0
        self.base_radius = 2

    def update_scene(self, dt):
        """Pulse the circle"""
        self.time_tracker += dt
        scale = 1 + 0.3 * np.sin(self.time_tracker * 3)
        self.circle.scale(scale / (self.circle.width / (2 * self.base_radius)))
        self.circle.rotate(0.02)


class MathEquations(Scene):
    """Display mathematical equations"""

    def construct(self):
        # Create equations
        self.eq1 = Tex(r"E = mc^2", font_size=72, color=BLUE)
        self.eq1.to_edge(UP)

        self.eq2 = Tex(r"e^{i\pi} + 1 = 0", font_size=72, color=YELLOW)

        self.eq3 = Tex(r"\nabla \cdot \mathbf{E} = \frac{\rho}{\epsilon_0}", font_size=60, color=GREEN)
        self.eq3.to_edge(DOWN)

        self.add(self.eq1, self.eq2, self.eq3)
        self.time_tracker = 0

    def update_scene(self, dt):
        """Animate equations"""
        self.time_tracker += dt
        self.eq2.rotate(0.01)
        scale = 1 + 0.1 * np.sin(self.time_tracker * 2)
        self.eq2.scale(scale / (self.eq2.width / 3))


class SimpleShapes(Scene):
    """Simple animated shapes - good for testing"""

    def construct(self):
        self.circle = Circle(radius=1.5, color=BLUE, fill_opacity=0.7)
        self.square = Square(side_length=2, color=RED, fill_opacity=0.6)
        self.square.shift(3 * RIGHT)

        self.text = Text("Manim Overlay", font_size=48, color=WHITE)
        self.text.to_edge(UP)

        self.add(self.circle, self.square, self.text)

    def update_scene(self, dt):
        """Rotate shapes"""
        self.circle.rotate(0.03)
        self.square.rotate(-0.02)
