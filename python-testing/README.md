# Manim Camera Overlay App

A Python application that overlays **real Manim animations** on top of a live camera feed in real-time!

## Features

- Full screen camera view
- **Real Manim scenes** rendered and overlaid on camera feed
- Multiple example scenes included (BouncingBalls, SpinningShapes, MathEquations, etc.)
- Toggle overlay on/off with keyboard shortcuts
- Create your own Manim scenes and see them live
- Smooth 30 FPS performance

## Installation

Dependencies are already installed via `uv sync`.

## Usage

### Run the app

```bash
uv run python main.py
```

### Keyboard Controls

- `q` or `ESC` - Exit the application
- `s` - Toggle animation overlay on/off

## Customizing Animations

### Using Different Scenes

To change which scene is displayed, edit `main.py` around line 73:

```python
from example_scenes import BouncingBalls, SpinningShapes, PulsingCircle, MathEquations, SimpleShapes

# In the setup_manim() method, replace RealtimeManimScene() with:
self.manim_scene = BouncingBalls()
```

### Available Example Scenes

1. **RealtimeManimScene** (default) - Rotating circle and orbiting square with text
2. **BouncingBalls** - Multiple colored balls bouncing around the screen
3. **SpinningShapes** - Geometric shapes (circles and squares) orbiting and spinning
4. **PulsingCircle** - Pulsing circle that grows and shrinks
5. **MathEquations** - Beautiful mathematical equations (E=mc², Euler's identity, Maxwell's equation)
6. **SimpleShapes** - Rotating circle and square - great for testing

### Creating Your Own Scene

Create a new Manim scene in `example_scenes.py` or a new file. Use standard Manim syntax!

```python
from manim import Scene, Circle, Text, BLUE, WHITE
import numpy as np

class MyCustomScene(Scene):
    def construct(self):
        # Create Manim objects
        circle = Circle(radius=2, color=BLUE, fill_opacity=0.7)
        text = Text("My Animation!", font_size=48, color=WHITE)
        text.to_edge('UP')

        # Add them to the scene
        self.add(circle, text)

        # Store state for animation
        self.time_tracker = 0

    def update_scene(self, dt):
        # This method is called every frame for real-time updates
        # dt is the time delta (typically 1/30 for 30 FPS)
        self.time_tracker += dt

        # Animate your objects
        for mob in self.mobjects:
            if isinstance(mob, Circle):
                mob.rotate(0.05)
```

**Key Points:**
- Inherit from `manim.Scene`
- Use `construct()` to create and add objects
- Use `update_scene(dt)` for real-time animations (optional)
- Access your objects via `self.mobjects` or by storing them as attributes
- Use all standard Manim objects: Circle, Square, Text, Tex, Arrow, etc.

## How It Works

1. **Camera Capture**: OpenCV captures frames from your webcam
2. **Manim Rendering**: Real Manim scenes are rendered frame-by-frame
3. **Frame Overlay**: Manim frames are blended with camera frames using alpha compositing
4. **Display**: Combined result shown in full screen at 30 FPS

## Tips

- Use `fill_opacity` to control transparency of Manim objects
- Dark background areas in Manim become transparent in the overlay
- The `update_scene(dt)` method lets you create real-time animations
- Keep scenes simple for best performance
- All standard Manim features work: Text, Tex (LaTeX), shapes, colors, transformations

## Troubleshooting

If you encounter issues:

1. **Camera not opening**: Make sure your camera is not being used by another application
2. **Permission denied**: Camera permission must be granted to the terminal/app (check System Settings on macOS)
3. **No animations visible**: Press `s` to toggle the overlay on/off
4. **Manim errors**: The app will fallback to camera-only mode if Manim fails to initialize
5. **LaTeX errors**: Make sure you have LaTeX installed for Tex rendering (optional, Text works without it)

## What Makes This Special

This app uses **real Manim** - the same library used to create 3Blue1Brown-style math animations! You can:
- Write mathematical equations with LaTeX (`Tex`)
- Use all Manim shapes, transformations, and animations
- See your Manim scenes live overlaid on your camera
- Create educational content, presentations, or just have fun!

Perfect for:
- Live teaching/presentations with mathematical visualizations
- Creating interactive educational content
- Experimenting with Manim animations in real-time
- Building AR-style mathematical overlays
