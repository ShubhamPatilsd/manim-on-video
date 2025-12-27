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

    def get_available_objects_list(self):
        """
        Get a list of all available objects in the namespace.
        Useful for generating LLM prompts or debugging.
        """
        namespace = self.build_llm_namespace()
        # Filter out None values and the scene instance
        available = {k: v for k, v in namespace.items() 
                    if v is not None and k != 'self'}
        return sorted(available.keys())

    def build_llm_namespace(self):
        """
        Build the namespace dictionary for executing LLM-generated Manim code.
        This is called dynamically each time LLM code is executed.
        The LLM code can only use objects that are in this namespace.
        
        IMPORTANT: All these objects (LaggedStart, GrowArrow, FadeIn, etc.) are
        REAL ManimGL classes imported from the manimlib library. They are NOT
        defined by the LLM code - the LLM code just USES them.
        
        Example: When LLM generates `self.play(LaggedStart(...))`, it's calling
        the actual LaggedStart animation class that we imported and put in the namespace.
        
        TO ADD MORE OBJECTS:
        1. Import them in the try/except block below
        2. Add them to the namespace dictionary
        3. Update LLM_PROMPT.md with the new objects
        4. If import fails, handle it in the except block (set to None)
        """
        # Import commonly used ManimGL objects from the library
        # These are REAL classes/functions from manimlib, not defined by LLM code
        # If LLM needs something not here, add it to this import list
        try:
            from manimlib import (
                # Shapes (Mobject classes)
                Circle, Square, Rectangle, Polygon, Line, Arrow, Dot, Ellipse,
                # Text classes
                Text, Tex, TexText,
                # Groups
                VGroup,
                # Animation classes (these are what the LLM uses in self.play())
                # - LaggedStart: Plays multiple animations with a delay between them
                # - GrowArrow: Animates an arrow growing from start to end
                # - FadeIn/FadeOut: Fade animations
                # - Write: Write text character by character
                # - ShowCreation: Draw a shape (like Create in community edition)
                # - Transform: Transform one object into another
                # - Rotate: Rotate an object
                FadeIn, FadeOut, FadeTransform, Write, ShowCreation, GrowArrow, Transform, Rotate,
                LaggedStart, LaggedStartMap,
                # Colors (constants)
                BLUE, BLUE_E, BLUE_B, BLUE_C, BLUE_D,
                RED, RED_E, RED_B, RED_C, RED_D,
                GREEN, GREEN_E, GREEN_B, GREEN_C, GREEN_D,
                WHITE, YELLOW, BLACK, GREY, PURPLE, ORANGE,
                # Directions (constants like np.array([0, 1, 0]))
                UP, DOWN, LEFT, RIGHT, UR, UL, DR, DL, IN, OUT, ORIGIN,
                # Rate functions (functions that control animation timing)
                there_and_back, smooth, linear,
            )
        except ImportError as e:
            # If some imports fail, try to import what we can
            print(f"[Manim] Warning: Some imports failed: {e}")
            # Fallback to basic imports
            from manimlib import (
                Circle, Square, Rectangle, Line, Arrow, Dot, Text, VGroup,
                FadeIn, FadeOut, Write, ShowCreation, Transform, Rotate, LaggedStart,
                BLUE, RED, GREEN, WHITE, YELLOW, BLACK, GREY,
                UP, DOWN, LEFT, RIGHT,
                there_and_back,
            )
            # Set missing ones to None (will be handled in namespace)
            FadeTransform = None
            GrowArrow = None
            LaggedStartMap = None
            TexText = None
            Polygon = None
            Ellipse = None
            Tex = None
            BLUE_E = BLUE_B = BLUE_C = BLUE_D = None
            RED_E = RED_B = RED_C = RED_D = None
            GREEN_E = GREEN_B = GREEN_C = GREEN_D = None
            PURPLE = None
            ORANGE = None
            UR = UL = DR = DL = IN = OUT = ORIGIN = None
            smooth = linear = None
        
        # Safe Tex wrapper that falls back to Text if LaTeX is not available
        def SafeTex(*args, **kwargs):
            try:
                return Tex(*args, **kwargs)
            except (FileNotFoundError, OSError) as e:
                # Fall back to Text if LaTeX is not installed
                text_content = args[0] if args else ''
                return Text(text_content, **{k: v for k, v in kwargs.items() if k != 'tex_to_color_map'})
        
        # Build namespace - everything the LLM code can access
        namespace = {
            # Scene instance (so LLM code can call self.add(), self.play(), etc.)
            'self': self,
            
            # NumPy (commonly used for math/arrays)
            'np': np,
            
            # Shapes and mobjects
            'Circle': Circle,
            'Square': Square,
            'Rectangle': Rectangle,
            'Polygon': Polygon if 'Polygon' in locals() else None,
            'Line': Line,
            'Arrow': Arrow,
            'Dot': Dot,
            'Ellipse': Ellipse if 'Ellipse' in locals() else None,
            
            # Text
            'Text': Text,
            'Tex': SafeTex,  # Safe wrapper that falls back to Text
            'TexText': TexText if 'TexText' in locals() else SafeTex,  # TexText if available
            
            # Groups
            'VGroup': VGroup,
            
            # Animations (these are CLASSES from manimlib, not defined by LLM)
            # Example LLM usage: self.play(FadeIn(circle)) or self.play(LaggedStart(...))
            'FadeIn': FadeIn,              # Fade an object in
            'FadeOut': FadeOut,            # Fade an object out
            'FadeTransform': FadeTransform if 'FadeTransform' in locals() else Transform,  # Fade while transforming
            'Write': Write,                 # Write text character by character
            'ShowCreation': ShowCreation,   # Draw a shape (like Create in community edition)
            'Create': ShowCreation,         # Alias for community edition compatibility
            'GrowArrow': GrowArrow if 'GrowArrow' in locals() else None,  # Animate arrow growing from start to end
            'Transform': Transform,         # Transform one object into another
            'Rotate': Rotate,               # Rotate an object
            'LaggedStart': LaggedStart,      # Play multiple animations with delays
            'LaggedStartMap': LaggedStartMap if 'LaggedStartMap' in locals() else None, # Apply animation to each item in a group with delays
            
            # Colors
            'BLUE': BLUE,
            'BLUE_E': BLUE_E if 'BLUE_E' in locals() else BLUE,
            'BLUE_B': BLUE_B if 'BLUE_B' in locals() else BLUE,
            'BLUE_C': BLUE_C if 'BLUE_C' in locals() else BLUE,
            'BLUE_D': BLUE_D if 'BLUE_D' in locals() else BLUE,
            'RED': RED,
            'RED_E': RED_E if 'RED_E' in locals() else RED,
            'RED_B': RED_B if 'RED_B' in locals() else RED,
            'RED_C': RED_C if 'RED_C' in locals() else RED,
            'RED_D': RED_D if 'RED_D' in locals() else RED,
            'GREEN': GREEN,
            'GREEN_E': GREEN_E if 'GREEN_E' in locals() else GREEN,
            'GREEN_B': GREEN_B if 'GREEN_B' in locals() else GREEN,
            'GREEN_C': GREEN_C if 'GREEN_C' in locals() else GREEN,
            'GREEN_D': GREEN_D if 'GREEN_D' in locals() else GREEN,
            'WHITE': WHITE,
            'YELLOW': YELLOW,
            'BLACK': BLACK,
            'GREY': GREY,
            'GRAY': GREY,  # Alias for GREY (both spellings work)
            'PURPLE': PURPLE,
            'ORANGE': ORANGE,
            
            # Directions
            'UP': UP,
            'DOWN': DOWN,
            'LEFT': LEFT,
            'RIGHT': RIGHT,
            'UR': UR if 'UR' in locals() else None,
            'UL': UL if 'UL' in locals() else None,
            'DR': DR if 'DR' in locals() else None,
            'DL': DL if 'DL' in locals() else None,
            'IN': IN if 'IN' in locals() else None,
            'OUT': OUT if 'OUT' in locals() else None,
            'ORIGIN': ORIGIN if 'ORIGIN' in locals() else np.array([0, 0, 0]),
            
            # Rate functions
            'there_and_back': there_and_back,
            'smooth': smooth,
            'linear': linear,
        }
        
        return namespace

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
            # The LLM will generate a string of Python/Manim code
            code = cmd.get('code', '')
            try:
                # Build namespace dynamically - this happens each time LLM code runs
                namespace = self.build_llm_namespace()
                
                # Execute the LLM-generated code in the controlled namespace
                # The code can only access what's in the namespace
                # It cannot do 'from manimlib import ...' - everything must be pre-imported
                exec(code, namespace)
            except NameError as e:
                # LLM tried to use something not in namespace
                available = self.get_available_objects_list()
                error_msg = f"NameError: {str(e)}. Available objects: {', '.join(available[:10])}..."
                print(f"[Manim] {error_msg}")
                print(f"[Manim] Full list of {len(available)} available objects: {', '.join(available)}")
                import traceback
                traceback.print_exc()
                self.status_text.become(Text(f"Error: {str(e)[:40]}", font_size=20, color=RED).to_edge(UP))
            except Exception as e:
                print(f"[Manim] Error executing scene code: {e}")
                import traceback
                traceback.print_exc()
                self.status_text.become(Text(f"Error: {str(e)[:50]}", font_size=24, color=RED).to_edge(UP))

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

        from manimlib.mobject.mobject import Mobject
        
        # Separate _AnimationBuilder objects from regular animations
        animation_builders = []
        regular_animations = []
        mobjects_to_add = []
        
        for anim_arg in animations:
            anim_type_str = str(type(anim_arg))
            is_animation_builder = '_AnimationBuilder' in anim_type_str or 'AnimationBuilder' in anim_type_str
            
            if is_animation_builder:
                animation_builders.append(anim_arg)
            elif hasattr(anim_arg, 'begin') and hasattr(anim_arg, 'interpolate') and hasattr(anim_arg, 'finish'):
                regular_animations.append(anim_arg)
            elif isinstance(anim_arg, Mobject) or hasattr(anim_arg, 'mobjects') or hasattr(anim_arg, 'add_to_back'):
                mobjects_to_add.append(anim_arg)
            else:
                print(f"[Manim] Warning: Unknown object type in play(): {type(anim_arg)}")
        
        # Add mobjects directly
        for mobj in mobjects_to_add:
            self.add(mobj)
        
        # For _AnimationBuilder objects, use parent's play method
        # This will handle the conversion properly, but it will be blocking
        # Since we're in a separate thread, this is acceptable
        if animation_builders:
            try:
                # Call parent's play with just the builders
                # Parent will convert them and play them (blocking)
                # We accept this limitation for now
                super().play(*animation_builders, run_time=run_time, rate_func=rate_func)
            except Exception as e:
                print(f"[Manim] Error playing AnimationBuilder objects: {e}")
                import traceback
                traceback.print_exc()
        
        # Queue regular animations for non-blocking playback
        valid_animations = []
        for anim in regular_animations:
            valid_animations.append(anim)
            try:
                anim.begin()
            except Exception as e:
                print(f"[Manim] Error initializing animation: {e}")

        # Only queue if we have valid animations
        if valid_animations:
            self.animation_queue.append({
                'animations': valid_animations,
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
    """
    Background: VLA processing (stub - plug in your model)
    
    In production, this function should:
    1. Receive frames/images from the camera feed
    2. Send them to your VLA/LLM model
    3. Get back a string of Manim code
    4. Send that code to the Manim thread via command_queue
    
    The LLM-generated code will be executed in a controlled namespace
    (see build_llm_namespace()) - it can only use pre-imported objects.
    """
    print("[VLA] Starting (stub mode)...")

    # TEST: LLM-generated code (hardcoded for testing)
    # In production, replace this with actual LLM output
    llm_code = '''
# Create a bunch of oscillators (fireflies) that start out of sync
num_fireflies = 12
fireflies = VGroup(*[
    Circle(radius=0.15, color=YELLOW, fill_opacity=0)
    for _ in range(num_fireflies)
])

# Arrange them in a grid manually (arrange_in_grid doesn't exist in ManimGL)
rows, cols = 3, 4
buff = 0.8
for i, firefly in enumerate(fireflies):
    row = i // cols
    col = i % cols
    x = (col - (cols - 1) / 2) * buff
    y = ((rows - 1) / 2 - row) * buff
    firefly.move_to([x, y, 0])

# Give each firefly a random phase (some start bright, some dark)
phases = np.random.uniform(0, 2*np.pi, num_fireflies)

# Add title
title = Text("Spontaneous Synchronization", font_size=36, color=WHITE)
title.to_edge(UP)

self.add(title, fireflies)
self.play(Write(title))
self.wait(0.5)

# Phase 1: Random blinking (chaotic)
chaos_text = Text("chaotic oscillations", font_size=24, color=GRAY)
chaos_text.to_edge(DOWN)
self.play(FadeIn(chaos_text))

for i in range(num_fireflies):
    phase = phases[i]
    if phase < np.pi:
        fireflies[i].set_fill(YELLOW, opacity=0.9)
    else:
        fireflies[i].set_fill(YELLOW, opacity=0.1)

self.wait(1)

# Simulate random flashing
for cycle in range(6):
    for i in range(num_fireflies):
        phases[i] += 0.3 + np.random.uniform(-0.15, 0.15)
        opacity = (np.sin(phases[i]) + 1) / 2
        fireflies[i].set_fill(YELLOW, opacity=opacity)
    self.wait(0.3)

# Phase 2: Coupling kicks in
self.play(FadeOut(chaos_text))
coupling_text = Text("coupling strength increases", font_size=24, color=BLUE)
coupling_text.to_edge(DOWN)
self.play(FadeIn(coupling_text))

# Add visible connections
connections = VGroup()
for i in range(num_fireflies):
    for j in range(i+1, num_fireflies):
        if np.random.random() < 0.3:
            line = Line(
                fireflies[i].get_center(),
                fireflies[j].get_center(),
                color=BLUE,
                stroke_width=1,
                stroke_opacity=0.3
            )
            connections.add(line)

self.play(FadeIn(connections))
self.wait(0.5)

# Gradual synchronization
coupling_strength = 0
for sync_cycle in range(15):
    coupling_strength = min(coupling_strength + 0.15, 1.0)
    
    avg_phase = np.mean(phases)
    
    for i in range(num_fireflies):
        phases[i] += 0.3
        phases[i] += coupling_strength * 0.2 * np.sin(avg_phase - phases[i])
        
        opacity = (np.sin(phases[i]) + 1) / 2
        fireflies[i].set_fill(YELLOW, opacity=opacity)
    
    self.wait(0.25)

# Phase 3: Perfect sync
self.play(FadeOut(coupling_text))
sync_text = Text("synchronized!", font_size=32, color=GREEN)
sync_text.to_edge(DOWN)
self.play(FadeIn(sync_text))

# Make them all blink together
for final_cycle in range(6):
    for i in range(num_fireflies):
        phases[i] = final_cycle * np.pi/3
        opacity = (np.sin(phases[i]) + 1) / 2
        fireflies[i].set_fill(YELLOW, opacity=opacity)
    self.wait(0.4)

# Final flourish - all pulse together
for i in range(3):
    self.play(
        *[f.animate.set_fill(YELLOW, opacity=0.95).scale(1.3) for f in fireflies],
        run_time=0.3
    )
    self.play(
        *[f.animate.set_fill(YELLOW, opacity=0.1).scale(1/1.3) for f in fireflies],
        run_time=0.3
    )

self.wait(2)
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
