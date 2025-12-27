from manim import *

class SystemVariablesFabric(Scene):
    def construct(self):
        # intro text
        title = Text("zooming into the fabric", font_size=48).to_edge(UP)
        self.play(Write(title))
        self.wait(0.5)
        
        # create a big mesh/fabric of dots representing everything
        fabric = VGroup()
        for i in range(-6, 7):
            for j in range(-4, 5):
                dot = Dot(radius=0.04, color=GRAY).move_to([i*0.6, j*0.6, 0])
                fabric.add(dot)
        
        # fade in the whole fabric
        self.play(LaggedStart(*[FadeIn(dot, scale=0.5) for dot in fabric], lag_ratio=0.005))
        self.wait(0.5)
        
        # text about the fabric
        fabric_text = Text("the whole reality", font_size=28, color=GRAY).next_to(fabric, DOWN, buff=0.5)
        self.play(Write(fabric_text))
        self.wait(0.8)
        
        # now we're gonna "select" certain dots as our variables
        # let's pick some random ones to highlight
        selected_indices = [34, 67, 89, 112, 145, 178, 203]
        selected_dots = VGroup(*[fabric[i] for i in selected_indices])
        
        # dim everything else
        self.play(
            fabric.animate.set_opacity(0.2),
            FadeOut(fabric_text)
        )
        
        # highlight selected dots
        self.play(
            *[dot.animate.set_color(YELLOW).scale(3).set_opacity(1) for dot in selected_dots],
            run_time=1.5,
            lag_ratio=0.1
        )
        
        # add labels to show these are our "variables"
        variable_text = Text("our chosen variables", font_size=32, color=YELLOW).to_edge(DOWN)
        self.play(Write(variable_text))
        self.wait(0.8)
        
        # make them glow/pulse
        self.play(
            *[dot.animate(rate_func=there_and_back).scale(1.3) for dot in selected_dots],
            run_time=1.2,
            lag_ratio=0.08
        )
        
        # draw connections between selected dots to show they form a system
        connections = VGroup()
        for i in range(len(selected_dots) - 1):
            line = Line(
                selected_dots[i].get_center(),
                selected_dots[i+1].get_center(),
                color=YELLOW,
                stroke_width=2
            )
            connections.add(line)
        
        # add one more connection to close the loop
        connections.add(Line(
            selected_dots[-1].get_center(),
            selected_dots[0].get_center(),
            color=YELLOW,
            stroke_width=2
        ))
        
        self.play(
            FadeOut(variable_text),
            LaggedStart(*[Create(line) for line in connections], lag_ratio=0.15)
        )
        
        # create a boundary around selected system
        system_boundary = Polygon(
            *[dot.get_center() for dot in selected_dots],
            color=PURPLE,
            stroke_width=3,
            fill_opacity=0.1,
            fill_color=PURPLE
        )
        
        self.play(Create(system_boundary))
        self.wait(0.5)
        
        # label it as "the system"
        system_label = Text("= the system", font_size=32, color=PURPLE).to_edge(DOWN)
        self.play(Write(system_label))
        self.wait(0.5)
        
        # pulse the whole system
        self.play(
            system_boundary.animate(rate_func=there_and_back).scale(1.1),
            *[dot.animate(rate_func=there_and_back).scale(1.2) for dot in selected_dots],
            run_time=1.5
        )
        
        # final insight
        self.play(FadeOut(system_label))
        insight = Text(
            "you choose what to look at\nthat choice defines your system",
            font_size=28,
            color=YELLOW,
            line_spacing=1.5
        ).to_edge(DOWN)
        self.play(Write(insight))
        
        # flash the selected dots one more time
        self.play(
            *[Flash(dot, color=YELLOW, flash_radius=0.4) for dot in selected_dots],
            lag_ratio=0.08
        )
        
        self.wait(2)