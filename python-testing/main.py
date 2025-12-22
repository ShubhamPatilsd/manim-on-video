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

    frame_count = 0

    while shared_state.running:
        time.sleep(3)  # Process every 3 seconds

        frame_count += 1

        # TODO: Capture frame, send to VLA
        # frame = capture_latest_camera_frame()
        # vla_output = your_vla_model(frame)
        # command = parse_vla_output(vla_output)

        # STUB: Demo commands
        if frame_count % 3 == 0:
            command_queue.put({'type': 'add_diagram', 'content': 'circle'})
        elif frame_count % 3 == 1:
            command_queue.put({'type': 'add_diagram', 'content': 'square'})
        else:
            command_queue.put({'type': 'update_text', 'text': 'VLA processing...'})

        print(f"[VLA] Sent command (frame {frame_count})")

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
