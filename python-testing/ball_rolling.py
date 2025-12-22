from manim import *
import random

class SystemInputOutput(Scene):
    def construct(self):
        # create a grid of balls
        rows, cols = 5, 8
        ball_grid = VGroup()
        balls = []
        
        for i in range(rows):
            row = []
            for j in range(cols):
                ball = Circle(radius=0.25, color=GREY, fill_opacity=0.8)
                ball.move_to(np.array([j * 0.8 - 2.8, i * 0.8 - 1.6, 0]))
                ball_grid.add(ball)
                row.append(ball)
            balls.append(row)
        
        # title
        title = Text("system of inputs & outputs", font_size=32).to_edge(UP)
        
        self.play(Write(title))
        self.play(FadeIn(ball_grid, lag_ratio=0.05))
        self.wait()
        
        # randomly select which balls are "active" (inputs/outputs)
        active_balls = []
        for _ in range(12):
            i, j = random.randint(0, rows-1), random.randint(0, cols-1)
            if balls[i][j] not in active_balls:
                active_balls.append(balls[i][j])
        
        # animate the active balls lighting up and elevating
        light_up_anims = []
        for ball in active_balls:
            light_up_anims.extend([
                ball.animate.set_color(YELLOW).set_fill(opacity=1),
                ball.animate.shift(UP * 0.4)
            ])
        
        self.play(
            *light_up_anims,
            run_time=1.5,
            lag_ratio=0.1
        )
        
        # add glow effect to active balls
        glows = VGroup()
        for ball in active_balls:
            glow = Circle(radius=0.35, color=YELLOW, fill_opacity=0.3, stroke_width=0)
            glow.move_to(ball.get_center())
            glows.add(glow)
        
        self.play(FadeIn(glows))
        
        # pulse animation
        self.play(
            *[glow.animate.scale(1.3).set_opacity(0.1) for glow in glows],
            *[ball.animate.set_fill(opacity=1) for ball in active_balls],
            rate_func=there_and_back,
            run_time=1.5
        )
        
        self.wait()
        
        # show connections between some active balls
        if len(active_balls) >= 4:
            connections = VGroup()
            pairs = [
                (active_balls[0], active_balls[2]),
                (active_balls[1], active_balls[3]),
                (active_balls[2], active_balls[5]) if len(active_balls) > 5 else (active_balls[0], active_balls[1]),
            ]
            
            for ball1, ball2 in pairs:
                line = Line(
                    ball1.get_center(),
                    ball2.get_center(),
                    color=BLUE,
                    stroke_width=2,
                    stroke_opacity=0.6
                )
                connections.add(line)
            
            self.play(Create(connections), run_time=1)
            
            # pulse the connections
            self.play(
                connections.animate.set_stroke(opacity=1, width=4),
                rate_func=there_and_back,
                run_time=1
            )
        
        self.wait(2)