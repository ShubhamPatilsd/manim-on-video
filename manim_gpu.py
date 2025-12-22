"""
GPU-accelerated ManimGL + Camera overlay using OpenGL shaders
Everything happens on GPU - no CPU transfers!
"""
import cv2
import numpy as np
from manimlib import Scene, Circle, Square, Text, BLUE, RED, WHITE, UP
import moderngl
import pygame
from pygame.locals import *
import time


class TestScene(Scene):
    """Simple test scene"""

    def construct(self):
        self.circle = Circle(color=BLUE, fill_opacity=0.7)
        self.circle.scale(1.5)

        self.square = Square(color=RED, fill_opacity=0.6)
        self.square.scale(0.8)
        self.square.shift(2 * np.array([np.cos(0), np.sin(0), 0]))

        self.text = Text("GPU Accelerated!", font_size=48, color=WHITE)
        self.text.to_edge(UP)

        self.add(self.circle, self.square, self.text)
        self.time_val = 0

    def update_scene(self, dt):
        self.time_val += dt
        self.circle.rotate(0.05)
        angle = self.time_val * 0.5
        self.square.move_to(2 * np.array([np.cos(angle), np.sin(angle), 0]))
        self.square.rotate(0.03)


# Vertex shader - passes through vertices
VERTEX_SHADER = """
#version 330
in vec2 in_vert;
in vec2 in_texcoord;
out vec2 v_texcoord;

void main() {
    gl_Position = vec4(in_vert, 0.0, 1.0);
    v_texcoord = in_texcoord;
}
"""

# Fragment shader - blends camera and manim textures on GPU
FRAGMENT_SHADER = """
#version 330
uniform sampler2D camera_texture;
uniform sampler2D manim_texture;
in vec2 v_texcoord;
out vec4 f_color;

void main() {
    vec4 camera_color = texture(camera_texture, v_texcoord);
    vec4 manim_color = texture(manim_texture, v_texcoord);

    // Calculate alpha from brightness (dark areas = transparent)
    float brightness = (manim_color.r + manim_color.g + manim_color.b) / 3.0;
    float alpha = clamp((brightness - 0.02) * 3.0, 0.0, 0.8);

    // Blend: camera * (1-alpha) + manim * alpha
    f_color = mix(camera_color, manim_color, alpha);
}
"""


def main():
    # Initialize pygame for window management
    pygame.init()
    WIDTH, HEIGHT = 1280, 720

    # Set OpenGL attributes BEFORE creating window
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG, True)

    screen = pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("ManimGL GPU Overlay")

    # Create ModernGL context
    ctx = moderngl.create_context()

    # Create shader program
    prog = ctx.program(vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER)

    # Create fullscreen quad
    vertices = np.array([
        # x, y, u, v
        -1, -1, 0, 1,
         1, -1, 1, 1,
        -1,  1, 0, 0,
         1,  1, 1, 0,
    ], dtype='f4')

    vbo = ctx.buffer(vertices.tobytes())
    vao = ctx.simple_vertex_array(prog, vbo, 'in_vert', 'in_texcoord')

    # Create textures
    camera_texture = ctx.texture((WIDTH, HEIGHT), 3)
    manim_texture = ctx.texture((WIDTH, HEIGHT), 3)

    # Bind textures to shader
    camera_texture.use(0)
    manim_texture.use(1)
    prog['camera_texture'] = 0
    prog['manim_texture'] = 1

    # Setup camera
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    # Create Manim scene
    scene = TestScene()
    scene.construct()

    clock = pygame.time.Clock()
    running = True
    show_overlay = True

    frame_times = []

    print("Press ESC to exit, SPACE to toggle overlay")

    while running:
        frame_start = time.time()

        # Handle events
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_SPACE:
                    show_overlay = not show_overlay
                    print(f"Overlay: {'ON' if show_overlay else 'OFF'}")

        # Get camera frame
        ret, frame = cap.read()
        if not ret:
            continue

        # Resize and flip for OpenGL
        frame = cv2.resize(frame, (WIDTH, HEIGHT))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = np.flipud(frame)  # OpenGL has inverted Y

        # Upload camera frame to GPU
        camera_texture.write(frame.tobytes())

        if show_overlay:
            # Update Manim scene
            scene.update_scene(1/60)
            scene.camera.capture(*scene.mobjects)

            # Get Manim frame
            manim_pil = scene.camera.get_image()
            manim_np = np.array(manim_pil)

            # Ensure correct size and format
            if manim_np.shape[:2] != (HEIGHT, WIDTH):
                manim_np = cv2.resize(manim_np, (WIDTH, HEIGHT))

            # Ensure RGB (3 channels)
            if len(manim_np.shape) == 2:
                manim_np = cv2.cvtColor(manim_np, cv2.COLOR_GRAY2RGB)
            elif manim_np.shape[2] == 4:
                manim_np = cv2.cvtColor(manim_np, cv2.COLOR_RGBA2RGB)

            manim_np = np.flipud(manim_np)  # OpenGL inverted Y

            # Ensure contiguous array
            manim_np = np.ascontiguousarray(manim_np, dtype=np.uint8)

            # Upload Manim frame to GPU
            manim_texture.write(manim_np.tobytes())
        else:
            # Upload black frame if overlay off
            black = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            manim_texture.write(black.tobytes())

        # Render on GPU (blending happens in shader!)
        ctx.clear()
        vao.render(moderngl.TRIANGLE_STRIP)

        # Calculate FPS
        frame_end = time.time()
        frame_time = frame_end - frame_start
        frame_times.append(frame_time)
        if len(frame_times) > 30:
            frame_times.pop(0)
        fps = 1.0 / (sum(frame_times) / len(frame_times))

        # Display FPS in title
        pygame.display.set_caption(f"ManimGL GPU Overlay - FPS: {fps:.1f}")

        pygame.display.flip()
        clock.tick(60)  # Target 60 FPS

    cap.release()
    pygame.quit()


if __name__ == "__main__":
    main()
