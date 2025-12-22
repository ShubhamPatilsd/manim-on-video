# Hand Tracking + VLA → Manim Overlay System

## Goal
Create real-time educational overlays where:
1. User speaks/presents on camera
2. VLA processes what they're saying every few seconds
3. Manim generates visual explanations (diagrams, equations)
4. Overlays appear on camera feed in real-time

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ Main Thread (60 FPS)                                        │
│  - Camera capture                                           │
│  - Display (camera + Manim overlay blend)                  │
│  - FPS monitoring                                           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    [Shared State (thread-safe)]
                    - latest_manim_frame
                    - latest_manim_alpha
                    - command_queue
                              ▲
                              │
┌─────────────────────────────┴───────────────────────────────┐
│ ManimGL Thread (20-30 FPS, async)                           │
│  - Render Manim visualizations                              │
│  - Process commands from queue                              │
│  - Update scene dynamically                                 │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │
                    [Command Queue]
                              │
┌─────────────────────────────┴───────────────────────────────┐
│ VLA Thread (every 3-5 seconds)                              │
│  - Capture frame                                            │
│  - Send to VLA model                                        │
│  - Parse VLA output → commands                              │
│  - Push to command queue                                    │
└─────────────────────────────────────────────────────────────┘
```

## Command Queue Format

```python
{
    'type': 'add_diagram',
    'content': 'derivative',
    'data': {...}  # Diagram-specific data
}

{
    'type': 'add_equation',
    'latex': r'\frac{d}{dx} x^2 = 2x'
}

{
    'type': 'clear_all'
}

{
    'type': 'update_text',
    'text': 'Explaining derivatives...'
}
```

## ManimGL Dynamic Scene

The scene must:
1. **Accept commands** via queue
2. **Update dynamically** (add/remove mobjects)
3. **Render continuously** (not just video export)

```python
class DynamicScene(Scene):
    def construct(self):
        self.current_diagram = None
        self.add_updater(self.process_commands)
        self.wait(600)  # Keep alive

    def process_commands(self, scene, dt):
        while not command_queue.empty():
            cmd = command_queue.get()
            self.handle_command(cmd)

    def handle_command(self, cmd):
        if cmd['type'] == 'add_diagram':
            if self.current_diagram:
                self.remove(self.current_diagram)
            self.current_diagram = create_diagram(cmd['content'])
            self.add(self.current_diagram)
```

## Performance Requirements

- **Camera FPS:** 60 FPS (main thread, must stay smooth)
- **Manim FPS:** 20-30 FPS (acceptable, runs async)
- **VLA Processing:** Every 3-5 seconds (slow, doesn't block)
- **Display FPS:** 60 FPS (blending on CPU, fast enough)

## Current Status

✅ Threading POC working (camera at 60 FPS, Manim async)
✅ Alpha blending working
⏳ Need to add: Command queue
⏳ Need to add: Dynamic scene updates
⏳ Need to add: VLA integration point

## Next Steps

1. Add command queue to main.py
2. Make ManimGL scene responsive to commands
3. Create VLA integration stub (user plugs in their model)
4. Test dynamic scene updates
