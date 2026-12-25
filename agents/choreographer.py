import json


class ChoreographerAgent:
    """Generates clean, non-overlapping Manim scenes from verified beat scripts using a fixed layout."""

    def __init__(self, theme_config: dict, **kwargs):
        self.theme = theme_config

    def generate_scene(self, beat_script: dict, class_name: str) -> str:
        title = beat_script.get("title", "Lesson")
        steps = beat_script.get("steps", [])
        duration_sec = beat_script.get("duration_sec", 60)
        wait_per_step = max(2.0, round(duration_sec / max(len(steps), 1), 1))

        # Safely serialize data so Python embeds it directly into the scene file
        steps_json = json.dumps(steps, ensure_ascii=False)
        title_json = json.dumps(title, ensure_ascii=False)
        bg_color = self.theme["background"]
        text_color = self.theme["primary_text"]
        accent_color = self.theme["accent"]
        secondary_color = self.theme["secondary"]

        return f'''from manim import *
import textwrap


class {class_name}(Scene):
    def construct(self):
        self.camera.background_color = "{bg_color}"

        # 1. Fixed Top Header (stays cleanly at the top)
        header_text = textwrap.fill({title_json}, width=42)
        header = Text(header_text, font_size=34, color="{accent_color}", weight=BOLD)
        header.to_edge(UP, buff=0.5)
        underline = Line(LEFT * 6, RIGHT * 6, color="{secondary_color}", stroke_width=2)
        underline.next_to(header, DOWN, buff=0.18)

        self.play(Write(header), Create(underline))
        self.wait(0.8)

        # 2. Loop through each step cleanly (auto-wraps text, clears previous step)
        steps = {steps_json}
        current_group = None

        for step in steps:
            elements = []

            body_raw = step.get("on_screen_text", "").strip()
            if body_raw:
                wrapped_body = textwrap.fill(body_raw, width=48)
                body_mob = Text(wrapped_body, font_size=26, color="{text_color}", line_spacing=1.2)
                if body_mob.width > 12.0:
                    body_mob.scale_to_fit_width(12.0)
                elements.append(body_mob)

            latex_raw = step.get("latex", "").strip()
            if latex_raw:
                try:
                    # Clean accidental $ delimiters if the LLM added them
                    clean_tex = latex_raw.replace("$$", "").replace("$", "").strip()
                    eq_mob = MathTex(clean_tex, font_size=40, color="{accent_color}")
                    if eq_mob.width > 11.5:
                        eq_mob.scale_to_fit_width(11.5)
                    elements.append(eq_mob)
                except Exception:
                    fallback = Text(latex_raw, font_size=28, color="{accent_color}")
                    if fallback.width > 11.5:
                        fallback.scale_to_fit_width(11.5)
                    elements.append(fallback)

            if not elements:
                continue

            new_group = VGroup(*elements).arrange(DOWN, buff=0.55)
            new_group.move_to(DOWN * 0.45)

            if current_group is not None:
                self.play(FadeOut(current_group, run_time=0.45))

            self.play(FadeIn(new_group, shift=UP * 0.2, run_time=0.7))
            self.wait({min(wait_per_step, 5.0)})
            current_group = new_group

        if current_group is not None:
            self.play(FadeOut(current_group), FadeOut(header), FadeOut(underline))
'''