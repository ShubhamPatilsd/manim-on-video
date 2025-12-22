"""
VLA-Driven Manim Overlay System
See ARCHITECTURE.md for full design

Main Components:
- Main Thread: Camera (60 FPS) + Display
- Manim Thread: Render visualizations (async)
- VLA Thread: Process frames → generate commands (every few seconds)
"""
import cv2
import numpy as np
from manimlib import Scene, Circle, Square, Text, BLUE, RED, GREEN, WHITE, UP
import threading
import queue
import time


class DynamicManimScene(Scene):
    """Manim scene that responds to VLA commands via queue"""

    def __init__(self, command_queue, **kwargs):
        self.command_queue = command_queue
        self.current_diagram = None
        self.time_val = 0
        self.animation_queue = []  # Non-blocking animation queue
        super().__init__(**kwargs)

    def construct(self):
        # Status text
        self.status_text = Text("Waiting for VLA...", font_size=36, color=WHITE)
        self.status_text.to_edge(UP)
        self.add(self.status_text)

        # Demo circle (removed when VLA sends commands)
        self.demo = Circle(color=BLUE, fill_opacity=0.7)
        self.add(self.demo)

    def process_vla_commands(self):
        """Check queue for VLA commands"""
        try:
            while not self.command_queue.empty():
                cmd = self.command_queue.get_nowait()
                self.handle_command(cmd)
        except queue.Empty:
            pass

    def handle_command(self, cmd):
        """Execute VLA command to update scene"""
        cmd_type = cmd.get('type')

        if cmd_type == 'add_diagram':
            # Remove old
            if self.current_diagram:
                self.remove(self.current_diagram)

            # Create new
            content = cmd.get('content', 'circle')
            self.current_diagram = self.create_diagram(content)
            self.add(self.current_diagram)

            # Update status
            self.status_text.become(Text(f"VLA: {content}", font_size=36, color=WHITE).to_edge(UP))

        elif cmd_type == 'clear':
            if self.current_diagram:
                self.remove(self.current_diagram)
                self.current_diagram = None
            self.status_text.become(Text("Cleared", font_size=36, color=WHITE).to_edge(UP))

        elif cmd_type == 'update_text':
            text = cmd.get('text', 'Speaking...')
            self.status_text.become(Text(text, font_size=36, color=WHITE).to_edge(UP))

        elif cmd_type == 'exec_scene':
            # Execute LLM-generated scene code
            code = cmd.get('code', '')
            try:
                # Create namespace with ManimGL objects
                from manimlib import (
                    Tex, VGroup, LaggedStartMap, FadeIn, Create, Write,
                    GrowArrow, Transform, Rectangle, Arrow, Rotate,
                    BLUE_E, YELLOW, there_and_back, DOWN, LEFT, RIGHT
                )
                namespace = {
                    'self': self,
                    'np': np,
                    'Circle': Circle,
                    'Square': Square,
                    'Text': Text,
                    'Tex': Tex,
                    'VGroup': VGroup,
                    'LaggedStartMap': LaggedStartMap,
                    'FadeIn': FadeIn,
                    'Create': Create,
                    'Write': Write,
                    'GrowArrow': GrowArrow,
                    'Transform': Transform,
                    'Rectangle': Rectangle,
                    'Arrow': Arrow,
                    'Rotate': Rotate,
                    'BLUE': BLUE,
                    'BLUE_E': BLUE_E,
                    'RED': RED,
                    'GREEN': GREEN,
                    'WHITE': WHITE,
                    'YELLOW': YELLOW,
                    'UP': UP,
                    'DOWN': DOWN,
                    'LEFT': LEFT,
                    'RIGHT': RIGHT,
                    'there_and_back': there_and_back,
                }
                exec(code, namespace)
            except Exception as e:
                print(f"[Manim] Error executing scene code: {e}")
                self.status_text.become(Text(f"Error: {str(e)[:30]}", font_size=24, color=RED).to_edge(UP))

    def create_diagram(self, diagram_type):
        """Create diagram based on VLA output"""
        if diagram_type == 'circle':
            return Circle(color=RED, fill_opacity=0.7).scale(2)
        elif diagram_type == 'square':
            return Square(color=GREEN, fill_opacity=0.7).scale(2)
        else:
            return Text(diagram_type, font_size=48, color=BLUE)

    def animate_demo(self, dt):
        """Demo animation"""
        self.time_val += dt
        if self.demo in self.mobjects:
            self.demo.rotate(0.03)

    def play(self, *animations, **kwargs):
        """Non-blocking play - queue animations instead of running them immediately"""
        run_time = kwargs.get('run_time', 1.0)
        rate_func = kwargs.get('rate_func', lambda t: t)

        # Initialize animations
        for anim in animations:
            anim.begin()

        # Queue for non-blocking playback
        self.animation_queue.append({
            'animations': animations,
            'run_time': run_time,
            'rate_func': rate_func,
            'elapsed': 0
        })

    def wait(self, duration=1.0):
        """Non-blocking wait - queue a delay"""
        # Just add an empty animation that takes time
        self.animation_queue.append({
            'animations': [],
            'run_time': duration,
            'rate_func': lambda t: t,
            'elapsed': 0
        })

    def update_animations(self, dt):
        """Advance all queued animations"""
        completed = []

        for anim_data in self.animation_queue:
            anim_data['elapsed'] += dt

            # Calculate progress (0 to 1)
            alpha = min(anim_data['elapsed'] / anim_data['run_time'], 1.0)
            smooth_alpha = anim_data['rate_func'](alpha)

            # Update all animations
            for anim in anim_data['animations']:
                anim.interpolate(smooth_alpha)

            # Mark completed
            if alpha >= 1.0:
                for anim in anim_data['animations']:
                    anim.finish()
                completed.append(anim_data)

        # Remove completed animations
        for anim_data in completed:
            self.animation_queue.remove(anim_data)


class SharedState:
    """Thread-safe state shared between threads"""

    def __init__(self):
        self.lock = threading.Lock()
        self.manim_frame = None
        self.manim_alpha = None
        self.running = True
        self.manim_fps = 0


def manim_render_thread(shared_state, command_queue, width, height):
    """Background: Render ManimGL frames"""
    print("[Manim] Starting...")

    scene = DynamicManimScene(command_queue)
    scene.construct()

    frame_times = []

    while shared_state.running:
        frame_start = time.time()

        # Process VLA commands and animate
        scene.process_vla_commands()
        scene.animate_demo(1/60)
        scene.update_animations(1/60)  # Advance queued animations

        # Render
        scene.camera.capture(*scene.mobjects)
        frame_pil = scene.camera.get_image()
        frame = np.array(frame_pil)

        # Process
        if frame.shape[:2] != (height, width):
            frame = cv2.resize(frame, (width, height))
        if frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB)

        # Alpha (transparent background, opaque shapes)
        gray = np.mean(frame, axis=2)
        alpha = np.clip((gray - 5) * 3, 0, 255).astype(np.uint8)

        # BGR for OpenCV
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # Update shared
        with shared_state.lock:
            shared_state.manim_frame = frame_bgr
            shared_state.manim_alpha = alpha

        # FPS
        frame_time = time.time() - frame_start
        frame_times.append(frame_time)
        if len(frame_times) > 30:
            frame_times.pop(0)
        shared_state.manim_fps = 1.0 / (sum(frame_times) / len(frame_times))

    print("[Manim] Stopped")


def vla_processing_thread(command_queue, shared_state):
    """Background: VLA processing (stub - plug in your model)"""
    print("[VLA] Starting (stub mode)...")

    # LLM-generated code to test
    llm_code = '''
# infinite field of variables floating around
variables = VGroup(*[
    Tex(var, color=BLUE_E).scale(0.6)
    for var in ["x", "y", "z", "t", "m", "v", "a", "F", "E", "p",
                "θ", "ω", "λ", "ψ", "h", "c", "G", "k", "T", "S",
                "μ", "σ", "α", "β", "γ", "δ", "ε", "ζ", "η", "κ"]
])

# scatter them randomly across the screen
for var in variables:
    var.move_to([
        np.random.uniform(-7, 7),
        np.random.uniform(-4, 4),
        0
    ])

# show the infinite soup of variables
self.play(LaggedStartMap(FadeIn, variables, lag_ratio=0.02))
self.wait(0.5)

# dim everything - we're about to select
self.play(variables.animate.set_opacity(0.3))

# select a few variables for physics
selected = ["F", "m", "a"]
selected_vars = VGroup(*[v for v in variables if v.get_tex_string() in selected])

# highlight and pull them out
self.play(
    selected_vars.animate.set_opacity(1).set_color(YELLOW).scale(1.5),
    run_time=1
)

# arrange them into F = ma
selected_vars_copy = selected_vars.copy()
formula = VGroup(
    selected_vars_copy[0],
    Tex("=").next_to(selected_vars_copy[0], RIGHT),
    selected_vars_copy[1],
    selected_vars_copy[2]
)
formula.arrange(RIGHT, buff=0.2).move_to(UP * 2)

self.play(
    Transform(selected_vars, formula),
    run_time=1.5
)
self.wait(0.3)

# create the system box
system_box = Rectangle(
    width=6, height=3,
    stroke_color=GREEN,
    stroke_width=4
).move_to(DOWN * 0.5)

system_label = Text("physics system", color=GREEN, font_size=24).next_to(system_box, UP, buff=0.1)

self.play(
    Create(system_box),
    Write(system_label)
)
self.wait(0.3)

# input/output arrows
input_arrow = Arrow(LEFT * 4, system_box.get_left(), color=WHITE, buff=0.1)
output_arrow = Arrow(system_box.get_right(), RIGHT * 4, color=WHITE, buff=0.1)

input_label = Text("input", font_size=20).next_to(input_arrow, UP, buff=0.1)
output_label = Text("output", font_size=20).next_to(output_arrow, UP, buff=0.1)

self.play(
    GrowArrow(input_arrow),
    GrowArrow(output_arrow),
    Write(input_label),
    Write(output_label)
)

self.wait(1)

# pulse the selected variables to show they define the system
self.play(
    selected_vars.animate.scale(1.2).set_color(YELLOW),
    rate_func=there_and_back,
    run_time=0.8
)

self.wait(1.5)
'''

    time.sleep(5)  # Wait 5 seconds before sending
    command_queue.put({'type': 'exec_scene', 'code': llm_code})
    print("[VLA] Sent LLM-generated code!")

    # Keep thread alive
    while shared_state.running:
        time.sleep(10)

    print("[VLA] Stopped")


def main():
    """Main: Camera (60 FPS) + Display"""
    # Camera
    cap = cv2.VideoCapture(0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[Main] Camera: {width}x{height}")

    # Shared state & command queue
    shared = SharedState()
    command_queue = queue.Queue()

    # Start threads
    manim_thread = threading.Thread(
        target=manim_render_thread,
        args=(shared, command_queue, width, height),
        daemon=True
    )
    manim_thread.start()

    vla_thread = threading.Thread(
        target=vla_processing_thread,
        args=(command_queue, shared),
        daemon=True
    )
    vla_thread.start()

    print("[Main] Started background threads")

    # Window
    cv2.namedWindow("VLA + Manim Overlay", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("VLA + Manim Overlay", 1280, 720)

    print("\nControls:")
    print("  's' - toggle overlay")
    print("  'c' - add circle (manual)")
    print("  'q' - quit\n")

    show_overlay = True
    frame_times = []

    while True:
        frame_start = time.time()

        # CAMERA (60 FPS)
        ret, camera_frame = cap.read()
        if not ret:
            break

        # OVERLAY
        if show_overlay:
            with shared.lock:
                manim_frame = shared.manim_frame
                manim_alpha = shared.manim_alpha

            if manim_frame is not None:
                alpha_float = manim_alpha.astype(float) / 255.0
                alpha_float = np.stack([alpha_float] * 3, axis=2)
                display_frame = (camera_frame * (1 - alpha_float) + manim_frame * alpha_float).astype(np.uint8)
            else:
                display_frame = camera_frame
        else:
            display_frame = camera_frame

        # FPS
        camera_fps = 1.0 / (sum(frame_times) / len(frame_times)) if frame_times else 0
        frame_times.append(time.time() - frame_start)
        if len(frame_times) > 30:
            frame_times.pop(0)

        # Info overlay
        cv2.putText(display_frame, f"Camera: {camera_fps:.1f} FPS", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(display_frame, f"Manim: {shared.manim_fps:.1f} FPS", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(display_frame, f"Overlay: {'ON' if show_overlay else 'OFF'}", (10, 90),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        cv2.imshow("VLA + Manim Overlay", display_frame)

        # Keys
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            show_overlay = not show_overlay
        elif key == ord('c'):
            command_queue.put({'type': 'add_diagram', 'content': 'circle'})
            print("[Main] Manual command: add circle")

    shared.running = False
    cap.release()
    cv2.destroyAllWindows()
    print("\n[Main] Shutting down...")


if __name__ == "__main__":
    main()
